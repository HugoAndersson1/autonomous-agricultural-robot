# Importera dina originalklasser här (anta att de ligger i robot_classes.py)
# from robot_classes import PC_to_PI, PI_TO_ATmega, ATMEGA_TO_PI

import threading
from queue import Queue
import time
import math

from mock_connection import MockSocket
from mock_connection import MockSerial

from ATmega_Handler import PI_TO_ATMEGA_init
from ATmega_Handler import ATMEGA_TO_PI
from ATmega_Handler import PI_TO_ATmega


from PC_Handler import PC_Pi_init
from PC_Handler import PC_to_PI

from Reglering.PurePursuit import PurePursuit
from Reglering import Visionen_to_Pi


def start_qtm_simulation():
    def simulate_loop():
        # Vi antar att 'state' och 'state_lock' är importerade 
        # från din Visionen/QTM-fil
        from Reglering.Visionen_to_Pi import state, state_lock
        
        t = 0
        print("[SIMULERING] QTM-tråd startad.")
        while True:
            with state_lock:
                # Simulera en enkel bana så att Pure Pursuit har något att jobba med
                state["x"] = 1500 + 500 * math.cos(t)
                state["y"] = 1500 + 500 * math.sin(t)
                # Simulera en rotationsmatris (Z-axel rotation)
                state["R"] = [[math.cos(t), -math.sin(t), 0, 
                             math.sin(t), math.cos(t), 0, 
                             0, 0, 1]]
            t += 0.1
            time.sleep(0.1) # 10Hz uppdatering

    # Starta som en daemon-tråd så den dör när huvudprogrammet stängs
    sim_thread = threading.Thread(target=simulate_loop, daemon=True)
    sim_thread.start()

def run_simulation():
    # 1. Setup Köer
    pc_queue = Queue()
    atmega_queue = Queue()
    
    # 2. Setup Mock-hårdvara
    mock_conn = MockSocket()
    mock_ser_styr = MockSerial()
    mock_ser_sensor = MockSerial()

    # 3. Initiera dina befintliga klasser med mock-objekten
    # Vi hoppar över PC_Pi_init eftersom den försöker öppna riktiga sockets
    receiver = PC_to_PI(pc_queue, mock_conn)
    sender_to_atmega = PI_TO_ATmega(mock_ser_styr, mock_ser_sensor, pc_queue, atmega_queue)
    reader_from_atmega = ATMEGA_TO_PI(mock_ser_styr, mock_ser_sensor, pc_queue, atmega_queue)

    start_qtm_simulation()

    print("--- Startar Simulering ---")

    try:
        while True:
            # Simulera mottagning från PC (GUI)
            reconnect_event = threading.Event()
            receiver.recieve_data_to_RPI_from_PC(reconnect_event)

            from Reglering.Visionen_to_Pi import get_state
            curr_x, curr_y, _ = get_state()
            # print(f"Simulerad position: {curr_x:.1f}, {curr_y:.1f}")

            reconnect_event = threading.Event()
            receiver.recieve_data_to_RPI_from_PC(reconnect_event)
            
            # Kolla om vi fick något i kön
            if not pc_queue.empty():
                cmd = pc_queue.get()
                print(f"Hanterar kommando: {cmd}")
                # Skicka vidare till (fejkade) hjul
                sender_to_atmega.send_cmd_manual(cmd[2], cmd[3])

            # Simulera läsning av sensorer
            mock_ser_sensor.update()
            reader_from_atmega.recive_data_to_RPI_from_ATmega()
            
            if not atmega_queue.empty():
                s_data = atmega_queue.get()
                print(f"Sensordata från ATmega: {s_data}")

            time.sleep(0.5)
            
    except KeyboardInterrupt:
        print("Simulering avslutad.")

if __name__ == "__main__":
    run_simulation()