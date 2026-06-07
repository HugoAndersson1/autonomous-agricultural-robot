import json
import socket
import time
from queue import Queue

# Inställningar för Serieport (till ATmega)
# Byt '/dev/ttyACM0' till den port din ATmega är ansluten till
class PC_Pi_init:
    def __init__(self,
            PC_queue,
            #ATmega_queue,
            ip="192.168.0.125",
            #ip="192.168.2.227",

            port=12345,
            serial_port="/dev/ttyACM0",
                    ):
            self.kommando = None
            self.is_stopped = True
            self.x = 0
            self.y = 0
            self.bom = 0
            self.ser = None
            self.ip = ip
            self.port = port
            self.PC_queue = PC_queue
            #self.ATmega_queue = ATmega_queue

            self.start_robot_core()
            self.accept_connection_with_PC()
            # self.serial_port = serial_port
            print("Initiering PC_Handler klar")

    def start_robot_core(self, ip="0.0.0.0", port=12345):
        self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.s.bind((ip, port))
        self.s.listen(1)
        print("Server startad")

    def accept_connection_with_PC(self):
        self.conn, self.addr = self.s.accept()
        self.conn.settimeout(
            0.1
        )  # Låter recv() timeouta så sensordata skickas kontinuerligt
        self.last_heartbeat = time.time()
        print(f"PC ansluten: {self.addr}")
        
class PC_to_PI():
    def __init__(self, PC_queue, conn):
        self.PC_queue = PC_queue
        self.conn = conn
        self.last_heartbeat = time.time()
    
    def recieve_data_to_RPI_from_PC(self,reconnect_event):
        try:
            raw_data = self.conn.recv(1024).decode("utf-8")
            delta_t = time.time() - self.last_heartbeat
            if delta_t > 5.0 and (not reconnect_event.is_set()):
                #self.PC_queue.put((True, "connection_timed_out", 0, 0, 0))
                #true ty self.isstopped = true
                pass
            if not raw_data:
                return None

            # Dela upp inkommande data vid varje radbrytning.
            # Löser problemet när TCP slår ihop flera meddelanden till ett stort.
            lines = raw_data.split("\n")

            for line in lines:
                if line.strip():  # Säkerställ att raden faktiskt innehåller text
                    try:
                        data = json.loads(line)
                        #print("data.get:")
                        #print(data.get("State"),"\n")
                        #print(type(data.get("State")))
                        self.is_stopped  = data.get("is_stopped")
                        self.kommando = data.get("Command")
                        self.x = data.get("x_val")
                        self.y = data.get("y_val")
                        self.bom = data.get("z_val")
                        #self.parameters = data.get()
                        
                        # Lägger in i kön som en tupel
                        if self.kommando == "HEARTBEAT":
                            self.last_heartbeat = time.time()
                        #elif self.kommando == "UPDATE_PARA":
                         #   self.PC_queue.put((self.x, self.y))
                        else:
                            self.PC_queue.put((self.is_stopped, self.kommando, self.x, self.y, self.bom))
                        
                    except json.JSONDecodeError:
                        # Om paketet klipptes av på mitten och inte är giltig JSON,
                        # ignorera det bara och gå vidare till nästa rad/paket.
                        pass

        except socket.timeout:
            # Detta är förväntat när vi inte trycker på några knappar.
            pass
        except Exception as e:
            # Fångar upp om anslutningen bryts på något annat sätt
            print(f"Mottagningsfel i PC_Handler: {e}")

        return None

class PI_to_PC():
    def __init__(self, conn):
            self.conn = conn

    def send_data_to_PC_from_RPI(self, kommando, value1, value2, value3, value4,pp_data):
        
        data = {
            "Command" : kommando,
            "x_val" : value1,
            "y_val" : value2,
            "R" : value3,
            "BOM" : value4,
            "pp": pp_data  # [px, py, alpha, delta]
        }
        
        #print(f"send_data: {data}")
        #print("\n")
        try:
            messege = json.dumps(data) + "\n"
            #print("messege: ", messege)
            self.conn.sendall(messege.encode("utf-8"))
            #print("Skickat")
        except Exception as e:
            print(e)
            pass # ignorera fel
