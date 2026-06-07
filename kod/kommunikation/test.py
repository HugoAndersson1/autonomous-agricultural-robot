# pi_receiver.py
import socket


def start_pi_node(ip="0.0.0.0", port=12345):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind((ip, port))
        s.listen()
        print(f"Pi väntar på data på port {port}...")

        while True:
            conn, addr = s.accept()
            with conn:
                data = conn.recv(1024).decode("utf-8")
                if data:
                    print(f"Mottaget från PC: {data}")

                    # HÄR SKER 2-VÄGS: Skicka svar tillbaka
                    svar = f"Pi bekräftar: Jag tog emot '{data}'"
                    conn.sendall(svar.encode("utf-8"))


if __name__ == "__main__":
    start_pi_node()
