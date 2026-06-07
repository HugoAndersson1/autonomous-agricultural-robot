from cpp import CPP
from local_cpp import LocalCPP
import numpy as np
from lidar_processor import LidarProcessor
#from purePursuit import PurePursuit
"""
def CPP_to_RPI(cpp):
    cpp.init_map()
    return_map = cpp.fetch_map()
    ##båda dessa går att nå
    #print(f"return_map från fetch{return_map}")
    #print(f"testa self.path {cpp.path}")


if __name__ == "__main__":
    cpp = CPP()
    CPP_to_RPI(cpp)
    #PP = PurePursuit(cpp,20,10)
   # cpp.calculate_danger_points()
    #L_cpp = LocalCPP(cpp)
    LiDAR = LocalCPP()
    if LiDAR.connect():
        scan_iterator = LiDAR.lidar.iter_scans()
        pic_nr = 0
        loop_counter = 0 # För att styra hur ofta vi renderar
        try:
                while True:
                    # 1. Hämta data
                    points = LiDAR.fetch_scan(scan_iterator)
                    if not points:
                        continue
                    # 2. Analysera (Hinder?)
                    has_obstacle = LiDAR.detect_obstacles(points, dist_threshold=200)
                    
                    # 3. Agera (Kedja vidare till nästa modul, t.ex. ATMega)
                    #if has_obstacle:
                        #print("⚠️ Hinder upptäckt! Stannar...")
                        # atmega.send_command("STOP")
                    #else:
                        #print("✅ Väg fri.")
                        # atmega.send_command("FORWARD")
                    loop_counter += 1
                    if loop_counter % 30 == 0:
                        filename = f"Lidar_png/debug_{str(pic_nr).zfill(3)}.png"
                        LiDAR.render_view(points,filename)
                        pic_nr += 1
                        loop_counter = 0 # Nollställ
                    # 4. Visualisera (Valfritt, t.ex. var 10:e loop)
                        

        except KeyboardInterrupt:
            print("Avbryter...")
        finally:
            LiDAR.stop()
            LiDAR.generate_final_map("Lidar_png/min_karta.png")

    #while True:
"""
if __name__ == "__main__":
    #LiDAR = LocalCPP()
    processor = LidarProcessor(port="/dev/ttyUSB0")
    if not processor.connect():
        exit()

    scan_iterator = processor.lidar.iter_scans()
    pic_nr = 0

    try:
        for i, points in enumerate(scan_iterator):
            # 1. Hämta och filtrera
            processed_points = processor.fetch_scan(scan_iterator)
            if len(processed_points) == 0: continue

            # 2. Skapa objekt (Klustring)
            coords = processor.polar_to_cartesian(np.array(processed_points))
            objects = processor.get_clusters(coords)

            # 3. Analysera objekt istället för råpunkter
            for obj in objects:
                dist = np.linalg.norm(obj['center'])
                if dist < 400: # Hinder närmare än 40cm
                    print(f"Objekt hittat! Avstånd: {dist:.1f}mm, Bredd: {obj['width']:.1f}mm")
                    print(obj)

            # 4. Periodisk rendering (Var 30:e scan)
            if i % 30 == 0:
                filename = f"Lidar_png/debug_{pic_nr:03d}.png"
                processor.render_view(processed_points, objects, filename)
                pic_nr += 1

    except KeyboardInterrupt:
        print("\nStoppar...")
    finally:
        processor.stop()
        processor.generate_final_map("Lidar_png/min_karta.png")