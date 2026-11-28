import socket

SERVER_IP = "127.0.0.1"  # Same PC test; use PC's IPv4 for another device
PORT = 5050

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((SERVER_IP, PORT))
print("Connected to MyPhoneBridge Server! Type 'exit' to quit.")

while True:
  cmd = input("Command> ").strip()
  if not cmd:
    continue
  client.sendall(cmd.encode("utf-8"))
  reply = client.recv(1024).decode("utf-8")
  print("Server reply:", reply)
  if cmd.lower() == "exit":
    break

client.close()