import socket

HOST = "0.0.0.0"  # Listen on all local network interfaces
PORT = 5050  # Bridge port

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind((HOST, PORT))
server.listen(1)

print(f"MyPhoneBridge Server listening on port {PORT}...")
conn, addr = server.accept()
print("Connected from:", addr)

while True:
  data = conn.recv(1024).decode("utf-8").strip()
  if not data:
    break
  print("Received command:", data)
  if data.lower() == "exit":
    conn.sendall(b"Closing connection.")
    break
  conn.sendall(f"OK: {data}".encode("utf-8"))

conn.close()
server.close()