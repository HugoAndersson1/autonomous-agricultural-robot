import math
import time

class PI_TO_ATMEGA_init:
    def __init__(self, ser_styr, ser_sensor, PC_queue, ATmega_queue):
        self.serstyr = ser_styr 
        self.sersensor = ser_sensor
        self.PC_queue = PC_queue
        self.ATmega_queue = ATmega_queue

class ATMEGA_TO_PI(PI_TO_ATMEGA_init):
    def __init__(self,serstyr,sersensor,PC_queue,ATmega_queue):
        super().__init__(serstyr, sersensor, PC_queue, ATmega_queue)


    def recive_data_to_RPI_from_ATmega(self):
        if self.sersensor.in_waiting > 0:
            try:
                line = self.sersensor.readline().decode('utf-8').strip()
                if "$$" in line:
                    # Ta bort $$ först
                    raw = line.removeprefix("$$") 
                    #print(f"vi kan se här vad raw_datan är så vi når 'kommandon'{raw}")
                    
                    # FIX 2: Splitta den RENSADE strängen (raw), inte originalet (line)
                    parts = raw.split(",")
                    if len(parts) >= 4:
                        tid = parts[0]
                        data_L = parts[1] # Hastighet vänster
                        data_R = parts[2] # Hastighet höger (self.right_speed)
                        gyro = parts[3]
                        
                        # FIX 3: Använd samma namn som i __init__
                        self.ATmega_queue.put((tid, data_L, data_R, gyro))

                        #print(f"Data lagd i kö: {parts}")
            except Exception as e:
                print(f"Kunde inte tolka UART-data: {e}")

class PI_TO_ATmega(PI_TO_ATMEGA_init):
    def __init__(self,serstyr,sersensor,PC_queue,ATmega_queue):
        super().__init__(serstyr,sersensor,PC_queue,ATmega_queue)
        self.steering_strength = 1.0
        self.speed = 1.0
    
    def send_cmd_manual(self, x, y, turn_weight = 0.5):
        #A --> (-1,0)
        #D --> (1,0)
        #W --> (0,1)
        #S --> (0,-1)

        if y > 0:
            left  = y - (x * turn_weight)
            right = y + (x * turn_weight)
        elif y < 0: 
            left  = y + (x * turn_weight)
            right = y - (x * turn_weight)
        else:
            left  = x
            right = -x
        self.norm_and_send_manual(left,right)

    def change_command_auto(self, steering_strength, speed):
        self.steering_strength = steering_strength
        self.speed = speed
        print(f"NYA PARAMETRAR: {self.steering_strength}, {self.speed}")
    
    def motion_command_auto(self,left,right):
        #encoded_left = self.encode_data(left)
        #encoded_right = self.encode_data(right)
        #print("Detta skickas till hjulen auto: ",left, right)
        packet = bytearray([ord("["), int(left), int(right), ord("]")])
        self.serstyr.write(packet)

    def norm_and_send(self,left,right):
        # Normera till [-1.0, 1.0]
        max_val = max(abs(left), abs(right), 1.0)
        left  /= max_val
        right /= max_val
        encoded_left = self.encode_data_auto(left)
        encoded_right = self.encode_data_auto(right)
        #print("Detta skickas till hjulen: ",encoded_left, encoded_right)
        packet = bytearray([ord("["), encoded_left, encoded_right, ord("]")])
        self.serstyr.write(packet)

    def encode_data(self, val):
        if val >= 0:
            return int(val * 127)        
        else:
            return int(abs(val) * 127) + 128 

    def send_stop(self):
        """Skickar specialkommandot [ S S ]"""
        # ord('S') blir 83
        packet = bytearray([ord("["), ord("S"), ord("S"), ord("]")])
        self.serstyr.write(packet)

        # ser.flush()

    def turn_on_led(self, left, middle, right):
        # format: {,left, right}
        packet = bytearray([ord("{"), left, middle, right, ord("}")])
        self.serstyr.write(packet)

    def turn_off_led(self):
        packet = bytearray([ord("{"), 0, 0, 0, ord("}")])
        self.serstyr.write(packet)
    
    def emergency_stop(self):
        self.send_stop()
        self.turn_off_led()
