import csv

import matplotlib.pyplot as plt
import numpy as np


def plot_route():
    x_coords = []
    y_coords = []
    file_path = "../kommunikation_viking/sensordata.csv"

    try:
        with open(file_path, mode="r", newline="") as file:
            reader = csv.reader(file)
            next(reader)

            for row in reader:
                # row[0]=Timestamp, row[1]=Source, row[2]=X, row[3]=Y
                x_coords.append(float(row[2]))
                y_coords.append(float(row[3]))

        x_coords = np.array(x_coords)
        y_coords = np.array(y_coords)

        # Beräkna vektorer mellan punkterna (diff)
        # u = x-förändring, v = y-förändring
        u = np.diff(x_coords)
        v = np.diff(y_coords)

        plt.figure(figsize=(10, 8))
        # Rita den vanliga linjen
        plt.plot(x_coords, y_coords, color="blue", alpha=0.3, label="Rutt")

        # Lägg till pilar (Quiver)
        # Vi ritar en pil för var 5:e punkt för att inte gröta ner bilden
        step = 5
        plt.quiver(
            x_coords[:-1:step],
            y_coords[:-1:step],
            u[::step],
            v[::step],
            color="red",
            scale_units="xy",
            angles="xy",
            scale=1,
            width=0.005,
            label="Riktning",
        )

        plt.title("Rutt visualisering (Visionen)")
        plt.xlabel("X-position (mm)")
        plt.ylabel("Y-position (mm)")
        plt.grid(True)
        plt.axis("equal")  # Gör att skalan är samma på båda axlarna

        plt.show()

    except FileNotFoundError:
        print("Hittade inte sensordata.csv. Har du kört loggnings-skriptet?")
    except Exception as e:
        print(f"Ett fel uppstod vid plottning: {e}")


if __name__ == "__main__":
    plot_route()
