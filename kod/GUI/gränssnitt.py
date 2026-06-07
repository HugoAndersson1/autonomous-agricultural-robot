import json
import math
import os
import sys
import threading
import tkinter as tk

# from GUI import guilogic
# from GUI import layout
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
from matplotlib.figure import Figure

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
reglering_path = os.path.join(parent_dir, "Reglering")
sys.path.append(reglering_path)
from cpp import CPP


class RobotGUI:
    def __init__(self, root, atmega_queue):
        # 1. Spara grundläggande referenser
        self.root = root  # Tror att den gör så vi kan köra loopen i main och ändå ha tillgång till root i klassen
        self.ATmega_queue = atmega_queue  # Kön från ATmega till GUI

        # 2. Anropa dina initieringsfunktioner
        self.init_variables()
        self.network_setup()
        self.keybindings()
        self.heartbeat()
        # 3. Bygg hela gränssnittet
        self.GUI()
        self.update_gui_loop()

        # 4. Starta dataloopen
        # self.get_sensordata()

    def init_variables(self):
        self.root.title("Robot Control Center")
        self.root.geometry("1280x960")
        self.xpos = 0  # robotens pos
        self.ypos = 0  # robotens pos
        self.previous_data = []
        self.left_speed = 0.0
        self.right_speed = 0.0
        self.turn_weight = 0.5
        self.DELTA_T = 1 / 60

        # --- ROBOTENS LOGIK-VARIABLER ---
        self.autonomous = False
        self.is_stopped = True
        self.timer_running = False
        self.elapsed_time = 0
        self.last_sent_data = None
        self.robot_data = {
            "Hinder": tk.StringVar(value="Ej detekterat"),
            "Hastighet": tk.StringVar(value="1.0 m/s"),
            "Startposition": tk.StringVar(value=f"(x,y) = ({self.xpos}, {self.ypos})"),
            "Gödslat": tk.StringVar(value="0%"),
            "Dubbelgödslat": tk.StringVar(value="0%"),
        }

        # Kartans storlek
        self.canvas_width = 800
        self.canvas_height = 800
        self.x = 0
        self.y = 0
        self.bom()

    def network_setup(self):
        from PC_Sender import PiClient

        # self.robot = PiClient(ip="192.168.0.125", port=12345)
        self.robot = PiClient(ip="172.30.175.226", port=12345)
        self.robot.connect(self.ATmega_queue)

        self.listed_thread = threading.Thread(
            target=self.robot._listen_for_data, args=(self.ATmega_queue,), daemon=True
        ).start()

    def update_gui_loop(self):
        try:
            while not self.ATmega_queue.empty():
                data = self.ATmega_queue.get_nowait()

                cmd = data.get("Command")
                x = data.get("x_val")
                y = data.get("y_val")
                delta = data.get("delta")
                BOM = data.get("BOM")

                if cmd == "Godsel":
                    self.previous_data.append((x, y, delta))
                    self.update_robot_path(x, y)
                    if BOM[0] > 0 or BOM[1] > 0 or BOM[2] > 0:
                        self.draw_gödsel(x, y, delta, BOM)
        except queue.Empty:
            pass

        self.root.after(15, self.update_gui_loop)

    def keybindings(self):
        self.pressed_keys = set()
        self.root.bind("<KeyPress>", self.key_pressed)
        self.root.bind("<KeyRelease>", self.key_released)
        self.active_keys = set()

    # ==========================================
    #           GUI & LAYOUT-FUNKTIONER
    # ==========================================

    def GUI(self):
        # Anropa funktionerna som bygger upp de olika delarna
        self.top_panel()

        # Skapa mittensektionen som håller karta och högerpanel
        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        self.bom_panel()
        # self.setup_map()
        self.set_up_map()
        self.right_panel()

    def top_panel(self):
        self.top_bar = tk.Frame(self.root)
        self.top_bar.pack(side=tk.TOP, fill=tk.X, padx=20, pady=10)

        # 1. TIDTAGNING (UPPE TILL VÄNSTER)
        self.timer_frame = tk.LabelFrame(self.top_bar, text="Körtid", padx=10, pady=5)
        self.timer_frame.pack(side=tk.LEFT, anchor="nw")
        self.timer_var = tk.StringVar(value="00:00:00")
        self.timer_label = tk.Label(
            self.timer_frame,
            textvariable=self.timer_var,
            font=("Consolas", 14, "bold"),
            fg="blue",
        )
        self.timer_label.pack()

        # 2. KNAPPAR (UPPE TILL HÖGER)
        self.top_control_frame = tk.Frame(self.top_bar)
        self.top_control_frame.pack(side=tk.RIGHT)

        self.stop_button = tk.Button(
            self.top_control_frame,
            text="STARTA ROBOTEN",
            bg="green",
            fg="white",
            font=("Arial", 12, "bold"),
            command=self.change_stop,
            height=2,
            width=20,
        )
        self.stop_button.pack(side=tk.RIGHT, padx=10)

        self.mode_button = tk.Button(
            self.top_control_frame,
            text="LÄGE: Manuell",
            bg="lightgray",
            font=("Arial", 12, "bold"),
            command=self.change_mode,
            height=2,
            width=20,
        )
        self.mode_button.pack(side=tk.RIGHT, padx=10)

    def right_panel(self):
        self.right_panel_container = tk.Frame(self.main_container)
        self.right_panel_container.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
        ######
        self.notification_label = tk.Label(
            self.right_panel_container, text="", font=("Arial", 12, "bold"), fg="red"
        )
        self.notification_label.pack(side=tk.BOTTOM, pady=20)
        ######
        ###LADE TILL DET OVAN

        # STATUSRUTA
        self.monitor_frame = tk.LabelFrame(
            self.right_panel_container,
            text="Robot Status",
            font=("Arial", 10, "bold"),
            padx=15,
            pady=15,
        )
        self.monitor_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))
        self.speed_var = tk.StringVar(value="0.0 m/s")
        self.volt_var = tk.StringVar(value="12.0 V")

        tk.Label(self.monitor_frame, text="Hastighet:").grid(
            row=0, column=0, sticky="w", pady=5
        )
        tk.Label(
            self.monitor_frame, textvariable=self.speed_var, font=("Arial", 10, "bold")
        ).grid(row=0, column=1, padx=15)
        tk.Label(self.monitor_frame, text="Spänning:").grid(
            row=1, column=0, sticky="w", pady=5
        )
        tk.Label(
            self.monitor_frame, textvariable=self.volt_var, font=("Arial", 10, "bold")
        ).grid(row=1, column=1, padx=15)

        # REGLERRUTA
        self.control_frame = tk.LabelFrame(
            self.right_panel_container,
            text="Parametrar",
            font=("Arial", 10, "bold"),
            padx=15,
            pady=5,
        )
        self.control_frame.pack(side=tk.TOP, fill=tk.X)
        # här är knappar för reglering
        labels = ["speed", "steering"]
        self.entries = {}
        for i, label in enumerate(labels):
            tk.Label(self.control_frame, text=f"{label} - parameter").grid(
                row=i, column=0, sticky="w", pady=1
            )
            ent = tk.Entry(self.control_frame, width=10)
            ent.grid(row=i, column=1, padx=5)
            self.entries[label] = ent

        status_labels = [
            ("Detekterat hinder:", "Hinder"),
            ("Hastighet:", "Hastighet"),
            ("Position:", "Startposition"),
            ("Procentuell andel gödslat:", "Gödslat"),
            ("Andel övergödslat:", "Dubbelgödslat"),
        ]
        offset = len(labels) + 1
        for i, (value, key) in enumerate(status_labels):
            tk.Label(self.control_frame, text=value).grid(
                row=i + offset, column=0, sticky="w", pady=5
            )
            tk.Label(
                self.control_frame,
                textvariable=self.robot_data[key],
                font=("Arial", 10, "bold"),
            ).grid(row=i + offset, column=1, sticky="w", padx=15)

        self.update_btn = tk.Button(
            self.control_frame,
            text="UPPDATERA ROBOT",
            bg="lightblue",
            font=("Arial", 10, "bold"),
            command=self.send_parameters,  # här uppdateras reglervärden
        )
        self.update_btn.grid(row=2, column=0, columnspan=2, pady=20)

    # Funktion för att skicka ändringar av reglerparametrar
    def send_parameters(self):
        print("nu är vi i send parameters")
        try:
            steering_strength = float(self.entries["steering"].get())
            speed = float(self.entries["speed"].get())
            # tänker att detta skickas till PI
            self.send_robot_command("UPDATE_PARA", steering_strength, speed, 0)

        except ValueError:
            self.show_notification("Parameterfel: Båda parametrar måste uppdateras!")

    # ==========================================
    #                KARTA (RIT-FUNKTIONER)
    # ==========================================

    def set_up_map(self):

        self.map_frame = tk.LabelFrame(
            self.main_container,
            text="Karta (Matplotlib)",
            font=("Arial", 12, "bold"),
            padx=1,
            pady=1,
        )

        self.map_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))
        self.canvas = FigureCanvasTkAgg(Figure(figsize=(8, 8)), master=self.map_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        self.ax = self.canvas.figure.subplots()
        self.ax.set_title("Bana från bana.json")

        self.cpp = CPP()
        self.draw_map()
        (self.path_line,) = self.ax.plot([], [], "b-")
        (self.robot_marker,) = self.ax.plot([], [], "ro")

    def draw_map(self):
        self.ax.clear()
        self.cpp.plot()
        self.canvas.draw()

    def load_and_draw_map(self, filename):
        try:
            with open(filename, "r") as f:
                data = json.load(f)
            self.draw_boundary(data)
            print(f"Karta inladdad: {len(data)} punkter ritade.")

        except FileNotFoundError:
            self.show_notification(f"Filfel: Kunde inte hitta {filename}")
        except json.JSONDecodeError:
            self.show_notification("Datafel: JSON-filen är trasig eller felformaterad.")
        return

    def draw_boundary(self, boundary_data):
        max_x = max(p["x"] for p in boundary_data)
        max_y = max(p["y"] for p in boundary_data)

        self.scale = 700 / max(max_x, max_y)
        padding = 50

        pixel_coords = []
        for p in boundary_data:
            px = padding + (p["x"] * self.scale)
            py = 750 - (p["y"] * self.scale)
            pixel_coords.append(px)
            pixel_coords.append(py)

        self.canvas.create_polygon(
            pixel_coords,
            outline="black",
            fill="#f0f0f0",
            width=3,
            smooth=True,
        )

    def update_timer(self):
        if not self.is_stopped:
            self.elapsed_time += 1
            hours, rem = divmod(self.elapsed_time, 3600)
            minutes, seconds = divmod(rem, 60)
            self.timer_var.set(f"{hours:02}:{minutes:02}:{seconds:02}")
            self.root.after(1000, self.update_timer)
        else:
            self.timer_running = False

    def update_robot_path(self, x, y):
        # print("update_robot_path\n")
        if self.previous_data:
            xs = [p[0] for p in self.previous_data]
            ys = [p[1] for p in self.previous_data]
            self.path_line.set_data(xs, ys)

        self.robot_marker.set_data([x], [y])
        # self.robot_marker.set_color(color="Red")
        self.ax.relim()
        self.ax.autoscale_view()
        self.canvas.draw()

    def draw_gödsel(self, x, y, delta, BOM):
        print("draw_gödsel\n")
        # längden för halva bommen

        fullbom = (BOM[0] << 16) | (BOM[1] << 8) | BOM[2]
        segments = self.get_segments(fullbom)

        bom_width = 0.44  # 44cm
        lamp_width = 0.02  # 2cm

        for start_idx, end_idx in segments:

            d_left = (start_idx - 12) * lamp_width  # venster offset för ett segment
            d_right = (end_idx - 11) * lamp_width  # höger offset för ett segment

            if len(self.previous_data) < 2:
                return

            old_x, old_y, old_delta = self.previous_data[-2]

            p1 = [
                old_x + d_left * math.cos(old_delta + math.pi / 2),
                old_y + d_left * math.sin(old_delta + math.pi / 2),
            ]
            p2 = [
                old_x + d_right * math.cos(old_delta + math.pi / 2),
                old_y + d_right * math.sin(old_delta + math.pi / 2),
            ]

            # Nya positionens hörn
            p3 = [
                x + d_right * math.cos(delta + math.pi / 2),
                y + d_right * math.sin(delta + math.pi / 2),
            ]
            p4 = [
                x + d_left * math.cos(delta + math.pi / 2),
                y + d_left * math.sin(delta + math.pi / 2),
            ]

            corners = [p1, p2, p3, p4]
            poly = Polygon(
                corners, closed=True, color="green", alpha=0.5, edgecolor="none"
            )
            self.ax.add_patch(poly)  # Lägg till den på axeln
            self.canvas.draw_idle()  # Flagga för omritning

    def get_segments(self, full_bom):
        segments = []
        start_index = None

        for i in range(24):
            # Kolla om bit i är tänd (vi kollar från vänster till höger eller tvärtom)
            is_active = (full_bom >> (23 - i)) & 1

            if is_active and start_index is None:
                # Segment börjar
                start_index = i
            elif not is_active and start_index is not None:
                # Segment slutar
                segments.append((start_index, i - 1))
                start_index = None

        # Om sista biten var tänd, stäng segmentet
        if start_index is not None:
            segments.append((start_index, 23))

        return segments

    # ==========================================
    #           LOGIK-FUNKTIONER & ROBOTKOMMANDON
    # ==========================================

    def heartbeat(self):
        try:

            # print("SEDAN KOMMER VI IN HÄR")

            self.robot.send_command(
                {
                    "is_stopped": self.is_stopped,
                    "Command": "HEARTBEAT",
                    "x_val": 0,
                    "y_val": 0,
                    "z_val": 0,
                }
            )
        except Exception as e:
            print(f"Heartbeat misslyckades{e}")

        self.root.after(500, self.heartbeat)  # Kör heartbeat var 500 ms

    def change_stop(self):
        # 1. Ändra flaggan direkt
        self.is_stopped = not self.is_stopped

        if self.is_stopped:
            # LÄGE: ROBOTEN ÄR NU STOPPAD
            self.stop_button.config(text="STARTA ROBOTEN", bg="green")
            self.show_notification("Roboten stoppad.", color="green")

            # Skicka stoppkommando till robot_main
            self.send_robot_command("GUI_STOPP", 0, 0, 0)

        else:
            # LÄGE: ROBOTEN ÄR NU STARTAD
            self.stop_button.config(text="STOPPA ROBOTEN", bg="red")

            if not self.timer_running:
                self.timer_running = True
                self.update_timer()

            # Aktivera det läge som sattes i change_mode
            if self.autonomous:
                self.send_robot_command("AUTONOMOUS", 0, 0, 0)
                self.show_notification("Autonom körning startad!", color="green")
            else:
                self.send_robot_command("MANUAL", 0, 0, 0)
                self.show_notification(
                    "Manuellt läge redo. Använd WASD.", color="green"
                )
        """
    def get_sensordata(self):
       
            try:
                data = self.ATmega_queue.get(block=False)
                print(data)
                self.sensor_1 = data[0]
                self.left_speed = self.calc_speeddata(data[1])
                self.right_speed = self.calc_speeddata(data[2])
                self.sensor_4 = data[3]
                visnings_text = f"{self.right_speed} m/s"
                self.robot_data["Hastighet"].set(visnings_text)
                self.speed_var.set(visnings_text)
                print(self.sensor_1, self.left_speed, self.right_speed, self.sensor_4)
            except:
                pass
            self.root.after(5, self.get_sensordata)

        def calc_speeddata(self, data):
            try:
                data1 = int(data)
                data2 = data1 / 10000
                return float(data2)
            except:
                return -10000.00000
        """

    def change_mode(self):
        # Spärr: Tillåter endast byte av läge om roboten står still
        if self.is_stopped:
            # Uppdatera ENBART gränssnittet och den lokala variabeln
            self.autonomous = not self.autonomous
            if self.autonomous:
                self.mode_button.config(text="LÄGE: AUTONOMOUS", bg="lightgreen")
            else:
                self.mode_button.config(text="LÄGE: MANUAL", bg="lightgray")

            self.show_notification(
                "Körläge valt. Tryck på STARTA ROBOTEN för att aktivera.", color="blue"
            )
        else:
            self.show_notification(
                "Säkerhetsspärr: Du måste stanna roboten helt innan du byter körläge!",
                color="red",
            )

    def key_pressed_x(self, key):
        self.x = 0
        if key == "a":
            self.x = -1
        if key == "d":
            self.x = 1

    def key_pressed_y(self, key):
        self.y = 0
        if key == "w":
            self.y = 1
        if key == "s":
            self.y = -1

    def key_pressed(self, event):
        if self.autonomous or self.is_stopped:
            return
            # self.send_robot_command(None, None, None, None)

        key = event.keysym.lower()

        if key not in self.pressed_keys:
            self.pressed_keys.add(key)

            if key == "w" or key == "s":
                self.key_pressed_y(key)
            elif key == "a" or key == "d":
                self.key_pressed_x(key)

                """
            if self.x == 0 and self.y == 0:
                self.send_robot_command(False, "STOP", 0, 0, 0)
                """

            self.send_robot_command("DRIVE", self.x, self.y, 0)

    def key_released(self, event):
        if self.autonomous == False:
            key = event.keysym.lower()

            if key in self.pressed_keys:
                if event.keysym.lower() == "w":
                    self.pressed_keys.remove("w")
                    self.y = 0

                if event.keysym.lower() == "s":
                    self.pressed_keys.remove("s")
                    self.y = 0

                if event.keysym.lower() == "a":
                    self.pressed_keys.remove("a")
                    self.x = 0

                if event.keysym.lower() == "d":
                    self.pressed_keys.remove("d")
                    self.x = 0

                self.send_robot_command("DRIVE", self.x, self.y, 0)

    def send_robot_command(self, command, x, y, z):
        # DRIVE
        # STOP
        # LED
        # PID

        # if self.is_stopped: #and (command == "DRIVE" or command == "STOP")
        # return
        print(self.is_stopped)
        current_data = {
            "is_stopped": self.is_stopped,
            "Command": command,
            "x_val": x,
            "y_val": y,
            "z_val": z,
        }
        # print(f"här är datan vi skickar{current_data}")
        # print(f"här är gamla_datan vi skickar{self.last_sent_data}")
        if current_data != self.last_sent_data:
            self.robot.send_command(current_data)  # Skickar bara iväg datan
            self.last_sent_data = current_data

    def bom(self):
        self.led_vars = [tk.IntVar(value=0) for _ in range(24)]

    def bom_panel(self):
        self.bom_frame = tk.LabelFrame(
            self.main_container,
            text="Bom-belysning (24 LEDs)",
            font=("Arial", 12, "bold"),
            padx=10,
            pady=10,
        )
        self.bom_frame.pack(side=tk.BOTTOM, fill=tk.X, pady=(10, 0))

        # Ram för alla kryssrutor
        checkbox_frame = tk.Frame(self.bom_frame)
        checkbox_frame.pack(side=tk.TOP, pady=5)

        # Skapa 24 kryssrutor fördelat på 2 rader (12 per rad)
        for i in range(24):
            row = i // 12
            col = i % 12
            # Varje knapp triggar send_led_update direkt när man klickar
            cb = tk.Checkbutton(
                checkbox_frame,
                text=f"{i+1}",
                variable=self.led_vars[i],
                command=self.send_led_update,
                font=("Arial", 10),
            )
            cb.grid(row=row, column=col, padx=5, pady=2)

        # Ram för huvudknapparna
        btn_frame = tk.Frame(self.bom_frame)
        btn_frame.pack(side=tk.TOP, pady=10)

        tk.Button(
            btn_frame,
            text="TÄND ALLA",
            font=("Arial", 10, "bold"),
            command=self.turn_all_leds_on,
            width=15,
        ).pack(side=tk.LEFT, padx=10)

        tk.Button(
            btn_frame,
            text="SLÄCK ALLA",
            bg="lightgray",
            font=("Arial", 10, "bold"),
            command=self.turn_all_leds_off,
            width=15,
        ).pack(side=tk.LEFT, padx=10)

    def turn_all_leds_on(self):
        # Sätt alla variabler till 1 och skicka uppdatering
        for var in self.led_vars:
            var.set(1)
        self.send_led_update()

    def turn_all_leds_off(self):
        # Sätt alla variabler till 0 och skicka uppdatering
        for var in self.led_vars:
            var.set(0)
        self.send_led_update()

    def send_led_update(self):
        # if self.is_stopped:
        # Valfritt: Ta bort denna varning om man ska kunna tända lampor när roboten står still
        # return

        # Konvertera listan med 24 st 1:or och 0:or till tre 8-bitars tal (bytes)
        # Bitar shiftas (<<) till rätt position för att bygga byten
        byte3 = sum(self.led_vars[i].get() << i for i in range(8))
        byte2 = sum(self.led_vars[i + 8].get() << i for i in range(8))
        byte1 = sum(self.led_vars[i + 16].get() << i for i in range(8))

        self.send_robot_command("LED", byte1, byte2, byte3)  # får ändra sedan

        print(
            f"Kolla nu borde vi skicka nollor byte1: {byte1} byte2: {byte2} byte3: {byte3}"
        )
        print(byte1, byte2, byte3)

    def show_notification(self, message, color="red", duration_ms=3000):
        """Visar ett icke-blockerande meddelande som försvinner efter duration_ms."""
        self.notification_label.config(text=message, fg=color)
        # Använd after för att rensa meddelandet utan att frysa GUI:t
        self.root.after(duration_ms, lambda: self.notification_label.config(text=""))


if __name__ == "__main__":
    import queue

    mock_queue = queue.Queue()  # Skapa en tom kö för test

    root = tk.Tk()
    app = RobotGUI(root, mock_queue)
    root.mainloop()
