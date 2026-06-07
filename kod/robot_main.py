# 1. Stdlib
import asyncio
import math
import os
import queue
import sys
import threading
import queue
import asyncio
import queue
import time
import math
import matplotlib.pyplot as plt
from multiprocessing import Value, Array, Process, Event, Queue, Manager, Lock
import csv


# 2. sys.path innan egna importer
#sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 3. Tredjepartsbibliotek
import serial
from Comms.ATmega_Handler import ATMEGA_TO_PI, PI_TO_ATmega, PI_TO_ATMEGA_init
from Comms.PC_Handler import PC_Pi_init, PC_to_PI, PI_to_PC

from Simulation.mock_connection import MockSerial
import Simulation.Visionen_Simulator as Visionen_Simulator
# 4. Egna moduler
"""
from ATmega_Handler import ATMEGA_TO_PI, PI_TO_ATmega, PI_TO_ATMEGA_init
from PC_Handler import PC_Pi_init, PC_to_PI

from mock_connection import MockSerial
import Visionen_Simulator

from PC_Handler import PC_Pi_init
from PC_Handler import PC_to_PI
from PC_Handler import PI_to_PC
"""

from Reglering.PurePursuit import PurePursuit
from Vision import qtm
from Vision import Visionen_to_Pi
from Reglering.bom import Fertilization
from Reglering.PurePursuit import PurePursuit
from Coverage_Path_Planning.cpp import CPP 

# from Reglering.PurePursuit import PurePursuit
# from position import SensorEstimation

PORTSTYR = "/dev/ttyUSB0"
BAUD = 9600
PORTSENSOR = "/dev/ttyUSB1"
POS_FREQ = 30  # Hz
DELTA_T = 1.0 / POS_FREQ

auto_state = False
history = []


def PC_RPI_main(PC_queue, reconnect_event, pc_pi_init):

    pc_to_pi = PC_to_PI(pc_pi_init.PC_queue, pc_pi_init.conn)
    # main loop som hanterar kommunikation
    while True:  # inbyggd wait på 0.1s som ser till att vi inte slösar
        # Tar emot data från PC
        if reconnect_event.is_set():
            print("Förlorade anslutning, återansluter...")
            pc_pi_init.accept_connection_with_PC()
            reconnect_event.clear()

        # Denna hämtar data och lägger på PC_queue
        pc_to_pi.recieve_data_to_RPI_from_PC(reconnect_event)

def RPI_PC_main(pc_pi_init, reconnect_event, shared_x, shared_y, shared_R, shared_BOM, position_lock,shared_pp_data):
    pi_to_pc = PI_to_PC(pc_pi_init.conn)

    while True:
        start_time = time.time()
        with position_lock:
            x = shared_x.value
            y = shared_y.value
            R = list(shared_R)
            BOM = list(shared_BOM)
            #BOM = [255, 255, 255]
            # Hämta PurePursuit-datan i samma lock
        with shared_pp_data.get_lock():
            pp_list = list(shared_pp_data)

        R00 = R[0]
        R10 = R[3]
        delta = math.atan2(R10, R00)
        #print("vi kollar hur Bommen ser ut",BOM)
        pi_to_pc.send_data_to_PC_from_RPI("Godsel", x, y, R, BOM, pp_list)
        delta_time = time.time() - start_time
        sleep_time = DELTA_T - delta_time
        if sleep_time > 0:
            time.sleep(sleep_time)

def send_drive_cmd_to_ATmega(reconnect_event, auto_on, ATM_init, simulation,position_lock,shared_BOM):
    # skapa instas av klassen
    pi_to_ATm = PI_TO_ATmega(
        ATM_init.serstyr, ATM_init.sersensor, ATM_init.PC_queue, ATM_init.ATmega_queue
    )
    pi_to_ATm.turn_off_led()

    # main loop som hanterar kommunikation
    while True:
        # kollar först vad för command och skickar sedan data till ATmega
        try:
            (
                is_stopped,
                command,
                x,
                y,
                bom,
            ) = ATM_init.PC_queue.get(timeout = 0.001)  # för att inte slösa processingpower kanske måste bli kortare tid

            if command == "connection_timed_out":
                pi_to_ATm.emergency_stop()
                reconnect_event.set()
                auto_on.clear()

            if command == "GUI_STOPP":
                auto_on.clear()  # <- VIKTIGT! Säkerhetsspärr även här
                pi_to_ATm.emergency_stop()

            elif command == "MANUAL":
                auto_on.clear()
                pi_to_ATm.send_cmd_manual(x, y)

            elif command == "AUTONOMOUS":
                auto_on.set()

            elif command == "UPDATE_PARA":
                print(f"Uppdaterar parametrar: steering={x}, speed={y}")
                pi_to_ATm.change_command_auto(x, y)
                continue

            elif command == "LED":
                #print("vi kommer hit",x,y,bom)
                pi_to_ATm.turn_on_led(x, y, bom)
                with position_lock:
                    shared_BOM[2] = x
                    shared_BOM[1] = y
                    shared_BOM[0] = bom

            elif command == "STOP":
                auto_on.clear()  # <- VIKTIGT! Säkerhetsspärr även här
                pi_to_ATm.emergency_stop()

            elif command == "DRIVE" and not auto_on.is_set():
                #print("DRIVE: ",x , y )
                auto_on.clear()
                pi_to_ATm.send_cmd_manual(x, y)

            elif command == "AUTO_DRIVE" and auto_on.is_set():
                pi_to_ATm.motion_command_auto(x, y)

            else:
                print("Inget kommando")

            if (x, y) == (0, 0) and not command == "LED":
                pi_to_ATm.send_stop()

        except queue.Empty:
            pass

def position_R_loop(ATM_init, shared_x, shared_y, shared_R, simulation, VisionenSimulator, position_lock):
    """
    ATm_to_pi = ATMEGA_TO_PI(ATM_init.serstyr,
                            ATM_init.sersensor,
                            ATM_init.PC_queue,
                            ATM_init.ATmega_queue)
    SE = SensorEstimation()
    """


    while True:
        start_time = time.time()

        try:
            if not simulation:
                x,y,R = Visionen_to_Pi.get_state()
            #print(f"här är x , y, R: {x}, {y}, {R}")
            else:
                x,y,R = VisionenSimulator.get_data()
                    #print("x: ", x, "y: ", y, "R: ", R)
                #print("hellu", x, y, R)
                # Töm kön helt innan du lägger in nytt värde
            if x is not None and y is not None:
                with position_lock:
                    shared_x.value = x
                    shared_y.value = y
                
                with shared_R.get_lock():
                    # R[0] är oftast en lista/array från Visionen
                    for i, v in enumerate(R[0]):
                        shared_R[i] = v

        except Exception as e:
            print("något goofy hände med visiionen", e)
            #visionen_on.clear()

        elapsed_t = time.time() - start_time
        sleep_time = DELTA_T - elapsed_t
        if sleep_time > 0:
            time.sleep(sleep_time)


def start_qtm_in_background():
    """Denna funktion körs i en egen tråd för att inte blockera main"""
    # Vi skapar en ny event-loop för denna specifika tråd
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    loop.run_until_complete(Visionen_to_Pi.run_qtm_connection())

def IO(reconnect_event, 
                  auto_on,  
                  PC_queue, 
                  shared_x, 
                  shared_y, 
                  shared_R,
                  ATm_to_Pi_queue, 
                  shared_BOM,
                  simulation,
                  position_lock,
                  shared_pp
):
    
    pc_pi_init = PC_Pi_init(PC_queue)
    serstyr = None
    sersensor = None
    if not simulation:
        serstyr = serial.Serial(PORTSTYR, BAUD, timeout=1)
        sersensor = serial.Serial(PORTSENSOR, BAUD, timeout=1)
        qtm_thread = threading.Thread(target=start_qtm_in_background, daemon=True)
        qtm_thread.start()
        VisionenSimulator = None
    else:
        print("Vi skriver över serial")
        VisionenSimulator = Visionen_Simulator.PathSimulator()
        serstyr = MockSerial()
        sersensor = MockSerial()

    ATM_init = PI_TO_ATMEGA_init(serstyr, sersensor, PC_queue, ATm_to_Pi_queue)

    # Sov för att låta visionen vakna
    time.sleep(2)

    # Starta command->atmega tråd
    threading.Thread(
        target=send_drive_cmd_to_ATmega,
        daemon=True,
        args=(reconnect_event, auto_on, ATM_init,simulation,position_lock,shared_BOM),
    ).start() #ATmega_queue

    # Starta command->RPi tråd
    threading.Thread(
        target=PC_RPI_main,
        daemon=True,
        args=(PC_queue, reconnect_event, pc_pi_init),
    ).start() #ATmega_queue

    # Skapa visionen->RPi tråd
    threading.Thread(
        target=position_R_loop,
        daemon=True,
        args=(ATM_init, shared_x, shared_y, shared_R, simulation, VisionenSimulator, position_lock),
    ).start()

    threading.Thread(
        target=RPI_PC_main, 
        daemon=True,
        args=(pc_pi_init, reconnect_event, shared_x, shared_y, shared_R, shared_BOM, position_lock,shared_pp)
    ).start()

    while True:
        time.sleep(1)

def startup(simulation):

    try:
        print(f"Startar UART på {PORTSTYR}...")

        PC_queue = Queue()
        ATm_to_Pi_queue = Queue()

        # Process Manager som innehåller process events som kan delas mellan processer
        manager = Manager()
        auto_on = manager.Event()
        reconnect_event = manager.Event()

        position_lock = Lock()

        shared_x = Value('d', 0.0)   # 'd' = double
        shared_y = Value('d', 0.0)
        shared_R = Array('d', 9)
        shared_BOM = Array('i', 3)
        shared_pp_data = Array('d', [0.0, 0.0, 0.0, 0.0]) # px, py, alpha, delta
        
        IO_process = Process(
            target=IO,
            args=(reconnect_event, 
                  auto_on, 
                  PC_queue,
                  shared_x, 
                  shared_y, 
                  shared_R,                  
                  ATm_to_Pi_queue,
                  shared_BOM,
                  simulation, 
                  position_lock,
                  shared_pp_data
                  )
        )

        IO_process.start()
        main(auto_on, PC_queue, shared_x, shared_y, shared_R, position_lock,shared_pp_data,shared_BOM)
        IO_process.join()

    except Exception as e:
        print(f"Fel: {e}")


def main(auto_on, PC_queue, shared_x, shared_y, shared_R, position_lock,shared_pp_data,shared_BOM):
    # 1. Starta Qualisys i en bakgrundstråd!
    # print("Startar Qualisys-tråd...")
    cpp = CPP()
    # skapa instanser som används av main
    pp = PurePursuit(135, 350, 0.5, cpp)  # VAD SKA STOPPAS IN HÄR?
    # Hugo melker tror vi ska ha lookahead max 300mm, behöver
    # även stepsize ändras då vi kör 150 i stepsize??
    fert = Fertilization(cpp)
    print("Make_grid klar")
    history = []
    print(cpp.get_path())

    try:
        while True:
            start_time = time.time()    

            if auto_on.is_set():
                try:
                    x_val = shared_x.value
                    y_val = shared_y.value
                    if x_val is None or y_val is None or list(shared_R) is None:
                        print("Robot borttappad! Står still...")
                        PC_queue.put((True, "STOP", 0, 0, 0))
                    if math.isnan(x_val) or math.isnan(y_val):
                        print("Robot borttappad! Står still...")
                        PC_queue.put((True, "STOP", 0, 0, 0))
                        continue
                    with shared_R.get_lock():
                        current_R = shared_R[:] # Snabbare sätt att kopiera hela arrayen
                    x1, y1, index, headland = pp.compute_steering(x_val, y_val, current_R)

                    b3, b2, b1 = fert.compute_leds(shared_x.value, shared_y.value, list(shared_R), index, headland)
            
                    px,py = pp.return_data()
                    if px is not None and py is not None:
                        with shared_pp_data.get_lock():
                            shared_pp_data[0] = px
                            shared_pp_data[1] = py

                    if x1 == "DÖDA":
                        PC_queue.put((True, "MANUAL", 0, 0, 0))
                        continue
                    else:
                        try:
                            PC_queue.put((False, "AUTO_DRIVE", x1, y1, index))
                            PC_queue.put((False, "LED", b3, b2, b1))
                        except queue.Full:
                            pass

                except Exception as e:
                    print(f"Något gick fel i reglerloopen: {e}")
            
            delta_t = time.time() - start_time
            sleep_time = DELTA_T - delta_t
            if sleep_time > 0:
                time.sleep(sleep_time)
                        
    except KeyboardInterrupt:
        print("\nAvbryter... Skapar sammanställning.")

if __name__ == "__main__":
    simulation = True

    startup(simulation)
