import csv
import time

import matplotlib
import numpy as np
from sklearn.cluster import DBSCAN

matplotlib.use("Agg")  # Detta måste ligga FÖRE import av pyplot
import matplotlib.pyplot as plt
import pandas as pd
from rplidar import RPLidar


class LidarProcessor:
    def __init__(self, port="/dev/ttyUSB2", log_file="lidar_log.csv"):
        # Hårdvaruinställningar
        self.port = port
        self.lidar = None

        # Data-lagring (Senaste sanningen)
        self.last_scan_points = []  # Råa filtrerade punkter (polära)
        self.last_timestamp = 0.0  # Tidpunkt för senaste mätningen

        # Loggning
        self.log_file = log_file
        self._init_log_file()

    def connect(self):
        try:
            self.lidar = RPLidar(self.port)
            print(f"Lidar ansluten på {self.port}")
            return True
        except Exception as e:
            print(f"Anslutningsfel: {e}")
            return False

    def _init_log_file(self):
        """Skapar loggfilen och skriver headers."""
        with open(self.log_file, mode="w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["timestamp", "angle_rad", "distance_mm"])

    def fetch_scan(self, iterator):
        try:

            raw_scan = next(iterator)
            self.last_timestamp = time.time()
            # Filtrera direkt
            data = np.array(
                [(np.radians(a), d) for (q, a, d) in raw_scan if q > 10 and d > 0]
            )

            if len(data) < 5:
                return []  # Kräver lite mer data för att vara värt något

            # Beräkna kluster-mask (precis som du gjort innan)
            coords = self.polar_to_cartesian(data)
            coords_next = np.roll(coords, -1, axis=0)
            dist_to_next = np.sqrt(np.sum((coords - coords_next) ** 2, axis=1))

            # Behåll bara punkter som ingår i ett kluster
            filtered_mask = dist_to_next < 50
            self.last_scan = data[filtered_mask]

            self._log_to_csv(self.last_scan)
            closest_idx = np.argmin(data[:, 1])  # index of the shortest distance
            closest_angle = np.degrees(data[closest_idx, 0])
            closest_dist = data[closest_idx, 1]
            print(f"Närmaste punkt: {closest_angle:.1f}° , {closest_dist:.0f}mm")
            return self.last_scan

        except StopIteration:
            return None
        except Exception as e:
            print(f"LiDAR-läsfel: {e}")
        return []

    def polar_to_cartesian(self, data):
        """Hjälpmetod för att omvandla polar -> kartesisk."""
        if len(data) == 0:
            return np.array([])
        angles = data[:, 0]
        dists = data[:, 1]
        x = dists * np.cos(angles)
        y = dists * np.sin(angles)
        return np.column_stack((x, y))

    def get_clusters(self, coords):
        if len(coords) == 0:
            return []

        # eps = max avstånd mellan punkter (50mm), min_samples = minsta antal punkter för ett objekt
        model = DBSCAN(eps=50, min_samples=3).fit(coords)
        labels = model.labels_

        clusters = []
        # labels == -1 betyder brus, vi vill bara ha 0, 1, 2...
        for label in set(labels):
            if label == -1:
                continue

            cluster_points = coords[labels == label]
            # Hitta start- och slutpunkt baserat på vinkel
            # Vi räknar ut vinkeln för varje punkt i klustret för att hitta ytterkanterna
            angles = np.arctan2(cluster_points[:, 1], cluster_points[:, 0])
            start_idx = np.argmin(angles)
            end_idx = np.argmax(angles)

            # Bygg objektet
            clusters.append(
                {
                    #'points': cluster_points,
                    "center": cluster_points.mean(axis=0),
                    "width": np.linalg.norm(
                        cluster_points.max(axis=0) - cluster_points.min(axis=0)
                    ),
                    "t": self.last_timestamp,
                    "start_point": cluster_points[start_idx],  # Behövs för wall_logic
                    "end_point": cluster_points[end_idx],  # Behövs för wall_logic
                }
            )

        analyzed_obj = self.analyze_objects(clusters)
        return analyzed_obj

    def analyze_objects(self, clusters):
        analyzed = []

        for obj in clusters:
            # Bestäm typ av obj
            self.classify_object(obj)

            # Utför typspecifik logik
            if obj["type"] == "Vägg":
                self.wall_logic(obj)
            elif obj["type"] == "Cylinder":
                self.cylinder_logic(obj)

            self.assign_status(obj)
            analyzed.append(obj)

        return analyzed

    def process_all_lidar_data(self):
        try:
            scan_iterator = self.lidar.iter_scans()
            # 1. Hämta och filtrera
            processed_points = self.fetch_scan(scan_iterator)
            if processed_points is None or len(processed_points) == 0:
                return []
            # Skapa objekt (Klustring)
            coords = self.polar_to_cartesian(np.array(processed_points))
            objects = self.get_clusters(coords)
            return objects
        except Exception as e:
            print(f"Kan ej processa LiDAR-data: {e}")
            return []

    def classify_object(self, obj):
        """Klassificerar objekt baserat på bredd."""
        w = obj["width"]
        if w < 400:
            obj["type"] = "Cylinder"
        elif w > 600:
            obj["type"] = "Vägg"
        else:
            obj["type"] = "Okänt hinder"

    def assign_status(self, obj):
        """Bestämmer status baserat på avstånd till roboten."""
        DIST_AWARE = 2000  # 2 meter: Börja planera om rutten (Gult ping)
        DIST_DANGER = 600  # 60cm: Akut, eskalera (Rött ping)

        # Beräkna avstånd
        dist = np.linalg.norm(obj["center"])
        obj["distance"] = dist

        if dist < DIST_DANGER:
            obj["status"] = "DANGER"
        elif dist < DIST_AWARE:
            obj["status"] = "AWARE"
        else:
            obj["status"] = "TRACKING"

    def wall_logic(self, obj):
        # Beräkna väggens riktning
        dx = obj["end_point"][0] - obj["start_point"][0]
        dy = obj["end_point"][1] - obj["start_point"][1]
        length = np.sqrt(dx**2 + dy**2)

        if length > 0:
            # Skapa normalen (riktningen bort från väggen)
            nx = -dy / length
            ny = dx / length

            # Se till att normalen pekar in mot roboten/banan
            if (nx * obj["center"][0] + ny * obj["center"][1]) > 0:
                nx, ny = -nx, -ny

            obj["normal"] = [nx, ny]  # Riktning bort från väggen
            obj["length"] = length  # Hur lång är väggbiten vi ser?

    def cylinder_logic(self, obj):
        # skickade bara med en radie istället
        obj["radius"] = obj["width"] / 2

    def render_view(self, scan_data, objects, save_path="debug_plot.png"):
        """
        Renderar datan till en fil.
        Returnerar sökvägen till filen.
        """
        # print(scan_data)
        if scan_data is None or len(scan_data) == 0:
            return None

        fig = plt.figure(figsize=(8, 8))
        ax = fig.add_subplot(111, projection="polar")

        # 1. Rita alla råpunkter (små och gråa)
        angles = scan_data[:, 0]
        dists = scan_data[:, 1]
        ax.scatter(angles, dists, s=1, c="gray", alpha=0.5)

        # 2. Rita objekten (stora och färgade)
        for obj in objects:
            # Omvandla center (x, y) tillbaka till polar för plotten
            x, y = obj["center"]
            dist = np.sqrt(x**2 + y**2)
            angle = np.arctan2(y, x)

            # Rita en större cirkel för varje objekt
            ax.scatter(
                angle, dist, s=50, edgecolors="r", facecolors="none", linewidths=2
            )
            # Skriv ut avståndet bredvid
            ax.text(angle, dist + 100, f"{dist:.0f}mm", fontsize=8, color="red")

        ax.set_ylim(0, 3000)
        plt.savefig(save_path)
        plt.close(fig)

    def generate_final_map(self, output_path="final_map.png"):
        """Läser CSV-filen och skapar en stor karta av all data."""
        print(f"Genererar slutgiltig karta från {self.log_file}...")
        try:
            df = pd.read_csv(self.log_file)
            if df.empty:
                print("Kunde inte generera karta: Ingen data hittades.")
                return
            # 1. Filtrera bort extremvärden direkt i Pandas
            # Vi tar bara data mellan 15cm och 4 meter
            df = df[(df["distance_mm"] > 150) & (df["distance_mm"] < 4000)]
            fig = plt.figure(figsize=(10, 10))
            ax = fig.add_subplot(111, projection="polar")

            # alpha=0.1 gör att vi ser var det finns mest data (tätare punkter)
            ax.scatter(df["angle_rad"], df["distance_mm"], s=0.5, c="blue", alpha=0.05)

            ax.set_ylim(0, 4000)  # Zooma in på de relevanta 4 metrarna
            ax.set_title("Fullständig Lidar-karta")

            plt.savefig(output_path)
            plt.close(fig)
            print(f"✅ Karta sparad som {output_path}")
        except Exception as e:
            print(f"Kunde inte rendera karta: {e}")

    """
    def process_all_lidar_data(processor):
        scan_iterator = processor.lidar.iter_scans()

        try:
            for i, points in enumerate(scan_iterator):
                processed_points = processor.fetch_scan(scan_iterator)
                if len(processed_points) == 0:
                    continue

                coords = processor.polar_to_cartesian(np.array(processed_points))
                objects = processor.get_clusters(coords)
                return objects

        except:
            print("Kan ej returna")

    """

    def _log_to_csv(self, points):
        """Intern hjälpfunktion för att skriva punkter till filen."""

        with open(self.log_file, mode="a", newline="") as f:
            writer = csv.writer(f)
            for angle, dist in points:
                writer.writerow([self.last_timestamp, angle, dist])

    def stop(self):
        print(f"i kmr till stop vill kolla vad self.lidar{self.lidar}")
        if self.lidar:
            self.lidar.stop()
            self.lidar.stop_motor()
            self.lidar.disconnect()
            print("Lidar avstängd.")
