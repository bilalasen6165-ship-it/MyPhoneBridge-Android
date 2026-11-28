from datetime import datetime
import random
import socket

HOST = "0.0.0.0"
PORT = 5050
PAIR_CODE = f"{random.randint(100000, 999999)}"
NOTES_FILE = "bridge_notes.txt"

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.bind((HOST, PORT))
server.listen(1)

print("=== MYPHONEBRIDGE SMART SERVER ===")
print("Pairing Code:", PAIR_CODE)
print(f"Listening on port {PORT}...")

conn, addr = server.accept()
print("Connected from:", addr)

received_code = conn.recv(1024).decode("utf-8").strip()
if received_code != PAIR_CODE:
  conn.sendall(b"AUTH_FAILED: Wrong pairing code")
  conn.close()
  server.close()
  raise SystemExit

conn.sendall(b"AUTH_OK: Paired successfully")

while True:
  cmd = conn.recv(1024).decode("utf-8").strip()
  if not cmd:
    break

  lower_cmd = cmd.lower()
  if lower_cmd == "exit":
    conn.sendall(b"Closing connection.")
    break
  elif lower_cmd == "ping":
    reply = "PONG: Bridge is alive"
  elif lower_cmd == "time":
    reply = "PC Time: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
  elif lower_cmd == "status":
    reply = "Status: Active | Zero-phone-battery mode"
  elif lower_cmd.startswith("note "):
    note_text = cmd[5:].strip()
    stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with open(NOTES_FILE, "a", encoding="utf-8") as f:
      f.write(f"[{stamp}] {note_text}\n")
    reply = f"Saved to {NOTES_FILE}: {note_text}"
  else:
    reply = f"Unknown command '{cmd}'. Try: ping, time, status, note <text>, exit"

  conn.sendall(reply.encode("utf-8"))

conn.close()
server.close()