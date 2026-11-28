from datetime import datetime
import os
import platform
import random
import socket
import threading
import tkinter as tk

HOST = "0.0.0.0"
PORT = 5050
NOTES_FILE = "bridge_notes.txt"


class BridgeServerGUI:

  def __init__(self, root):
    self.root = root
    self.root.title("MyPhoneBridge Server")
    self.root.geometry("580x400")

    self.pair_code = self.make_code()
    self.running = True

    tk.Label(
        root, text="MyPhoneBridge Server", font=("Arial", 15, "bold"), pady=6
    ).pack()

    self.code_lbl = tk.Label(
        root,
        text=f"Pairing Code: {self.pair_code}",
        font=("Consolas", 18, "bold"),
        fg="#0d47a1",
    )
    self.code_lbl.pack()

    self.status_lbl = tk.Label(
        root,
        text=f"Status: Listening on port {PORT}...",
        font=("Arial", 10, "bold"),
        fg="#2e7d32",
    )
    self.status_lbl.pack(pady=4)

    btn_row = tk.Frame(root)
    btn_row.pack(pady=4)
    tk.Button(
        btn_row, text="New Pairing Code", command=self.new_code, width=16
    ).pack(side=tk.LEFT, padx=4)
    tk.Button(
        btn_row, text="View Notes", command=self.view_notes, width=12
    ).pack(side=tk.LEFT, padx=4)
    tk.Button(
        btn_row, text="Clear Notes", command=self.clear_notes, width=12
    ).pack(side=tk.LEFT, padx=4)

    self.log_box = tk.Text(root, height=12, width=64, state=tk.DISABLED)
    self.log_box.pack(padx=10, pady=6)

    self.thread = threading.Thread(target=self.run_server, daemon=True)
    self.thread.start()

  def make_code(self):
    return f"{random.randint(100000, 999999)}"

  def log(self, msg):
    self.root.after(0, self._append_log, msg)

  def _append_log(self, msg):
    self.log_box.config(state=tk.NORMAL)
    self.log_box.insert(tk.END, msg + "\n")
    self.log_box.see(tk.END)
    self.log_box.config(state=tk.DISABLED)

  def new_code(self):
    self.pair_code = self.make_code()
    self.code_lbl.config(text=f"Pairing Code: {self.pair_code}")
    self.log(f"[INFO] New pairing code generated: {self.pair_code}")

  def view_notes(self):
    if not os.path.exists(NOTES_FILE):
      self.log("[NOTES] No notes saved yet.")
      return
    with open(NOTES_FILE, "r", encoding="utf-8") as f:
      content = f.read().strip()
    self.log("=== SAVED NOTES ===")
    self.log(content if content else "(Empty file)")
    self.log("===================")

  def clear_notes(self):
    with open(NOTES_FILE, "w", encoding="utf-8") as f:
      f.write("")
    self.log("[NOTES] All saved notes cleared.")

  def get_notes_list(self):
    if not os.path.exists(NOTES_FILE):
      return []
    with open(NOTES_FILE, "r", encoding="utf-8") as f:
      return [line.strip() for line in f if line.strip()]

  def count_notes(self):
    return len(self.get_notes_list())

  def get_last_note(self):
    notes = self.get_notes_list()
    if not notes:
      return "No notes saved yet."
    return notes[-1]

  def handle_command(self, cmd):
    lower_cmd = cmd.lower()
    if lower_cmd == "ping":
      return "PONG: Bridge is alive"
    elif lower_cmd == "time":
      return "PC Time: " + datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    elif lower_cmd == "status":
      return "Status: Active | Zero-phone-battery mode"
    elif lower_cmd == "sysinfo":
      return (
          f"PC: {platform.node()} | OS: {platform.system()}"
          f" {platform.release()} | Python: {platform.python_version()}"
      )
    elif lower_cmd == "notes_count":
      return f"Saved Notes Count: {self.count_notes()}"
    elif lower_cmd == "last_note":
      return f"Last Note: {self.get_last_note()}"
    elif lower_cmd.startswith("note "):
      note_text = cmd[5:].strip()
      stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
      with open(NOTES_FILE, "a", encoding="utf-8") as f:
        f.write(f"[{stamp}] {note_text}\n")
      return f"Saved to {NOTES_FILE}: {note_text}"
    else:
      return (
          f"Unknown command '{cmd}'. Try: ping, time, status, sysinfo,"
          " notes_count, last_note, note <text>, exit"
      )

  def run_server(self):
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    try:
      server.bind((HOST, PORT))
      server.listen(5)
      self.log(f"[READY] Server listening on {HOST}:{PORT}")

      while self.running:
        conn, addr = server.accept()
        self.log(f"[CONNECT] Client from {addr}")

        received_code = conn.recv(1024).decode("utf-8").strip()
        if received_code != self.pair_code:
          conn.sendall(b"AUTH_FAILED: Wrong pairing code")
          self.log(f"[REJECT] Wrong code from {addr}: {received_code}")
          conn.close()
          continue

        conn.sendall(b"AUTH_OK: Paired successfully")
        self.log(f"[PAIRED] Device {addr} authenticated.")

        while self.running:
          cmd = conn.recv(1024).decode("utf-8").strip()
          if not cmd:
            break
          self.log(f"[CMD] {cmd}")
          if cmd.lower() == "exit":
            conn.sendall(b"Closing connection.")
            self.log("[CLOSE] Client requested exit.")
            break
          reply = self.handle_command(cmd)
          conn.sendall(reply.encode("utf-8"))

        conn.close()
    except OSError as e:
      self.log(f"[ERROR] {e}")
    finally:
      server.close()


if __name__ == "__main__":
  root = tk.Tk()
  app = BridgeServerGUI(root)
  root.mainloop()