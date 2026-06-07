import json
import tkinter as tk
from tkinter import messagebox 
from ATmega_Handler import PItoATmega 

class GUIfunctions: 
    def __init__(self):
        pass 

    def network_setup(self): 
        from PC_Sender import PiClient
        self.robot = PiClient(ip="192.168.1.227", port=12345)
        self.robot.connect(self.ATmega_queue)  

    def keybindings(self): 
        self.pressed_keys = set()
        self.active_keys = set() 
        self.root.bind("<KeyPress>", self.key_pressed)
        self.root.bind("<KeyRelease>", self.key_released) 
    
    def update_timer(self):
        if not self.is_stopped:
            self.elapsed_time += 1
            hours, rem = divmod(self.elapsed_time, 3600)
            minutes, seconds = divmod(rem, 60)
            self.timer_var.set(f"{hours:02}:{minutes:02}:{seconds:02}")
            self.root.after(1000, self.update_timer)
        else:
            self.timer_running = False

    def change_stop(self):
        self.is_stopped = not self.is_stopped
        if self.is_stopped:
            self.stop_button.config(text="STARTA ROBOTEN", bg="green")
        else:
            self.stop_button.config(text="STOPPA ROBOTEN", bg="red")
            if not self.timer_running:
                self.timer_running = True
                self.update_timer() 

    def get_sensordata(self): 
        try:  
            data = self.ATmega_queue.get(block=False) 
            self.sensor_1 = data[0]
            self.left_speed = self.calc_speeddata(data[1]) 
            self.right_speed = self.calc_speeddata(data[2]) 
            self.sensor_4 = data[3] 
            
            visnings_text = f"{self.right_speed} m/s"
            self.robot_data["Hastighet"].set(visnings_text)
            self.speed_var.set(visnings_text)               

        except: 
            pass 

        self.root.after(100, self.get_sensordata)

    def calc_speeddata(self, data): 
        try:   
            data1 = int(data)
            data2 = data1/10000 
            return float(data2)
        except: 
            return -10000.00000

    def change_mode(self):
        if self.is_stopped == True:
            self.autonomous = not self.autonomous
            self.mode_button.config(
                text="LÄGE: AUTONOM" if self.autonomous else "LÄGE: MANUELL",
                bg="lightgreen" if self.autonomous else "lightgray",
            )
        else:
            messagebox.showwarning(
                "Säkerhetsspärr", "Du måste stanna roboten helt innan du byter körläge"
            )

    def send_parameters(self):
        if self.is_stopped == False:
            messagebox.showwarning(
                "Säkerhetsspärr",
                "Du måste stanna roboten helt innan du byter variabelvärden",
            )
            return 
        kp_text = self.entries["KP"].get() 
        ki_text = self.entries["KI"].get() 
        kd_text = self.entries["KD"].get() 
        if not kp_text or not ki_text or not kd_text:
            messagebox.showwarning("Uppdatera alla parameterar", "detta är en PID")  
            return
        try:
            self.kp = float(kp_text)
            self.ki = float(ki_text)
            self.kd = float(kd_text)
            messagebox.showinfo("System", "Parametrar uppdaterade!")
        except ValueError:
            messagebox.showerror("Datafel", "Använd siffror och punkt.")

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

        key = event.keysym.lower()

        if key not in self.pressed_keys:
            self.pressed_keys.add(key)
            
            if key  == "w" or key == "s": 
                self.key_pressed_y(key)
            elif key == "a" or key == "d":
                self.key_pressed_x(key)

            if self.x == 0 and self.y == 0:
                self.send_robot_command("STOP", 0 , 0)
            else:
                self.send_robot_command("DRIVE", self.x, self.y) 

    def key_released(self, event):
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
                
            self.send_robot_command("DRIVE", self.x, self.y)

    def send_robot_command(self, command, x, y):
        if self.is_stopped:
            return

        data = {"command": command, "x_val": x, "y_val": y}
        self.robot.send_command(data)
