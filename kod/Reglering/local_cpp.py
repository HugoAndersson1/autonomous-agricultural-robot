import math

import numpy as np
from cpp import CPP
from lidar_processor import LidarProcessor


class MockAtmega:
    def send_motion_cmd(self, heading):
        print(f" >>> [ROBOT-ACTION] Svänger till: {math.degrees(heading):.1f}°")
        # Fakta:
        # 180 grader rakt bakom roboten
        # 90 grader rakt till höger
        # 270 grader rakt till vänster
        # 0 grader rakt framför roboten

    # hej
    def send_speed_limit(self, limit):
        print(f" >>> [ROBOT-ACTION] Hastighet ändrad till: {limit * 100}%")

    def send_stop(self):
        print(" >>> [ROBOT-ACTION] NÖDSTOPP!")


class LocalCPP(CPP):
    def __init__(self, atmega=None):
        super().__init__()

        self.processor = LidarProcessor()  # Kanske ändras
        self.atmega = atmega
        self.robot_radius = 200
        self.safety_margin = 150
        self.static_threshold = 200
        self.curr_x = 0.0
        self.curr_y = 0.0
        self.curr_theta = 0.0
        self.lidar_iterator = None
        self.objects = []

    def transform_local_to_global(self, objects):
        # self.objects = self.processor.process_all_lidar_data()
        for obj in objects:
            """ "
            self.curr_theta = math.acos(
                self.curr_x / math.sqrt(self.curr_x**2 + self.curr_y**2)
            )
            """
            x_prim, y_prim = obj["center"]
            # hoppas matten är rätt
            X = (
                self.curr_x
                + x_prim * math.cos(self.curr_theta)
                - y_prim * math.sin(self.curr_theta)
            )
            Y = (
                self.curr_y
                + x_prim * math.sin(self.curr_theta)
                + y_prim * math.cos(self.curr_theta)
            )

            obj["center-global"] = [X, Y]

        return objects

    def filter_static_environment(self, objects):
        unknown_objects = []
        border_points = self.data["border"]
        # self.objects = self.processor.process_all_lidar_data()
        for obj in objects:
            obj_cg = obj["center-global"]
            known_wall = False

            for i in range(len(border_points)):
                bor = border_points[i]
                next_bor = border_points[(i + 1) % len(border_points)]

                if self.point_to_segment(obj_cg, bor, next_bor) < self.static_threshold:
                    known_wall = True
                    # break här ??

            if not known_wall:
                unknown_objects.append(obj)
        return unknown_objects

    def detour_from_obstacle(self, cylinder):
        cylinder_x = cylinder["center-global"][0]
        cylinder_y = cylinder["center-global"][1]
        radius_safety = cylinder["width"] / 2 + self.robot_radius + self.safety_margin
        # här kanske vi kör pure pursuit?

        angle_to_obj = math.atan2(cylinder_y - self.curr_y, cylinder_x - self.curr_x)
        detour_angle = angle_to_obj + math.pi / 2

        return [
            cylinder_x + radius_safety * math.cos(detour_angle),
            cylinder_y + radius_safety * math.sin(detour_angle),
        ]

    def apply_driving_plan(self, obj):
        if obj["status"] == "DANGER":
            if obj["type"] == "Cylinder":
                detour_point = self.detour_from_obstacle(obj)
                self.path.insert(
                    0, detour_point
                )  # Lägg till detour point i början av path
            elif obj["type"] == "Vägg":
                heading = self.compute_wall_heading(obj)
                self.atmega.send_motion_cmd(heading)  # får skickar fler argurment här

        elif obj["status"] == "AWARE":
            self.atmega.send_speed_limit(0.4)
        elif obj["status"] == "SAFE":
            self.atmega.send_speed_limit(1.0)  # Kanske ändra denna ?

    def point_to_segment(self, p, a, b):
        p, a, b = np.array(p), np.array(a), np.array(b)
        if np.all(a == b):
            return np.linalg.norm(p - a)
        d = b - a
        t = np.dot(p - a, d) / np.dot(d, d)
        t = max(0, min(1, t))
        return np.linalg.norm(p - (a + t * d))

    def compute_wall_heading(self, wall):
        nx = wall["normal"][0]
        ny = wall["normal"][1]
        vx, vy = -ny, nx
        return math.atan2(vy, vx)

    def _follow_global_path(self):
        if not self.path:
            return

        target = self.path[0]  # first waypoint [x, y]
        dx = target[0] - self.curr_x
        dy = target[1] - self.curr_y

        if math.sqrt(dx**2 + dy**2) < 150:  # Punkt nådd
            self.path.pop(0)
            return
        self.atmega.send_motion_cmd(math.atan2(dy, dx))

    def autonomous_drive(self, camera_data=None):
        if camera_data:
            self.curr_x = camera_data[0]
            self.curr_y = camera_data[1]
            self.curr_theta = camera_data[2]
        try:
            # Initiera iteratorn bara en gång
            if self.lidar_iterator is None:
                self.lidar_iterator = self.processor.lidar.iter_scans()

            # Hämta rådata
            # raw_scan = self.lidar_queue.get() med kö
            # raw_scan = next(self.lidar_iterator)

            # Skicka rådatan till processorn för filtrering
            # scan_points = self.processor.fetch_scan(raw_scan)
            scan_points = self.processor.fetch_scan(self.lidar_iterator)

            if scan_points is None or len(scan_points) == 0:
                return

            # Fortsätt med klustring och logik
            coords = self.processor.polar_to_cartesian(scan_points)
            detected_objects = self.processor.get_clusters(coords)

            global_obstacles = self.transform_local_to_global(detected_objects)

            new_obstacles = self.filter_static_environment(global_obstacles)

            if new_obstacles:
                critical_obj = min(
                    new_obstacles, key=lambda x: x["distance"]
                )  # ändra lambda kanske ?
                self.apply_driving_plan(critical_obj)
            else:
                self._follow_global_path()

        except Exception as e:
            print(e)


if __name__ == "__main__":

    # Test med mock main
    LIDAR_PORT = "/dev/ttyUSB2"
    mock_atmega = MockAtmega()
    local_cpp = LocalCPP(atmega=mock_atmega)

    # local_cpp.load_json()

    if local_cpp.processor.connect():  # Vi använder processorns inbyggda connect
        print(f"Lidar startad på {LIDAR_PORT}. Väntar på data...")
        # Simulera att roboten börjar på [500, 500] i banan
        start_pos = [500.0, 500.0, 0.0]
        try:
            while True:
                local_cpp.autonomous_drive(camera_data=start_pos)

        except Exception as e:
            print(f"Fel vid dataläsning: {e}")

        except KeyboardInterrupt:
            print("\nTest avbrutet av användaren.")
        finally:
            print("Stänger ner processorn...")
            local_cpp.processor.stop()

            print("Klart!")
    else:
        print("Kunde inte ansluta till Lidarn! Kolla porten och sladden.")


"""
if __name__ == "__main__":
    local_cpp = LocalCPP()
    local_cpp.drive()
   




 
    def load_json(self):
        json_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "bana.json"
        )
        with open(json_path, "r") as file:
            self.data = json.load(file)

    def get_cluster(self):

        clusters = LidarProcessor.get_clusters(self, self.lidar.iter_scans())
        return clusters
    
        Går
        for self.quality, self.angle, self.distance in scan:
            if self.quality > 0 and 0 < self.distance < 300:
                self.seen_obstacle = True
                return self.seen_obstacle
        self.seen_obstacle = False
        return self.seen_obstacle
    

    def drive(self):
        
        self.load_json()
        self.create_border()

        try:
            print("Startar lokal planering...")
            for scan in self.lidar.iter_scans():
                if self.check_obstacles(scan):
                    print("Hinder! Stannar eller räknar om...")
                    # self.make_path(step_size=0.2)
                    self.calculate_obstacle_avoidance()
                else:
                    print("Vägen är fri, följer global rutt.")
        finally:
            self.lidar.stop()
            self.lidar.stop_motor()
            self.lidar.disconnect()




    def calculate_danger_points(self):
        if self.seen_obstacle and self.angle is not None and self.distance is not None:
            self.calculate_obstacle_avoidance()
            if self.seen_obstacle:
                obs_x = self.current_position[0] + math.cos(self.rad) * self.dist_m
                obs_y = self.current_position[1] + math.sin(self.rad) * self.dist_m
                self.danger_points.append((obs_x, obs_y))

    

    def autonomous_drive(self, atmega, camera_data=None):
        if camera_data:
            self.current_position[0] = camera_data[0]
            self.current_position[1] = camera_data[1]

        try:
            scan = next(self.lidar.iter_scans())
            if self.check_obstacles(scan):
                self.calculate_obstacle_avoidance()
                # Nödstopp om något är extremt nära (< 10 cm)
                if self.distance is not None and self.distance < 100:
                    atmega.send_stop()
                    return
        except Exception as e:
            print(f"Lidar fel: {e}")

        # 3. Kör mot nästa punkt i sicksack-banan
        if not self.path:
            print("Rutten är klar! Startar om rutten...")
            # self.make_path(step_size=0.2)
            return

        target = self.path[0]

        dist = math.sqrt(
            (target[0] - self.current_position[0]) ** 2
            + (target[1] - self.current_position[1]) ** 2
        )

        if dist < 0.1:
            print("Punkt nådd, tar nästa...")
            self.path.pop(0)
            return

        dx = target[0] - self.current_position[0]
        dy = target[1] - self.current_position[1]
        angle_to_target = math.atan2(dx, dy)
        if self.atmega:
            self.atmega.send_motion_cmd(angle_to_target)

    """

"""
Objekt hittat! Avstånd: 301.3mm, Bredd: 346.1mm
{'center': array([-288.57357646,  -86.60547968]), 'width': np.float64(346.05571920675663), 
't': 1777446769.2335103, 'start_point': array([-316.73717355,   -2.85050689]), 
'end_point': array([-320.39017265,    8.38971193]), 
'type': 'Cylinder', 'radius': np.float64(173.02785960337832), 
'distance': np.float64(301.28925991492713), 'status': 'DANGER'}
"""
