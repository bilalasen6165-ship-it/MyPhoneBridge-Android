import socket

SERVER_IP = "127.0.0.1"
PORT = 5050

code = input("Enter 6-digit pairing code: ").strip()

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect((SERVER_IP, PORT))
client.sendall(code.encode("utf-8"))

auth_reply = client.recv(1024).decode("utf-8")
print("Server:", auth_reply)

if auth_reply.startswith("AUTH_OK"):
  while True:
    cmd = input("Command> ").strip()
    if not cmd:
      continue
    client.sendall(cmd.encode("utf-8"))
    reply = client.recv(1024).decode("utf-8")
    print("Server:", reply)
    if cmd.lower() == "exit":
      break

client.close()