import time
import math
import random
import json
from collections import deque

class MockSocket:
    """Simulerar en nätverksanslutning."""
    def recv(self, buffer_size):
        # Simulerar inkommande JSON-kommandon från ett GUI
        time.sleep(0.1) # Simulera nätverkslatens
        mock_command = {
            "is_stopped": False,
            "Command": "MOVE",
            "x_val": 0.5,
            "y_val": 0.8,
            "z_val": 0
        }
        return (json.dumps(mock_command) + "\n").encode("utf-8")

    def sendall(self, data):
        print(f"[SIMULERING] Skickar data till PC: {data.strip()}")

    def settimeout(self, t): pass

class MockSerial:
    """Simulerar serieporten till ATmega."""
    def __init__(self):
        self.in_waiting = 0
        self.buffer = deque()

    def write(self, packet):
        x = 0 
        #print(f"[SIMULERING] Skriver till ATmega: {list(packet)}")

    def readline(self):
        # Simulerar sensordata: $$tid,hast_L,hast_R,gyro
        t = int(time.time() * 100)
        line = f"$${t},0.5,0.5,0.1\n"
        return line.encode('utf-8')

    def update(self):
        self.in_waiting = 1 # Säg att det alltid finns data att läsa
