# robot_client.py
import json
import socket


class PiClient:
    def __init__(self, ip="192.168.0.125", port=12345):
        self.ip = ip
        self.port = port
        self.s = None
        self.connected = False

    def connect(self, queue_to_gui=None):
        try:
            self.s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            self.s.settimeout(3.0)
            self.s.connect((self.ip, self.port))
            self.connected = True
            print("Ansluten till Raspberry Pi!")

        except Exception as e:
            print(f"Anslutningsfel: {e}")
            self.connected = False

        return self.connected

    def _listen_for_data(self, ATmega_queue):
        print("Lyssnartråd startad...")
        buffer = ""

        while self.connected:
            #print("While self.connected")

            try:
                self.s.settimeout(0.2)
                #print("Väntar på data...")
                data = self.s.recv(4096)

                #print("efter läsning")

                if not data:
                    print("RPI stängde anslutningen.")
                    self.connected = False
                    break

                buffer += data.decode("utf-8")

                #print("efter lagt på buffern")

                while "\n" in buffer:

                    line, buffer = buffer.split("\n", 1)

                    line = line.strip()

                    if line:
                        try:
                            msg = json.loads(line)
                            if msg.get("Command") == "Godsel":
                                ATmega_queue.put(msg)
                                #print("SKICKAT DATA TILL KÖ")

                        except json.JSONDecodeError:
                            print(f"Kunde inte tolka JSON: {line}")

            except socket.timeout:
                continue

            except Exception as e:
                print("EXAKT FEL:", repr(e))


    def send_command(self, data):
        if not self.connected:
            print("Ej ansluten, kan inte skicka.")
            return

        try:
            # Lösning: Packa JSON till en sträng och lägg till radbrytning
            message = json.dumps(data) + "\n"
            #print(message)
            # print(message)
            self.s.sendall(message.encode("utf-8"))
        except Exception as e:
            print(f"Sändningsfel: {e}")
            self.connected = False
