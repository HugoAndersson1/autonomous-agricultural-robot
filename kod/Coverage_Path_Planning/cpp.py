import json
import math
import os

import matplotlib.pyplot as plt
import numpy as np

from shapely.geometry import Polygon, LineString, Point
from shapely.affinity import rotate


class CPP:
    """
    Coverage Path Planning (CPP)
    Strategi:

    1. Skapa polygon från bana.json
    2. Skapa headland/perimeter-path
       (robotcentrum offset inåt)
    3. Skapa interior polygon
    4. Hitta optimal sweep-riktning
    5. Generera lawnmower/sweep-path
    6. Koppla ihop allt

    Alla mått i mm.
    """
    WORK_WIDTH = 500  # mm
    OVERLAP = 0.10
    ANGLE_STEP = 5
    SHOW_DEBUG = True

    def __init__(self):
        self.data = None
        self.start = None
        self.border_points = []
        self.polygon = None
        self.headland_polygon = None
        self.interior_polygon = None
        self.headland_path = []
        self.sweep_path = []
        self.final_path = []
        self.best_angle = 0
        self.load_json()
        self.create_polygon()
        self.generate()

    def load_json(self):

        try:
            path = os.path.join(
                os.path.dirname(os.path.abspath(__file__)),
                "bana.json"
            )

            with open(path, "r") as file:
                self.data = json.load(file)

            self.border_points = self.data["border"]
            self.start = self.data.get("start", None)

            print("Loaded JSON.")

        except Exception as e:
            print(f"Failed loading JSON: {e}")


    def create_polygon(self):

        self.polygon = Polygon(self.border_points)

        if not self.polygon.is_valid:
            raise ValueError("Polygon invalid.")

        print("Polygon created.")

    def generate(self):

        self.create_headland()
        self.create_interior_polygon()
        self.best_angle = self.find_best_sweep_angle()

        print(f"Best angle: {self.best_angle} degrees")
        self.create_sweep()
        self.combine_paths()

    def create_headland(self):

        offset = self.WORK_WIDTH / 2
        self.headland_polygon = self.polygon.buffer(-offset)

        if self.headland_polygon.is_empty:
            raise ValueError("Headland polygon disappeared.")

        coords = list(self.headland_polygon.exterior.coords)
        self.headland_path = []

        for p in coords:
            self.headland_path.append(
                (p[0], p[1])
            )
        print("Headland generated.")

    def create_interior_polygon(self):

        offset = self.WORK_WIDTH * 1.5
        self.interior_polygon = self.polygon.buffer(-offset)

        if self.interior_polygon.is_empty:
            raise ValueError("Interior polygon disappeared.")

        print("Interior polygon generated.")

    def find_best_sweep_angle(self):

        """
        Testa olika vinklar.
        Välj den med minst tvärbredd.
        """

        best_angle = 0
        best_width = float("inf")

        for angle in range(0, 180, self.ANGLE_STEP):
            rotated = rotate(self.interior_polygon,angle,origin='centroid')
            minx, miny, maxx, maxy = rotated.bounds
            width = maxx - minx

            if width < best_width:
                best_width = width
                best_angle = angle

        return 90
    
    def interpolate_path(self, path, step=200):
        """Fyller ut banan med punkter var step mm."""
        dense = []
        for i in range(len(path) - 1):
            x1, y1 = path[i]
            x2, y2 = path[i + 1]
            dist = math.hypot(x2 - x1, y2 - y1)
            num_steps = max(1, int(dist / step))
            for j in range(num_steps):
                t = j / num_steps
                dense.append((
                    x1 + t * (x2 - x1),
                    y1 + t * (y2 - y1)
                ))
        dense.append(path[-1])  # lägg till sista punkten
        return dense

    def create_sweep(self):

        spacing = self.WORK_WIDTH * (1 - self.OVERLAP)

        # Rotera HEADLAND-polygonen för att få rätt bounds
        rotated_headland = rotate(
            self.headland_polygon,
            self.best_angle,
            origin='centroid'
        )

        rotated_interior = rotate(
            self.interior_polygon,
            self.best_angle,
            origin='centroid'
        )

        minx, miny, maxx, maxy = rotated_headland.bounds

        # Beräkna antal linjer som täcker hela bredden jämnt
        total_width = maxx - minx
        num_lines = math.ceil(total_width / spacing) + 1

        # Räkna ut faktiskt spacing så linjerna fördelar sig jämnt
        actual_spacing = total_width / (num_lines - 1)

        x = minx
        direction = 1
        sweep_points = []

        for _ in range(num_lines):
            line = LineString([(x, miny - 10000),(x, maxy + 10000)])
            intersection = rotated_interior.intersection(line)

            if not intersection.is_empty and intersection.geom_type == "LineString":
                coords = list(intersection.coords)
                if direction == -1:
                    coords.reverse()

                transformed = []
                for p in coords:
                    point = Point(p)
                    rotated_back = rotate(
                        point,
                        -self.best_angle,
                        origin=self.interior_polygon.centroid
                    )
                    transformed.append((rotated_back.x, rotated_back.y))

                sweep_points.extend(transformed)
                direction *= -1

            x += actual_spacing

        self.sweep_path = sweep_points
        print(f"Sweep generated. {num_lines} linjer, spacing={actual_spacing:.0f}mm")

    def combine_paths(self):

        self.final_path = []

        if self.start:
            self.final_path.append((self.start[0], self.start[1]))

        self.final_path.extend(self.headland_path)
        self.final_path.extend(self.sweep_path)

        dense_headland = self.interpolate_path(self.headland_path)
        dense_sweep = self.interpolate_path(self.sweep_path)

        self.final_path = (dense_headland + [(-999999, -999999)]+ dense_sweep)


    def get_path(self):
        return self.final_path

    def plot(self,ax):

        x, y = self.polygon.exterior.xy
        ax.plot(x, y, linewidth=3, label="Banans gränser", color="blue")

        hx, hy = self.headland_polygon.exterior.xy
        ax.plot(hx, hy, '--', linewidth=1, label="Headland", color="gray")

        ix, iy = self.interior_polygon.exterior.xy
        ax.plot(ix, iy, ':', linewidth=1, label="Interior", color="lightgray")

        if self.sweep_path:
            sx = [p[0] for p in self.sweep_path]
            sy = [p[1] for p in self.sweep_path]
            ax.plot(sx, sy, 'r', linewidth=1.5, alpha=0.6, label="Planerad rutt")

        if self.start:
            ax.plot(self.start[0], self.start[1], 'go', markersize=8, label="Startposition")

        ax.set_title(f"CPP Coverage Path")
        ax.set_aspect("equal")
        ax.grid(True)
        ax.legend()
