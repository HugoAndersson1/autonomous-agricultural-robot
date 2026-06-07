import asyncio
import csv
import math
import time
import threading
state_lock = threading.Lock()

import qtm

frame_count = 0
state = {"x": 0.0, "y": 0.0, "R": None}



async def run_qtm_connection():
    """
    Ansluter till Qualisys-systemet och skriver ut 6DOF-data i realtid. [cite: 50, 51]
    """
    # Lägg till globalt, innan trådarna startar:
    # IP-adressen är statisk enligt manualen
    qtm_ip = "192.168.0.50"
    # Öppna filen för skrivning
    with open("sensordata.csv", mode="w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["Timestamp_ns", "Source", "X", "Y", "Z"])  # Header

        print(f"Försöker ansluta till QTM på {qtm_ip}...")

        try:
            # Skapa anslutning
            connection = await qtm.connect(qtm_ip)

            if connection is None:
                print("Kunde inte ansluta. Kontrollera:")
                print(
                    "1. Att du är på WIFI 'Visionen' (Lösenord: Visionen2.0!) [cite: 55]"
                )
                print("2. Att QTM-datorn är igång och kör QTM [cite: 9, 79]")
                return

            print("Ansluten till Visionen! Väntar på data...")

            # Callback-funktion som körs för varje paket
            def on_packet(packet):
                # Hämta 6DOF-data från paketet
                global frame_count
                frame_count += 1

                if frame_count % 10 == 0:
                    header, bodies = packet.get_6d()
                    current_time_ns = time.time_ns()

                    if bodies and len(bodies) >= 1:
                        #scd_body = bodies[1]
                        pos = bodies[1][0]  # [position(x,y),rotation(xx,xy .....)]
                        # = positioner xyz
                        rotation = bodies[1][1]  # rotationsmatris
                        if not (math.isnan(pos.x) or math.isnan(pos.y)):
                            try:
                                with state_lock:
                                    # skapar ett state till varje position och rotation
                                    state["x"] = pos.x
                                    state["y"] = pos.y
                                    state["R"] = rotation
                                    # Skriv endast tid, källa, X och Y till CSV
                                    writer.writerow([current_time_ns, "QTM", pos.x, pos.y])
                                    # return pos.x, pos.y, rotation
                            except ValueError:
                                # Förhindrar krasch om sista paketet kommer precis vid avstängning
                                pass

                        # print(f"Första bodyn typ: {type(scd_body)}")
                        # position,rotation = scd_body
                        # print(position.x, position.y,position.z)
                        # print(f"Innehåll i andra bodyn: {scd_body}")
                        # print(frame_count)
                    else:
                        print("Väntar på data... (Inga Rigid Bodies hittades i QTM)")

            # Starta strömmen [cite: 51]
            await connection.stream_frames(components=["6d"], on_packet=on_packet)

            # Håll scriptet vid liv
            while True:
                await asyncio.sleep(1)

        except Exception as e:
            
            print(f"Ett fel uppstod: {e}")


def get_state():
    with state_lock:
        return (
            state["x"],
            state["y"],
            state["R"],
        )  # denna funktion används för att realtidsuppdatera i purepursuit


if __name__ == "__main__":
    try:
        asyncio.run(run_qtm_connection())
    except KeyboardInterrupt:
        print("\nSkriptet avslutat av användaren.")
