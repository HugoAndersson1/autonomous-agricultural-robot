import json
import tkinter as tk
from tkinter import messagebox 
from ATmega_Handler import PItoATmega 
class Layout: 
    def __init__(self):
        pass

    def init_variables(self):
        self.root.title("Robot Control Center")
        self.root.geometry("1280x960") 
        self.xpos = 0 #robotens pos
        self.ypos = 0 #robotens pos 
        self.left_speed = 0.0
        self.right_speed = 0.0

        # --- ROBOTENS LOGIK-VARIABLER ---
        self.autonomous = False
        self.is_stopped = True
        self.timer_running = False 
        self.elapsed_time = 0
        self.robot_data = { 
            "Hinder": tk.StringVar(value= "Ej detekterat"),
            "Hastighet": tk.StringVar(value= "1.0 m/s"), 
            "Startposition": tk.StringVar(value=f"(x,y) = ({self.xpos}, {self.ypos})"),
            "Gödslat": tk.StringVar(value= "0%"), 
            "Dubbelgödslat": tk.StringVar(value= "0%")
        }   
        
        # Kartans storlek
        self.canvas_width = 800
        self.canvas_height = 800
        self.x = 0
        self.y = 0 

    def GUI(self): 
        # Anropa funktionerna som bygger upp de olika delarna
        self.top_panel()

        # Skapa mittensektionen som håller karta och högerpanel
        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)

        self.setup_map()
        self.right_panel()

    def top_panel(self): 
        self.top_bar = tk.Frame(self.root)
        self.top_bar.pack(side=tk.TOP, fill=tk.X, padx=20, pady=10)

        # 1. TIDTAGNING (UPPE TILL VÄNSTER)
        self.timer_frame = tk.LabelFrame(self.top_bar, text="Körtid", padx=10, pady=5)
        self.timer_frame.pack(side=tk.LEFT, anchor="nw")
        self.timer_var = tk.StringVar(value="00:00:00")
        self.timer_label = tk.Label(self.timer_frame, textvariable=self.timer_var, font=("Consolas", 14, "bold"), fg="blue")
        self.timer_label.pack()

        # 2. KNAPPAR (UPPE TILL HÖGER)
        self.top_control_frame = tk.Frame(self.top_bar)
        self.top_control_frame.pack(side=tk.RIGHT)

        self.stop_button = tk.Button(
            self.top_control_frame, text="STARTA ROBOTEN", bg="green", fg="white",
            font=("Arial", 12, "bold"), command=self.change_stop, height=2, width=20,
        )
        self.stop_button.pack(side=tk.RIGHT, padx=10)

        self.mode_button = tk.Button(
            self.top_control_frame, text="LÄGE: Manuell", bg="lightgray",
            font=("Arial", 12, "bold"), command=self.change_mode, height=2, width=20,
        )
        self.mode_button.pack(side=tk.RIGHT, padx=10)

    def setup_map(self): 
        self.map_frame = tk.LabelFrame(
            self.main_container, text="Karta", font=("Arial", 12, "bold"), padx=10, pady=10,
        )
        self.map_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(0, 10))

        # Vi skapar ritytan (Canvas)
        self.canvas = tk.Canvas(
            self.map_frame, width=self.canvas_width, height=self.canvas_height,
            bg="white", highlightthickness=1, highlightbackground="gray",
        )
        self.canvas.pack(fill=tk.BOTH, expand=True)

        # Vi ritar ut en start-robot
        self.robot_body = self.canvas.create_oval(
            195, 195, 205, 205, fill="blue", outline="black"
        )
        self.trail_points = []

    def right_panel(self):
        self.right_panel_container = tk.Frame(self.main_container)
        self.right_panel_container.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))

        # STATUSRUTA
        self.monitor_frame = tk.LabelFrame(
            self.right_panel_container, text="Robot Status", font=("Arial", 10, "bold"), padx=15, pady=15,
        )
        self.monitor_frame.pack(side=tk.TOP, fill=tk.X, pady=(0, 10))
        self.speed_var = tk.StringVar(value="0.0 m/s")
        self.volt_var = tk.StringVar(value="12.0 V")

        tk.Label(self.monitor_frame, text="Hastighet:").grid(row=0, column=0, sticky="w", pady=5)
        tk.Label(self.monitor_frame, textvariable=self.speed_var, font=("Arial", 10, "bold")).grid(row=0, column=1, padx=15)
        tk.Label(self.monitor_frame, text="Spänning:").grid(row=1, column=0, sticky="w", pady=5)
        tk.Label(self.monitor_frame, textvariable=self.volt_var, font=("Arial", 10, "bold")).grid(row=1, column=1, padx=15)

        # REGLERRUTA
        self.control_frame = tk.LabelFrame(
            self.right_panel_container, text="Parametrar", font=("Arial", 10, "bold"), padx=15, pady=5,
        )
        self.control_frame.pack(side=tk.TOP, fill=tk.X) 

        labels = ["KP", "KI", "KD"] 
        self.entries = {}
        for i, label in enumerate(labels):
            tk.Label(self.control_frame, text=f"{label} - parameter").grid(row=i, column=0, sticky="w", pady=1) 
            ent = tk.Entry(self.control_frame, width=10)
            ent.grid(row=i, column=1, padx=5)
            self.entries[label] = ent  
        
        status_labels = [
            ("Detekterat hinder:", "Hinder"), 
            ("Hastighet:", "Hastighet"),
            ("Position:", "Startposition"),
            ("Procentuell andel gödslat:", "Gödslat"),
            ("Andel övergödslat:", "Dubbelgödslat")
        ] 
        offset = len(labels) + 1
        for i, (value, key) in enumerate(status_labels): 
            tk.Label(self.control_frame, text=value).grid(row=i + offset, column=0, sticky="w", pady=5) 
            tk.Label(self.control_frame, textvariable=self.robot_data[key], font=("Arial", 10, "bold")).grid(
                row=i+offset, column=1, sticky="w", padx=15
            )

        self.update_btn = tk.Button(
            self.control_frame, text="UPPDATERA ROBOT", bg="lightblue",
            font=("Arial", 10, "bold"), command=self.send_parameters,
        )
        self.update_btn.grid(row=3, column=0, columnspan=2, pady=20) 

    def update_robot_position(self, new_x_meter, new_y_meter):
        return

    def load_and_draw_map(self, filename):
        try:
            with open(filename, "r") as f:
                data = json.load(f)
            self.draw_boundary(data)
            print(f"Karta inladdad: {len(data)} punkter ritade.")

        except FileNotFoundError:
            messagebox.showerror("Filfel", f"Kunde inte hitta {filename}")
        except json.JSONDecodeError:
            messagebox.showerror("Datafel", "JSON-filen är trasig eller felformaterad.")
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
            pixel_coords, outline="black", fill="#f0f0f0", width=3, smooth=True,
        )