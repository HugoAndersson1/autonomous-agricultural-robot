import tkinter as tk


#######
        #Top panel och timer
#####
class StatusPanel:
    def __init__(self,parent, master_logic):

        # Vi sparar referensen till RobotGUI (master_logic)
        # och parent (fönstret) så att alla funktioner kan nå dem
        self.master = master_logic
        self.parent = parent

        self.main_frame = tk.Frame(self.parent)
        self.main_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10)
            
        #self.notification_label = tk.Label(self.frame, text="", fg="red")
        #self.notification_label.grid(row=5, column=0, columnspan=2)

        self.top_panel()
        self.right_panel()


    def show_notification(self, message, color="red"):
        self.notification_label.config(text=message, fg=color)

    def top_panel(self):
            #ändinrg nedan
            self.top_bar = tk.Frame(self.parent)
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
                command=self.master.change_stop,
                height=2,
                width=20,
            )
            self.stop_button.pack(side=tk.RIGHT, padx=10)

            self.mode_button = tk.Button(
                self.top_control_frame,
                text="LÄGE: Manuell",
                bg="lightgray",
                font=("Arial", 12, "bold"),
                ###ändring!!
                command=self.master.change_mode,
                height=2,
                width=20,
            )
            self.mode_button.pack(side=tk.RIGHT, padx=10)

    ######

            ###Status panel

    #####

    def right_panel(self):
            self.right_panel_container = tk.Frame(self.parent)
            self.right_panel_container.pack(side=tk.RIGHT, fill=tk.Y, padx=(10, 0))
            ######
            self.notification_label = tk.Label(
            self.right_panel_container, 
            text="", 
            font=("Arial", 12, "bold"),
            fg="red",
            wraplength=200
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
        #här är knappar för reglering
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
                    textvariable=self.master.robot_data[key],
                    font=("Arial", 10, "bold"),
                ).grid(row=i + offset, column=1, sticky="w", padx=15)

            self.update_btn = tk.Button(
                self.control_frame,
                text="UPPDATERA ROBOT",
                bg="lightblue",
                font=("Arial", 10, "bold"),
                command=self.master.send_parameters #här uppdateras reglervärden
            )
            self.update_btn.grid(row=2, column=0, columnspan=2, pady=20)
