from datetime import datetime
import platform
import random
import shutil
import socket
import subprocess
import threading
import tkinter as tk
from tkinter import messagebox

PORT = 5055


def get_desktop_info():
  pc_name = platform.node()
  os_info = f"{platform.system()} {platform.release()}"
  ip_addr = "127.0.0.1"
  try:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.connect(("8.8.8.8", 80))
    ip_addr = s.getsockname()[0]
    s.close()
  except Exception:
    pass
  return pc_name, ip_addr, os_info


class PhoneWorkspaceWindow:

  def __init__(self, master, pc_name, ip_addr, on_disconnect_cb, on_log_cb=None):
    self.on_disconnect_cb = on_disconnect_cb
    self.on_log_cb = on_log_cb
    self.scrcpy_proc = None

    self.top = tk.Toplevel(master)
    self.top.title("MyBridge - Desktop Phone View")
    self.top.geometry("480x410")

    tk.Label(
        self.top,
        text="Phone Opened on Desktop",
        font=("Arial", 14, "bold"),
        fg="#1b5e20",
        pady=6,
    ).pack()

    tk.Label(
        self.top,
        text=f"Bridge Host: {pc_name} ({ip_addr})",
        font=("Arial", 9),
    ).pack()

    tk.Label(
        self.top,
        text="Using Desktop Network | Low Phone Battery & Data Mode",
        font=("Arial", 9, "bold"),
        fg="#0d47a1",
        pady=4,
    ).pack()

    box = tk.LabelFrame(
        self.top, text="Phone Screen & ADB Bridge", padx=10, pady=8
    )
    box.pack(fill="both", expand=True, padx=14, pady=6)

    tk.Label(
        box,
        text="Optional Phone LAN IP (for wireless adb connect):",
        font=("Arial", 9),
    ).pack()
    self.phone_ip_entry = tk.Entry(box, width=24)
    self.phone_ip_entry.insert(0, "192.168.1.50")
    self.phone_ip_entry.pack(pady=3)

    tk.Button(
        box,
        text="Connect ADB over LAN (TCP/IP)",
        command=self.connect_adb_tcpip,
        bg="#2e7d32",
        fg="white",
        width=30,
    ).pack(pady=3)

    tk.Button(
        box,
        text="Launch scrcpy Screen Control",
        command=self.launch_scrcpy,
        bg="#0d47a1",
        fg="white",
        width=30,
    ).pack(pady=3)

    tk.Button(
        box,
        text="Test Phone Ping",
        command=lambda: messagebox.showinfo(
            "Phone Bridge", "Phone bridge session is active."
        ),
        width=30,
    ).pack(pady=3)

    tk.Button(
        box,
        text="Disconnect from Desktop MyBridge app",
        command=self.on_disconnect_cb,
        bg="#c62828",
        fg="white",
        width=36,
    ).pack(pady=6)

  def connect_adb_tcpip(self):
    adb_path = shutil.which("adb")
    phone_ip = self.phone_ip_entry.get().strip()
    if not adb_path:
      messagebox.showwarning(
          "adb Not Found",
          "adb.exe was not found in PATH. Extract scrcpy zip and add its folder"
          " to PATH.",
      )
      return
    if not phone_ip:
      messagebox.showwarning("Missing IP", "Enter your phone IPv4 address.")
      return
    try:
      res = subprocess.run(
          [adb_path, "connect", f"{phone_ip}:5555"],
          capture_output=True,
          text=True,
          timeout=6,
      )
      out = (res.stdout + res.stderr).strip() or "No output"
      messagebox.showinfo("ADB Connect", out)
      if self.on_log_cb:
        self.on_log_cb(f"adb connect {phone_ip}:5555 -> {out}")
    except Exception as e:
      messagebox.showerror("ADB Error", str(e))

  def launch_scrcpy(self):
    scrcpy_path = shutil.which("scrcpy")
    if not scrcpy_path:
      messagebox.showwarning(
          "scrcpy Not Found",
          "scrcpy is not installed or not in PATH.\n\nDownload scrcpy from"
          " GitHub Genymobile/scrcpy releases, extract it, and add the folder"
          " to PATH.",
      )
      if self.on_log_cb:
        self.on_log_cb("scrcpy launch requested: not found on system")
      return

    try:
      self.scrcpy_proc = subprocess.Popen([scrcpy_path, "--turn-screen-off"])
      if self.on_log_cb:
        self.on_log_cb("scrcpy started with --turn-screen-off")
    except Exception as e:
      messagebox.showerror("scrcpy Error", f"Failed to launch scrcpy: {e}")

  def close_window(self):
    if self.scrcpy_proc and self.scrcpy_proc.poll() is None:
      try:
        self.scrcpy_proc.terminate()
      except Exception:
        pass
      self.scrcpy_proc = None
    if self.top.winfo_exists():
      self.top.destroy()


class ServerRoleWindow:

  def __init__(self, master, pc_name, ip_addr):
    self.top = tk.Toplevel(master)
    self.top.title("MyBridge - Server Mode")
    self.top.geometry("530x410")

    self.pc_name = pc_name
    self.ip_addr = ip_addr
    self.pair_code = self.gen_code()
    self.running = True
    self.server_sock = None
    self.active_conn = None

    tk.Label(
        self.top,
        text="Use as Server (Desktop Host)",
        font=("Arial", 14, "bold"),
        pady=4,
    ).pack()
    tk.Label(
        self.top, text=f"Host: {pc_name} | IP: {ip_addr}", font=("Arial", 9)
    ).pack()

    self.code_lbl = tk.Label(
        self.top,
        text=f"Pairing Code: {self.pair_code}",
        font=("Consolas", 18, "bold"),
        fg="#0d47a1",
        pady=6,
    )
    self.code_lbl.pack()

    btn_row = tk.Frame(self.top)
    btn_row.pack(pady=3)

    tk.Button(
        btn_row,
        text="New Pairing Code",
        command=self.refresh_code,
        bg="#1565c0",
        fg="white",
        width=18,
    ).pack(side=tk.LEFT, padx=6)

    tk.Button(
        btn_row,
        text="Clear Log",
        command=self.clear_log,
        bg="#455a64",
        fg="white",
        width=14,
    ).pack(side=tk.LEFT, padx=6)

    self.conn_lbl = tk.Label(
        self.top,
        text="Status: Waiting for Client...",
        fg="#e65100",
        font=("Arial", 10, "bold"),
    )
    self.conn_lbl.pack(pady=4)

    self.log_box = tk.Text(self.top, height=9, width=62, state=tk.DISABLED)
    self.log_box.pack(padx=10, pady=6)
    self.add_log(f"Server started on {ip_addr}:{PORT}")

    self.top.protocol("WM_DELETE_WINDOW", self.on_close)
    threading.Thread(target=self.listen_client, daemon=True).start()

  def gen_code(self):
    return f"{random.randint(100000, 999999)}"

  def add_log(self, msg):
    stamp = datetime.now().strftime("%H:%M:%S")
    if self.top.winfo_exists():
      self.top.after(0, self._append_log, f"[{stamp}] {msg}")

  def _append_log(self, line):
    if not self.top.winfo_exists():
      return
    self.log_box.config(state=tk.NORMAL)
    self.log_box.insert(tk.END, line + "\n")
    self.log_box.see(tk.END)
    self.log_box.config(state=tk.DISABLED)

  def clear_log(self):
    self.log_box.config(state=tk.NORMAL)
    self.log_box.delete("1.0", tk.END)
    self.log_box.config(state=tk.DISABLED)
    self.add_log("Log cleared.")

  def refresh_code(self):
    self.pair_code = self.gen_code()
    self.code_lbl.config(text=f"Pairing Code: {self.pair_code}")
    self.conn_lbl.config(
        text="Status: New code ready. Waiting for Client...", fg="#e65100"
    )
    self.add_log(f"New pairing code generated: {self.pair_code}")

  def set_status(self, text, color):
    if self.top.winfo_exists():
      self.top.after(0, lambda: self.conn_lbl.config(text=text, fg=color))

  def listen_client(self):
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    self.server_sock = sock
    try:
      sock.bind(("0.0.0.0", PORT))
      sock.listen(5)
      while self.running:
        try:
          conn, addr = sock.accept()
        except OSError:
          break
        code = conn.recv(1024).decode("utf-8").strip()
        if code == self.pair_code:
          self.active_conn = conn
          conn.sendall(b"CONNECTED")
          self.set_status(f"Status: Connected ({addr[0]})", "#1b5e20")
          self.add_log(f"Client connected from {addr[0]}")
          while self.running:
            try:
              data = conn.recv(1024)
            except OSError:
              break
            if not data:
              break
            msg = data.decode("utf-8").strip()
            if msg == "OPEN_PHONE_ALLOWED":
              self.set_status(
                  f"Status: Connected & Phone Opened ({addr[0]})", "#1b5e20"
              )
              self.add_log("Permission allowed -> Phone opened on Desktop")
              conn.sendall(b"PHONE_OPEN_OK")
            elif msg == "DISCONNECT_SESSION":
              self.add_log("Client requested disconnect")
              conn.sendall(b"DISCONNECTED_OK")
              break
          try:
            conn.close()
          except Exception:
            pass
          self.active_conn = None
          if self.running:
            self.set_status(
                "Status: Disconnected. Waiting for Client...", "#e65100"
            )
            self.add_log("Session ended. Connect again to use.")
        else:
          conn.sendall(b"WRONG_CODE")
          self.add_log(f"Wrong pairing code attempt from {addr[0]}")
          conn.close()
    finally:
      sock.close()

  def on_close(self):
    self.running = False
    if self.active_conn:
      try:
        self.active_conn.close()
      except Exception:
        pass
    if self.server_sock:
      try:
        self.server_sock.close()
      except Exception:
        pass
    self.top.destroy()


class ClientRoleWindow:

  def __init__(self, master, pc_name, ip_addr, os_info, server_log_cb=None):
    self.master = master
    self.pc_name = pc_name
    self.default_ip = ip_addr
    self.os_info = os_info
    self.server_log_cb = server_log_cb
    self.sock = None
    self.phone_win = None

    self.top = tk.Toplevel(master)
    self.top.title("MyBridge - Client Mode")
    self.top.geometry("480x340")

    tk.Label(
        self.top,
        text="Use as Client",
        font=("Arial", 14, "bold"),
        pady=8,
    ).pack()

    grid = tk.Frame(self.top)
    grid.pack(pady=6)

    tk.Label(grid, text="Server IP:").grid(row=0, column=0, padx=6, pady=4)
    self.ip_entry = tk.Entry(grid, width=20)
    self.ip_entry.insert(0, ip_addr)
    self.ip_entry.grid(row=0, column=1, padx=6, pady=4)

    tk.Label(grid, text="Pairing Code:").grid(row=1, column=0, padx=6, pady=4)
    self.code_entry = tk.Entry(grid, width=20)
    self.code_entry.grid(row=1, column=1, padx=6, pady=4)

    tk.Button(
        self.top,
        text="Connect",
        command=self.connect_to_server,
        bg="#2e7d32",
        fg="white",
        width=18,
    ).pack(pady=6)

    self.status_lbl = tk.Label(
        self.top,
        text="Status: Not Connected",
        fg="#b71c1c",
        font=("Arial", 11, "bold"),
    )
    self.status_lbl.pack(pady=4)

    self.open_phone_btn = tk.Button(
        self.top,
        text="Open Phone",
        command=self.request_open_phone,
        bg="#0d47a1",
        fg="white",
        width=18,
        state=tk.DISABLED,
    )
    self.open_phone_btn.pack(pady=4)

    self.disc_btn = tk.Button(
        self.top,
        text=f"Disconnect from Desktop MyBridge app from {self.os_info} etc",
        command=self.disconnect_from_desktop,
        bg="#c62828",
        fg="white",
        width=48,
        state=tk.DISABLED,
    )
    self.disc_btn.pack(pady=6)

  def connect_to_server(self):
    ip = self.ip_entry.get().strip()
    code = self.code_entry.get().strip()
    if not ip or not code:
      messagebox.showwarning(
          "Missing Info", "Enter both Server IP and Pairing Code."
      )
      return

    if self.sock:
      try:
        self.sock.close()
      except Exception:
        pass
      self.sock = None

    try:
      s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
      s.settimeout(4)
      s.connect((ip, PORT))
      s.sendall(code.encode("utf-8"))
      reply = s.recv(1024).decode("utf-8").strip()

      if reply == "CONNECTED":
        self.sock = s
        self.status_lbl.config(text="Status: Connected", fg="#1b5e20")
        self.open_phone_btn.config(state=tk.NORMAL)
        self.disc_btn.config(state=tk.NORMAL)
        messagebox.showinfo(
            "Connected", "Connected! Now you can click 'Open Phone'."
        )
      else:
        s.close()
        self.open_phone_btn.config(state=tk.DISABLED)
        self.disc_btn.config(state=tk.DISABLED)
        self.status_lbl.config(
            text="Status: Wrong Pairing Code", fg="#b71c1c"
        )
        messagebox.showerror("Failed", "Pairing code does not match.")
    except Exception as e:
      self.open_phone_btn.config(state=tk.DISABLED)
      self.disc_btn.config(state=tk.DISABLED)
      self.status_lbl.config(text="Status: Connection Failed", fg="#b71c1c")
      messagebox.showerror("Error", str(e))

  def request_open_phone(self):
    if not self.sock:
      messagebox.showwarning("Not Connected", "Connect to Server first.")
      return

    allowed = messagebox.askyesno(
        "MyBridge Permission Request",
        "Give all permission for MyBridge app?\n\nClick Yes to Allow.",
    )
    if not allowed:
      messagebox.showinfo(
          "Permission Denied", "Permission was not allowed (Allow required)."
      )
      return

    try:
      self.sock.sendall(b"OPEN_PHONE_ALLOWED")
      ack = self.sock.recv(1024).decode("utf-8").strip()
      if ack == "PHONE_OPEN_OK":
        self.status_lbl.config(
            text="Status: Connected (Phone View Active)", fg="#0d47a1"
        )
        if not self.phone_win or not self.phone_win.top.winfo_exists():
          self.phone_win = PhoneWorkspaceWindow(
              self.master,
              self.pc_name,
              self.ip_entry.get().strip(),
              self.disconnect_from_desktop,
              self.server_log_cb,
          )
    except Exception as e:
      messagebox.showerror("Error", f"Could not open phone session: {e}")

  def disconnect_from_desktop(self):
    if self.sock:
      try:
        self.sock.sendall(b"DISCONNECT_SESSION")
        self.sock.recv(1024)
      except Exception:
        pass
      try:
        self.sock.close()
      except Exception:
        pass
      self.sock = None

    if self.phone_win:
      self.phone_win.close_window()
      self.phone_win = None

    self.open_phone_btn.config(state=tk.DISABLED)
    self.disc_btn.config(state=tk.DISABLED)
    self.status_lbl.config(
        text="Status: Disconnected. Connect again to use.", fg="#b71c1c"
    )
    messagebox.showinfo(
        "Disconnected",
        "Disconnected from Desktop MyBridge app. Connect again to continue.",
    )


class MyBridgeApp:

  def __init__(self, root):
    self.root = root
    self.root.title("MyPhoneBridge - Step 8")
    self.root.geometry("500x430")
    self.sent_otp = None
    self.server_win = None

    pc_name, ip_addr, os_info = get_desktop_info()

    info_frame = tk.LabelFrame(
        root, text="Desktop Info", padx=10, pady=6, font=("Arial", 10, "bold")
    )
    info_frame.pack(fill="x", padx=12, pady=8)
    tk.Label(
        info_frame, text=f"Name: {pc_name}   |   IP: {ip_addr}", anchor="w"
    ).pack(fill="x")
    tk.Label(info_frame, text=f"OS: {os_info}", anchor="w").pack(fill="x")

    login_frame = tk.LabelFrame(
        root,
        text="Login (Phone Number or Email)",
        padx=10,
        pady=8,
        font=("Arial", 10, "bold"),
    )
    login_frame.pack(fill="x", padx=12, pady=6)

    tk.Label(login_frame, text="Phone or Email:").grid(
        row=0, column=0, sticky="w", pady=3
    )
    self.contact_entry = tk.Entry(login_frame, width=26)
    self.contact_entry.grid(row=0, column=1, padx=6, pady=3)

    tk.Button(
        login_frame, text="Send Code", command=self.send_code, width=12
    ).grid(row=0, column=2, padx=4)

    tk.Label(login_frame, text="Enter Code:").grid(
        row=1, column=0, sticky="w", pady=3
    )
    self.code_entry = tk.Entry(login_frame, width=16)
    self.code_entry.grid(row=1, column=1, sticky="w", padx=6, pady=3)

    tk.Button(
        login_frame,
        text="Verify Login",
        command=self.verify_code,
        bg="#2e7d32",
        fg="white",
        width=12,
    ).grid(row=1, column=2, padx=4)

    self.auth_status = tk.Label(
        login_frame,
        text="Status: Not Logged In",
        fg="#b71c1c",
        font=("Arial", 9, "bold"),
    )
    self.auth_status.grid(row=2, column=0, columnspan=3, sticky="w", pady=4)

    role_frame = tk.LabelFrame(
        root, text="Select Role", padx=10, pady=8, font=("Arial", 10, "bold")
    )
    role_frame.pack(fill="x", padx=12, pady=8)

    self.server_btn = tk.Button(
        role_frame,
        text="Use as Server",
        command=lambda: self.select_role("Server", pc_name, ip_addr, os_info),
        state=tk.DISABLED,
        width=18,
    )
    self.server_btn.pack(side=tk.LEFT, padx=10)

    self.client_btn = tk.Button(
        role_frame,
        text="Use as Client",
        command=lambda: self.select_role("Client", pc_name, ip_addr, os_info),
        state=tk.DISABLED,
        width=18,
    )
    self.client_btn.pack(side=tk.LEFT, padx=10)

  def send_code(self):
    contact = self.contact_entry.get().strip()
    if not contact:
      messagebox.showwarning(
          "Missing Input", "Please enter a phone number or email."
      )
      return
    self.sent_otp = f"{random.randint(100000, 999999)}"
    self.auth_status.config(
        text=f"Code sent to {contact}: {self.sent_otp} (Demo code)", fg="#0d47a1"
    )

  def verify_code(self):
    entered = self.code_entry.get().strip()
    if not self.sent_otp:
      messagebox.showwarning("No Code", "Click 'Send Code' first.")
      return
    if entered == self.sent_otp:
      self.auth_status.config(
          text="Status: Logged In! Choose Server or Client.", fg="#1b5e20"
      )
      self.server_btn.config(state=tk.NORMAL)
      self.client_btn.config(state=tk.NORMAL)
    else:
      messagebox.showerror(
          "Wrong Code", "The verification code does not match."
      )

  def _forward_log(self, text):
    if self.server_win and self.server_win.top.winfo_exists():
      self.server_win.add_log(text)

  def select_role(self, role, pc_name, ip_addr, os_info):
    if role == "Server":
      self.server_win = ServerRoleWindow(self.root, pc_name, ip_addr)
    else:
      ClientRoleWindow(
          self.root, pc_name, ip_addr, os_info, server_log_cb=self._forward_log
      )


if __name__ == "__main__":
  root = tk.Tk()
  app = MyBridgeApp(root)
  root.mainloop()