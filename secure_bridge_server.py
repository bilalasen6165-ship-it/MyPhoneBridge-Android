import random
import socket

HOST = "0.0.0.0"
PORT = 5050
PAIR_CODE = f"{random.randint(100000, 999999)}"

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind((HOST, PORT))
server.listen(1)

print("=== MYPHONEBRIDGE SECURE SERVER ===")
print("Pairing Code:", PAIR_CODE)
print(f"Waiting for connection on port {PORT}...")

conn, addr = server.accept()
print("Connected from:", addr)

received_code = conn.recv(1024).decode("utf-8").strip()
if received_code != PAIR_CODE:
  conn.sendall(b"AUTH_FAILED: Wrong pairing code")
  print("Rejected connection: wrong pairing code.")
  conn.close()
  server.close()
  raise SystemExit

conn.sendall(b"AUTH_OK: Paired successfully")
print("Device paired! Ready for commands.")

while True:
  cmd = conn.recv(1024).decode("utf-8").strip()
  if not cmd:
    break
  print("Command:", cmd)
  if cmd.lower() == "exit":
    conn.sendall(b"Closing connection.")
    break
  conn.sendall(f"Executed: {cmd}".encode("utf-8"))

conn.close()
server.close()