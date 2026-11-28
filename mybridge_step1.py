import platform
import random
import socket
import tkinter as tk
from tkinter import messagebox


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


class ServerRoleWindow:

  def __init__(self, master, pc_name, ip_addr):
    self.top = tk.Toplevel(master)
    self.top.title("MyBridge - Server Mode")
    self.top.geometry("460x260")

    self.pair_code = self.gen_code()

    tk.Label(
        self.top,
        text="Use as Server (Desktop Host)",
        font=("Arial", 14, "bold"),
        pady=8,
    ).pack()
    tk.Label(
        self.top, text=f"Host: {pc_name} | IP: {ip_addr}", font=("Arial", 9)
    ).pack()

    self.code_lbl = tk.Label(
        self.top,
        text=f"Pairing Code: {self.pair_code}",
        font=("Consolas", 18, "bold"),
        fg="#0d47a1",
        pady=10,
    )
    self.code_lbl.pack()

    tk.Button(
        self.top,
        text="New Pairing Code",
        command=self.refresh_code,
        bg="#1565c0",
        fg="white",
        width=18,
    ).pack(pady=4)

    self.info_lbl = tk.Label(
        self.top,
        text="Ready for Client pairing code...",
        fg="#2e7d32",
        font=("Arial", 10, "bold"),
    )
    self.info_lbl.pack(pady=8)

  def gen_code(self):
    return f"{random.randint(100000, 999999)}"

  def refresh_code(self):
    self.pair_code = self.gen_code()
    self.code_lbl.config(text=f"Pairing Code: {self.pair_code}")
    self.info_lbl.config(text="New pairing code generated.")


class MyBridgeApp:

  def __init__(self, root):
    self.root = root
    self.root.title("MyPhoneBridge - Step 1")
    self.root.geometry("500x430")
    self.sent_otp = None

    pc_name, ip_addr, os_info = get_desktop_info()

    # 1. Desktop Info Box
    info_frame = tk.LabelFrame(
        root, text="Desktop Info", padx=10, pady=6, font=("Arial", 10, "bold")
    )
    info_frame.pack(fill="x", padx=12, pady=8)
    tk.Label(
        info_frame, text=f"Name: {pc_name}   |   IP: {ip_addr}", anchor="w"
    ).pack(fill="x")
    tk.Label(info_frame, text=f"OS: {os_info}", anchor="w").pack(fill="x")

    # 2. Login with Phone or Email + Code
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

    # 3. Role Selection (Server vs Client)
    role_frame = tk.LabelFrame(
        root, text="Select Role", padx=10, pady=8, font=("Arial", 10, "bold")
    )
    role_frame.pack(fill="x", padx=12, pady=8)

    self.server_btn = tk.Button(
        role_frame,
        text="Use as Server",
        command=lambda: self.select_role("Server", pc_name, ip_addr),
        state=tk.DISABLED,
        width=18,
    )
    self.server_btn.pack(side=tk.LEFT, padx=10)

    self.client_btn = tk.Button(
        role_frame,
        text="Use as Client",
        command=lambda: self.select_role("Client", pc_name, ip_addr),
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

  def select_role(self, role, pc_name, ip_addr):
    if role == "Server":
      ServerRoleWindow(self.root, pc_name, ip_addr)
    else:
      messagebox.showinfo(
          "Client Mode",
          "Client Mode selected. Next step will add Client pairing & Open"
          " Phone flow.",
      )


if __name__ == "__main__":
  root = tk.Tk()
  app = MyBridgeApp(root)
  root.mainloop()