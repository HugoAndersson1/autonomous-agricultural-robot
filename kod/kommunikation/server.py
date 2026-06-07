import socket

s = socket.socket()

s.bind(("0.0.0.0", 12345))

s.listen(1)

print("Väntar på anslutning från PC, ahahahhahah")

conn, addr = s.accept()

print(f"kolla adresse {addr}")  

print(conn.recv(1024).decode())

conn.close()
