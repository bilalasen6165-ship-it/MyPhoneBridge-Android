import socket
import tkinter as tk


class BridgeClientGUI:

  def __init__(self, root):
    self.root = root
    self.root.title("MyPhoneBridge Client")
    self.root.geometry("580x440")
    self.sock = None

    tk.Label(
        root, text="MyPhoneBridge Client", font=("Arial", 15, "bold"), pady=6
    ).pack()

    form = tk.Frame(root)
    form.pack(pady=4)

    tk.Label(form, text="Server IP:").grid(row=0, column=0, padx=4, pady=3)
    self.ip_entry = tk.Entry(form, width=16)
    self.ip_entry.insert(0, "127.0.0.1")
    self.ip_entry.grid(row=0, column=1, padx=4, pady=3)

    tk.Label(form, text="Port:").grid(row=0, column=2, padx=4, pady=3)
    self.port_entry = tk.Entry(form, width=7)
    self.port_entry.insert(0, "5050")
    self.port_entry.grid(row=0, column=3, padx=4, pady=3)

    tk.Label(form, text="Pairing Code:").grid(row=1, column=0, padx=4, pady=3)
    self.code_entry = tk.Entry(form, width=16)
    self.code_entry.grid(row=1, column=1, padx=4, pady=3)

    self.conn_btn = tk.Button(
        form,
        text="Connect",
        command=self.connect_server,
        bg="#1976d2",
        fg="white",
        width=11,
    )
    self.conn_btn.grid(row=1, column=2, padx=3, pady=3)

    self.disc_btn = tk.Button(
        form,
        text="Disconnect",
        command=self.disconnect_server,
        bg="#c62828",
        fg="white",
        width=11,
        state=tk.DISABLED,
    )
    self.disc_btn.grid(row=1, column=3, padx=3, pady=3)

    self.status_lbl = tk.Label(
        root,
        text="Status: Disconnected",
        fg="#b71c1c",
        font=("Arial", 10, "bold"),
    )
    self.status_lbl.pack(pady=3)

    quick = tk.Frame(root)
    quick.pack(pady=4)
    for cmd_name in [
        "ping",
        "time",
        "status",
        "sysinfo",
        "notes_count",
        "last_note",
    ]:
      tk.Button(
          quick,
          text=cmd_name,
          width=10,
          command=lambda c=cmd_name: self.send_command(c),
      ).pack(side=tk.LEFT, padx=2)

    cmd_row = tk.Frame(root)
    cmd_row.pack(pady=4)
    self.cmd_entry = tk.Entry(cmd_row, width=38)
    self.cmd_entry.insert(0, "note ሠላም ከBridge")
    self.cmd_entry.pack(side=tk.LEFT, padx=4)
    tk.Button(
        cmd_row, text="Send", command=self.send_from_entry, width=9
    ).pack(side=tk.LEFT)

    self.log_box = tk.Text(root, height=10, width=64, state=tk.DISABLED)
    self.log_box.pack(padx=10, pady=6)

    tk.Button(
        root, text="Clear Log", command=self.clear_log, width=12
    ).pack(pady=2)

  def log(self, msg):
    self.log_box.config(state=tk.NORMAL)
    self.log_box.insert(tk.END, msg + "\n")
    self.log_box.see(tk.END)
    self.log_box.config(state=tk.DISABLED)

  def clear_log(self):
    self.log_box.config(state=tk.NORMAL)
    self.log_box.delete("1.0", tk.END)
    self.log_box.config(state=tk.DISABLED)

  def connect_server(self):
    if self.sock:
      self.log("[INFO] Already connected.")
      return
    ip = self.ip_entry.get().strip()
    port = int(self.port_entry.get().strip())
    code = self.code_entry.get().strip()

    try:
      self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
      self.sock.settimeout(5)
      self.sock.connect((ip, port))
      self.sock.sendall(code.encode("utf-8"))
      reply = self.sock.recv(1024).decode("utf-8")
      self.log(f"[SERVER] {reply}")

      if reply.startswith("AUTH_OK"):
        self.status_lbl.config(text="Status: Connected", fg="#1b5e20")
        self.conn_btn.config(state=tk.DISABLED)
        self.disc_btn.config(state=tk.NORMAL)
      else:
        self.status_lbl.config(text="Status: Auth Failed", fg="#b71c1c")
        self.sock.close()
        self.sock = None
    except Exception as e:
      self.status_lbl.config(text="Status: Error", fg="#b71c1c")
      self.log(f"[ERROR] {e}")
      if self.sock:
        self.sock.close()
        self.sock = None

  def disconnect_server(self):
    if self.sock:
      try:
        self.sock.sendall(b"exit")
        reply = self.sock.recv(1024).decode("utf-8")
        self.log(f"[SERVER] {reply}")
      except Exception:
        pass
      finally:
        self.sock.close()
        self.sock = None
    self.status_lbl.config(text="Status: Disconnected", fg="#b71c1c")
    self.conn_btn.config(state=tk.NORMAL)
    self.disc_btn.config(state=tk.DISABLED)
    self.log("[INFO] Disconnected from server.")

  def send_from_entry(self):
    text = self.cmd_entry.get().strip()
    if text:
      self.send_command(text)

  def send_command(self, cmd):
    if not self.sock:
      self.log("[WARN] Connect first with valid pairing code.")
      return
    try:
      self.sock.sendall(cmd.encode("utf-8"))
      reply = self.sock.recv(1024).decode("utf-8")
      self.log(f"> {cmd}")
      self.log(f"[REPLY] {reply}")
    except Exception as e:
      self.log(f"[ERROR] {e}")
      self.disconnect_server()


if __name__ == "__main__":
  root = tk.Tk()
  app = BridgeClientGUI(root)
  root.mainloop()