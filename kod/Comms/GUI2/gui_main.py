import tkinter as tk
import queue
from status_panel import StatusPanel
from led_panel import LedPanel
from map_panel import MapPanel
import sys
import os
import threading

parent_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
reglering_path = os.path.join(parent_dir, "Reglering")
comms_path = os.path.join(parent_dir, "Comms")
sys.path.append(reglering_path)
sys.path.append(comms_path)
from cpp import CPP

class RobotGUI:
    def __init__(self, root, atmega_queue):
        # 1. Spara grundläggande referenser
        self.root = root  # Tror att den gör så vi kan köra loopen i main och ändå ha tillgång till root i klassen
        self.ATmega_queue = atmega_queue  # Kön från ATmega till GUI

        # 2. Anropa dina initieringsfunktioner
        self.init_variables()
        self.network_setup()
        self.cpp = CPP()

        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True)
        
        self.status_panel = StatusPanel(self.main_container, self)
        self.led_panel = LedPanel(self.main_container, self)
        self.map_panel = MapPanel(self.main_container,self, self.cpp)

        self.keybindings()
        self.heartbeat()
        # 3. Bygg hela gränssnittet
        self.GUI()
        self.update_gui_loop()

        # 4. Starta dataloopen
        #self.get_sensordata()

    def init_variables(self):
        self.root.title("Robot Control Center")
        self.root.geometry("1600x800")
        self.xpos = 0  # robotens pos
        self.ypos = 0  # robotens pos
        self.previous_data = []
        self.left_speed = 0.0
        self.right_speed = 0.0
        self.turn_weight = 0.5
        self.DELTA_T = 1/60
        self.render_counter = 0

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
        #self.canvas_width = 1200 #800
        #self.canvas_height = 800 #800
        self.x = 0
        self.y = 0
        #self.bom()

    def network_setup(self):
        from PC_Sender import PiClient
        self.robot = PiClient(ip="192.168.0.125", port=12345)
        #self.robot = PiClient(ip="172.30.175.226", port=12345)
        self.robot.connect(self.ATmega_queue)

        self.listed_thread = threading.Thread(
            target=self.robot._listen_for_data,
            args=(self.ATmega_queue,),
            daemon=True
        ).start()

    def GUI(self):
        # Anropa funktionerna som bygger upp de olika delarna
        #self.top_panel()

        # Skapa mittensektionen som håller karta och högerpanel
        self.main_container = tk.Frame(self.root)
        self.main_container.pack(fill=tk.BOTH, expand=True, padx=20, pady=10)
        #self.bom_panel()
        # self.setup_map()
        #self.set_up_map()
        #self.right_panel()

    def update_gui_loop(self):
        try:
            should_render = False
            while not self.ATmega_queue.empty():
                data = self.ATmega_queue.get_nowait()

                cmd = data.get("Command")
                x = data.get("x_val")
                y = data.get("y_val")
                R = data.get("R")
                BOM = data.get("BOM")
                pp_data = data.get('pp')

                if cmd == "Godsel":
                    self.render_counter += 1
                    self.previous_data.append((x, y, R))
                    self.map_panel.update_robot_path(x, y,pp_data)
                    if BOM[0] > 0 or BOM[1] > 0 or BOM[2] > 0:
                        #print("kmr vi in i bom?")
                        self.map_panel.draw_gödsel(x, y, R, BOM)
                    if self.render_counter % 5 == 0:
                        should_render = True
                    if self.render_counter % 60 == 0: # Ungefär varannan sekund vid 30Hz
                        self.map_panel.update_fertilized_area()
                if should_render:
                    self.map_panel.canvas.draw_idle()
        except queue.Empty:
            pass

        self.root.after(20, self.update_gui_loop)

    def update_timer(self):
            if not self.is_stopped:
                self.elapsed_time += 1
                hours, rem = divmod(self.elapsed_time, 3600)
                minutes, seconds = divmod(rem, 60)
                self.status_panel.timer_var.set(f"{hours:02}:{minutes:02}:{seconds:02}")
                self.root.after(1000, self.update_timer)
            else:
                self.timer_running = False
    
    def keybindings(self):
        self.pressed_keys = set()
        self.root.bind("<KeyPress>", self.key_pressed)
        self.root.bind("<KeyRelease>", self.key_released)
        self.active_keys = set()


    def show_notification(self, message, color="red", duration_ms=3000):
        """Visar ett icke-blockerande meddelande som försvinner efter duration_ms."""
        self.status_panel.notification_label.config(text=message, fg=color)
        # Använd after för att rensa meddelandet utan att frysa GUI:t
        self.root.after(duration_ms, lambda: self.status_panel.notification_label.config(text=""))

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
            self.status_panel.stop_button.config(text="STARTA ROBOTEN", bg="green")
            self.status_panel.show_notification("Roboten stoppad.", color="green")
            
            # Skicka stoppkommando till robot_main
            self.send_robot_command("GUI_STOPP", 0, 0, 0)
        else:
            # LÄGE: ROBOTEN ÄR NU STARTAD
            self.status_panel.stop_button.config(text="STOPPA ROBOTEN", bg="red")
            
            if not self.timer_running:
                self.timer_running = True
                self.update_timer() 

            # Aktivera det läge som sattes i change_mode
            if self.autonomous: 
                self.send_robot_command("AUTONOMOUS", 0, 0, 0) 
                self.show_notification("Autonom körning startad!", color="green")
            else: 
                self.send_robot_command("MANUAL", 0, 0, 0)
                self.status_panel.show_notification("Manuellt läge redo. Använd WASD.", color="green")

    def change_mode(self):
        # Spärr: Tillåter endast byte av läge om roboten står still
        if self.is_stopped: 
            # Uppdatera ENBART gränssnittet och den lokala variabeln
            self.autonomous = not self.autonomous
            if self.autonomous:
                self.status_panel.mode_button.config(text="LÄGE: AUTONOMOUS", bg="lightgreen")
            else:
                self.status_panel.mode_button.config(text="LÄGE: MANUAL", bg="lightgray")
                
            self.show_notification("Körläge valt. Tryck på STARTA ROBOTEN för att aktivera.", color="blue")
        else:
            self.show_notification("Säkerhetsspärr: Du måste stanna roboten helt innan du byter körläge!", color="red")
   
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
            #self.send_robot_command(None, None, None, None)
        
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
        
            self.send_robot_command(
               "DRIVE", self.x, self.y, 0)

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

        #if self.is_stopped: #and (command == "DRIVE" or command == "STOP")
            #return
        print(self.is_stopped)
        current_data = {
            "is_stopped": self.is_stopped,
            "Command": command,
            "x_val": x,
            "y_val": y,
            "z_val": z,
        }
        #print(f"här är datan vi skickar{current_data}")
        #print(f"här är gamla_datan vi skickar{self.last_sent_data}")
        if current_data != self.last_sent_data:
            self.robot.send_command(current_data)  # Skickar bara iväg datan
            self.last_sent_data = current_data
        
    def send_parameters(self):
        print("nu är vi i send parameters")
        try:
            steering_strength = float(self.status_panel.entries["steering"].get())
            speed = float(self.status_panel.entries["speed"].get())
            #tänker att detta skickas till PI
            self.send_robot_command("UPDATE_PARA", steering_strength, speed, 0)
            
        except ValueError:
            self.show_notification(f"Parameterfel: Båda parametrar måste uppdateras!")

    

if __name__ == "__main__":
    import queue

    mock_queue = queue.Queue()  # Skapa en tom kö för test

    root = tk.Tk()
    app = RobotGUI(root, mock_queue)
    root.mainloop()
