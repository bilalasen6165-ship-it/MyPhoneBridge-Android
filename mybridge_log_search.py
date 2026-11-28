from datetime import datetime
import os
import platform
import random
import re
import shutil
import socket
import subprocess
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext

HOST_DEFAULT = "127.0.0.1"
PORT_DEFAULT = 5050
DEFAULT_TTL_SECONDS = 60
MAX_MSG_LEN = 500

THEMES = {
    "blue_green": {
        "bg": "#0b2545",
        "panel_bg": "#06182e",
        "fg": "#39ff14",
        "muted_fg": "#7dff6b",
        "input_bg": "#13315c",
        "input_fg": "#39ff14",
        "btn_bg": "#1d4ed8",
        "btn_fg": "#39ff14",
        "code_bg": "#041122",
        "code_fg": "#39ff14",
        "session_fg": "#39ff14",
        "search_hit_bg": "#1e40af",
        "search_hit_fg": "#ffffff",
    },
    "dark": {
        "bg": "#1e1e2e",
        "panel_bg": "#181825",
        "fg": "#cdd6f4",
        "muted_fg": "#a6adc8",
        "input_bg": "#313244",
        "input_fg": "#f5e0dc",
        "btn_bg": "#89b4fa",
        "btn_fg": "#11111b",
        "code_bg": "#11111b",
        "code_fg": "#a6e3a1",
        "session_fg": "#a6e3a1",
        "search_hit_bg": "#f9e2af",
        "search_hit_fg": "#11111b",
    },
    "light": {
        "bg": "#f0f4f8",
        "panel_bg": "#ffffff",
        "fg": "#102a43",
        "muted_fg": "#486581",
        "input_bg": "#ffffff",
        "input_fg": "#102a43",
        "btn_bg": "#2563eb",
        "btn_fg": "#ffffff",
        "code_bg": "#ffffff",
        "code_fg": "#000000",
        "session_fg": "#1b5e20",
        "search_hit_bg": "#fff59d",
        "search_hit_fg": "#000000",
    },
}


class MyPhoneBridgeApp:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.root.title("MyPhoneBridge - Log Search")
        self.root.geometry("1020x740")
        self.current_theme = "blue_green"

        self.role = None
        self.state = "Disconnected"
        self.pairing_code = None
        self.code_expires_at = None
        self.active_ttl = DEFAULT_TTL_SECONDS
        self.connected_since = None
        self.last_ping_sent_at = None
        self.connected_devices = []

        self.server_socket = None
        self.client_socket = None
        self.conn_socket = None
        self.running = False
        self._recv_buffer = ""

        self._build_ui()
        self.apply_theme(self.current_theme)
        self._bind_shortcuts()
        self._load_device_info()
        self.refresh_adb_devices()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(1000, self._tick_timers)

    def _build_ui(self):
        top_bar = tk.Frame(self.root)
        top_bar.pack(fill="x", padx=12, pady=(8, 2))
        self.theme_btn = tk.Button(
            top_bar,
            text="Theme: Blue/Green (Next: Dark)",
            command=self.toggle_theme,
        )
        self.theme_btn.pack(side="right")

        info_frame = tk.LabelFrame(self.root, text="1. Desktop Device Info", padx=10, pady=8)
        info_frame.pack(fill="x", padx=12, pady=6)
        self.info_label = tk.Label(info_frame, text="Loading...", justify="left", anchor="w")
        self.info_label.pack(fill="x")

        pair_frame = tk.LabelFrame(self.root, text="2. Server / Client & Pairing", padx=10, pady=8)
        pair_frame.pack(fill="x", padx=12, pady=6)

        row1 = tk.Frame(pair_frame)
        row1.pack(fill="x", pady=4)
        tk.Button(row1, text="Start Server + New Code", command=self.start_server).pack(side="left", padx=4)

        tk.Label(row1, text="TTL:").pack(side="left", padx=(10, 2))
        self.ttl_choice_var = tk.StringVar(value="60s")
        self.ttl_menu = tk.OptionMenu(row1, self.ttl_choice_var, "30s", "60s", "120s")
        self.ttl_menu.pack(side="left", padx=2)

        tk.Label(row1, text="Pairing Code:").pack(side="left", padx=(10, 6))
        self.code_box = tk.Label(
            row1,
            text="------",
            font=("Consolas", 14, "bold"),
            relief="solid",
            bd=2,
            width=10,
            padx=6,
            pady=2,
        )
        self.code_box.pack(side="left")

        self.ttl_label = tk.Label(row1, text="Left: --", font=("Segoe UI", 9, "bold"))
        self.ttl_label.pack(side="left", padx=(10, 0))

        row2 = tk.Frame(pair_frame)
        row2.pack(fill="x", pady=6)
        tk.Label(row2, text="Server IP:").pack(side="left")
        self.ip_entry = tk.Entry(row2, width=15)
        self.ip_entry.insert(0, HOST_DEFAULT)
        self.ip_entry.pack(side="left", padx=4)

        tk.Label(row2, text="Port:").pack(side="left", padx=(8, 2))
        self.port_entry = tk.Entry(row2, width=7)
        self.port_entry.insert(0, str(PORT_DEFAULT))
        self.port_entry.pack(side="left", padx=4)

        tk.Label(row2, text="Enter Code:").pack(side="left", padx=(8, 2))
        self.client_code_entry = tk.Entry(row2, width=10)
        self.client_code_entry.pack(side="left", padx=4)

        tk.Button(row2, text="Connect as Client", command=self.connect_client).pack(side="left", padx=6)
        tk.Button(row2, text="Disconnect", command=self.disconnect).pack(side="left", padx=6)

        ctrl_frame = tk.LabelFrame(self.root, text="3. Status, ADB Devices, scrcpy & Messages", padx=10, pady=8)
        ctrl_frame.pack(fill="x", padx=12, pady=6)

        status_row = tk.Frame(ctrl_frame)
        status_row.pack(fill="x")
        self.status_label = tk.Label(
            status_row,
            text="State: Disconnected | Role: None",
            font=("Segoe UI", 10, "bold"),
        )
        self.status_label.pack(side="left")

        self.session_label = tk.Label(
            status_row,
            text="Session: --",
            font=("Segoe UI", 9, "bold"),
        )
        self.session_label.pack(side="left", padx=(16, 0))

        adb_row = tk.Frame(ctrl_frame)
        adb_row.pack(fill="x", pady=6)
        tk.Button(adb_row, text="Refresh ADB Devices (F5)", command=self.refresh_adb_devices).pack(side="left", padx=4)

        tk.Label(adb_row, text="Target Device:").pack(side="left", padx=(10, 4))
        self.selected_device_var = tk.StringVar(value="No Device")
        self.device_menu = tk.OptionMenu(adb_row, self.selected_device_var, "No Device")
        self.device_menu.config(width=22)
        self.device_menu.pack(side="left", padx=4)

        self.adb_summary_label = tk.Label(adb_row, text="ADB Devices: Checking...", anchor="w")
        self.adb_summary_label.pack(side="left", padx=8, fill="x", expand=True)

        opts_row = tk.Frame(ctrl_frame)
        opts_row.pack(fill="x", pady=4)

        self.turn_screen_off_var = tk.BooleanVar(value=True)
        self.turn_screen_off_chk = tk.Checkbutton(
            opts_row,
            text="Turn screen off (--turn-screen-off)",
            variable=self.turn_screen_off_var,
        )
        self.turn_screen_off_chk.pack(side="left", padx=4)

        tk.Label(opts_row, text="Max Size:").pack(side="left", padx=(14, 4))
        self.max_size_var = tk.StringVar(value="Full")
        self.max_size_menu = tk.OptionMenu(opts_row, self.max_size_var, "Full", "1280", "1024", "800")
        self.max_size_menu.pack(side="left")

        btn_row = tk.Frame(ctrl_frame)
        btn_row.pack(fill="x", pady=6)
        tk.Button(btn_row, text="Open Selected Phone (scrcpy)", command=self.open_phone).pack(side="left", padx=4)
        tk.Button(btn_row, text="Check Battery", command=self.check_battery).pack(side="left", padx=4)
        tk.Button(btn_row, text="Request Peer Battery", command=self.request_peer_battery).pack(side="left", padx=4)
        tk.Button(btn_row, text="Take Screenshot (Ctrl+Shift+S)", command=self.take_screenshot).pack(side="left", padx=4)
        tk.Button(btn_row, text="Open Screenshots Folder", command=self.open_screenshots_folder).pack(side="left", padx=4)
        tk.Button(btn_row, text="Ping Peer", command=self.send_ping).pack(side="left", padx=4)
        tk.Button(btn_row, text="Save Activity Log", command=self.save_log).pack(side="left", padx=6)
        tk.Button(btn_row, text="Clear Log", command=self.clear_log).pack(side="left", padx=4)

        msg_row = tk.Frame(ctrl_frame)
        msg_row.pack(fill="x", pady=4)
        tk.Label(msg_row, text="Message:").pack(side="left", padx=(4, 4))
        self.msg_entry = tk.Entry(msg_row)
        self.msg_entry.pack(side="left", padx=4, fill="x", expand=True)
        self.msg_entry.bind("<Return>", lambda _event: self.send_message())
        tk.Button(msg_row, text="Send", command=self.send_message).pack(side="left", padx=4)

        log_frame = tk.LabelFrame(self.root, text="Activity Log", padx=10, pady=6)
        log_frame.pack(fill="both", expand=True, padx=12, pady=6)

        search_row = tk.Frame(log_frame)
        search_row.pack(fill="x", pady=(0, 6))
        tk.Label(search_row, text="Find in Log:").pack(side="left", padx=(0, 4))
        self.log_search_entry = tk.Entry(search_row, width=24)
        self.log_search_entry.pack(side="left", padx=4)
        self.log_search_entry.bind("<Return>", lambda _e: self.find_in_log())
        tk.Button(search_row, text="Find Next", command=self.find_in_log).pack(side="left", padx=4)
        self.log_search_status = tk.Label(search_row, text="")
        self.log_search_status.pack(side="left", padx=8)

        self.log_box = scrolledtext.ScrolledText(log_frame, height=11, state="disabled")
        self.log_box.pack(fill="both", expand=True)
        self._setup_log_tags()

    def _style_tree(self, widget, palette):
        wclass = widget.winfo_class()
        try:
            if wclass in ("Frame", "Labelframe", "Toplevel"):
                widget.configure(bg=palette["bg"])
                if wclass == "Labelframe":
                    widget.configure(fg=palette["fg"])
            elif wclass == "Label":
                widget.configure(bg=palette["bg"], fg=palette["fg"])
            elif wclass == "Button":
                widget.configure(
                    bg=palette["btn_bg"],
                    fg=palette["btn_fg"],
                    activebackground=palette["btn_bg"],
                    activeforeground=palette["btn_fg"],
                )
            elif wclass == "Checkbutton":
                widget.configure(
                    bg=palette["bg"],
                    fg=palette["fg"],
                    selectcolor=palette["input_bg"],
                    activebackground=palette["bg"],
                    activeforeground=palette["fg"],
                )
            elif wclass == "Menubutton":
                widget.configure(
                    bg=palette["input_bg"],
                    fg=palette["input_fg"],
                    activebackground=palette["btn_bg"],
                    activeforeground=palette["btn_fg"],
                )
            elif wclass == "Entry":
                widget.configure(
                    bg=palette["input_bg"],
                    fg=palette["input_fg"],
                    insertbackground=palette["input_fg"],
                )
            elif wclass == "Text":
                widget.configure(
                    bg=palette["panel_bg"],
                    fg=palette["input_fg"],
                    insertbackground=palette["input_fg"],
                )
        except tk.TclError:
            pass

        for child in widget.winfo_children():
            self._style_tree(child, palette)

    def apply_theme(self, theme_name: str):
        if theme_name not in THEMES:
            return
        self.current_theme = theme_name
        palette = THEMES[theme_name]
        self.root.configure(bg=palette["bg"])
        self._style_tree(self.root, palette)

        self.code_box.configure(bg=palette["code_bg"], fg=palette["code_fg"])
        self.ttl_label.configure(fg=palette["muted_fg"])
        self.session_label.configure(fg=palette["session_fg"])
        self.log_search_status.configure(fg=palette["muted_fg"])
        self.log_box.tag_configure(
            "search_hit",
            background=palette["search_hit_bg"],
            foreground=palette["search_hit_fg"],
        )

        labels = {
            "blue_green": "Theme: Blue/Green (Next: Dark)",
            "dark": "Theme: Dark (Next: Light)",
            "light": "Theme: Light (Next: Blue/Green)",
        }
        self.theme_btn.configure(text=labels[theme_name])

    def toggle_theme(self):
        order = ["blue_green", "dark", "light"]
        next_idx = (order.index(self.current_theme) + 1) % len(order)
        next_theme = order[next_idx]
        self.apply_theme(next_theme)
        self._log(f"[UI] Switched theme to {next_theme.upper()} mode.")

    def _setup_log_tags(self):
        self.log_box.tag_configure("error", foreground="#ef5350", font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("battery", foreground="#42a5f5", font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("ping", foreground="#ffa726", font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("adb", foreground="#26a69a", font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("server", foreground="#64b5f6", font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("success", foreground="#66bb6a", font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("peer", foreground="#ba68c8", font=("Consolas", 9, "bold"))
        self.log_box.tag_configure("info", font=("Consolas", 9))

    def _detect_log_tag(self, msg: str) -> str:
        upper = msg.upper()
        if "ERROR" in upper or "REJECTED" in upper or "EXPIRED" in upper:
            return "error"
        if "[BATTERY" in upper:
            return "battery"
        if "[PING" in upper or "[PONG" in upper:
            return "ping"
        if "[PEER MSG" in upper:
            return "peer"
        if "[ADB" in upper:
            return "adb"
        if "[SERVER" in upper or "[CLIENT" in upper:
            return "server"
        if "[SCREENSHOT] SAVED" in upper or "CONNECTED" in upper or "[FOLDER] OPENED" in upper:
            return "success"
        return "info"

    def find_in_log(self):
        query = self.log_search_entry.get().strip()
        self.log_box.tag_remove("search_hit", "1.0", "end")
        if not query:
            self.log_search_status.configure(text="")
            return

        last_hits = self.log_box.tag_ranges("search_hit")
        start_pos = last_hits[-1] if last_hits else "1.0"

        idx = self.log_box.search(query, start_pos, stopindex="end", nocase=True)
        if not idx and start_pos != "1.0":
            idx = self.log_box.search(query, "1.0", stopindex="end", nocase=True)

        if not idx:
            self.log_search_status.configure(text=f"Not found: '{query}'")
            return

        end_pos = f"{idx}+{len(query)}c"
        self.log_box.tag_add("search_hit", idx, end_pos)
        self.log_box.see(idx)
        self.log_search_status.configure(text=f"Found at {idx}")

    def _bind_shortcuts(self):
        self.root.bind("<Control-Shift-S>", lambda _e: self.take_screenshot())
        self.root.bind("<Control-Shift-s>", lambda _e: self.take_screenshot())
        self.root.bind("<F5>", lambda _e: self.refresh_adb_devices())
        self.root.bind(
            "<Control-f>",
            lambda _e: (self.log_search_entry.focus_set(), self.log_search_entry.select_range(0, "end")),
        )
        self.root.bind(
            "<Control-F>",
            lambda _e: (self.log_search_entry.focus_set(), self.log_search_entry.select_range(0, "end")),
        )

    def _get_screenshot_dir(self) -> str:
        desktop_dir = os.path.join(os.path.expanduser("~"), "Desktop")
        return desktop_dir if os.path.isdir(desktop_dir) else os.getcwd()

    def open_screenshots_folder(self):
        self._log("[UI] Open Screenshots Folder button clicked.")
        folder_path = self._get_screenshot_dir()
        if not os.path.isdir(folder_path):
            self._log(f"[FOLDER ERROR] Folder does not exist: {folder_path}")
            messagebox.showwarning("Folder Not Found", f"Directory not found:\n{folder_path}")
            return

        try:
            os.startfile(folder_path)
            self._log(f"[FOLDER] Opened screenshot directory: {folder_path}")
        except Exception as exc:
            self._log(f"[FOLDER ERROR] {exc}")

    def _get_port(self):
        raw = self.port_entry.get().strip()
        try:
            port = int(raw)
            if 1 <= port <= 65535:
                return port
        except ValueError:
            pass
        messagebox.showwarning("Invalid Port", "Enter a valid TCP port number between 1 and 65535.")
        return None

    def _load_device_info(self):
        hostname = socket.gethostname()
        try:
            local_ip = socket.gethostbyname(hostname)
        except socket.gaierror:
            local_ip = "127.0.0.1"
        os_info = f"{platform.system()} {platform.release()}"
        self.info_label.configure(text=f"Name: {hostname} | Local IP: {local_ip} | OS: {os_info}")

    def _get_selected_ttl(self) -> int:
        raw = self.ttl_choice_var.get().strip().rstrip("s")
        try:
            val = int(raw)
            return val if val > 0 else DEFAULT_TTL_SECONDS
        except ValueError:
            return DEFAULT_TTL_SECONDS

    def _set_code_display(self, text: str, ttl_text: str = "Left: --"):
        def _apply():
            self.code_box.configure(text=text)
            self.ttl_label.configure(text=ttl_text)
        self.root.after(0, _apply)

    def _tick_timers(self):
        if self.pairing_code and self.code_expires_at is not None and self.state == "Waiting for Pair":
            remaining = int(self.code_expires_at - time.monotonic())
            if remaining > 0:
                self.ttl_label.configure(text=f"Left: {remaining}s")
            else:
                expired_ttl = self.active_ttl
                self.pairing_code = None
                self.code_expires_at = None
                self.code_box.configure(text="EXPIRED")
                self.ttl_label.configure(text="Left: 0s")
                self._log(f"[AUTH] Pairing code expired after {expired_ttl}s. Click Start Server + New Code for a new code.")

        if self.state == "Connected" and self.connected_since is not None:
            elapsed = max(0, int(time.monotonic() - self.connected_since))
            self.session_label.configure(text=f"Session: {elapsed}s")

        self.root.after(1000, self._tick_timers)

    def _set_state(self, new_state: str, role: str = None):
        self.state = new_state
        if role is not None:
            self.role = role
        if new_state == "Connected":
            if self.connected_since is None:
                self.connected_since = time.monotonic()
        else:
            self.connected_since = None
            self.last_ping_sent_at = None

        def _update():
            self.status_label.configure(text=f"State: {self.state} | Role: {self.role or 'None'}")
            if new_state == "Connected":
                self.session_label.configure(text="Session: 0s")
            else:
                self.session_label.configure(text="Session: --")

        self.root.after(0, _update)

    def _log(self, msg: str):
        stamp = datetime.now().strftime("%H:%M:%S")
        line = f"[{stamp}] {msg}"
        tag = self._detect_log_tag(msg)

        def _append():
            self.log_box.configure(state="normal")
            self.log_box.insert("end", line + "\n", tag)
            self.log_box.see("end")
            self.log_box.configure(state="disabled")

        self.root.after(0, _append)

    def clear_log(self):
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")
        self.log_search_status.configure(text="")

    def save_log(self):
        content = self.log_box.get("1.0", "end").strip()
        if not content:
            messagebox.showinfo("Empty Log", "There is no log content to save.")
            return

        file_path = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text Files", "*.txt"), ("All Files", "*.*")],
            initialfile="myphonebridge_log.txt",
        )
        if not file_path:
            return

        try:
            with open(file_path, "w", encoding="utf-8") as f:
                f.write(content + "\n")
            self._log(f"[LOG] Saved activity log to {file_path}")
        except Exception as exc:
            self._log(f"[LOG ERROR] {exc}")

    def start_server(self):
        self._log("[UI] Start Server + New Code button clicked.")
        port = self._get_port()
        if port is None:
            return

        self.disconnect(silent=True)
        self.role = "SERVER"
        self.running = True
        self._recv_buffer = ""
        ttl = self._get_selected_ttl()
        self.active_ttl = ttl
        new_code = f"{random.randint(100000, 999999)}"
        self.pairing_code = new_code
        self.code_expires_at = time.monotonic() + ttl
        self._set_code_display(new_code, f"Left: {ttl}s")
        self._set_state("Waiting for Pair", "SERVER")
        self._log(f"[SERVER] Listening on 0.0.0.0:{port} | Code: {new_code} (TTL: {ttl}s, single-use)")
        threading.Thread(target=self._server_loop, args=(port,), daemon=True).start()

    def _server_loop(self, port: int):
        try:
            srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            srv.bind(("0.0.0.0", port))
            srv.listen(1)
            srv.settimeout(1.0)
            self.server_socket = srv

            while self.running and self.state != "Connected":
                try:
                    conn, addr = srv.accept()
                except socket.timeout:
                    continue

                data = conn.recv(1024).decode("utf-8", errors="ignore").strip()
                if data.startswith("PAIR:"):
                    given_code = data.split(":", 1)[1].strip()
                    is_expired = (
                        self.pairing_code is None
                        or self.code_expires_at is None
                        or time.monotonic() > self.code_expires_at
                    )
                    if is_expired:
                        self.pairing_code = None
                        self.code_expires_at = None
                        self._set_code_display("EXPIRED", "Left: 0s")
                        conn.sendall(b"PAIR_EXPIRED\n")
                        conn.close()
                        self._log(f"[SERVER] Rejected {addr}: pairing code expired or already used.")
                    elif given_code == self.pairing_code:
                        self.pairing_code = None
                        self.code_expires_at = None
                        self._set_code_display("USED", "Left: --")
                        conn.sendall(b"PAIRED_OK\n")
                        self.conn_socket = conn
                        self._set_state("Connected", "SERVER")
                        self._log(f"[SERVER] Connected to client {addr} (code consumed; single-use).")
                        self._listen_peer(conn)
                        break
                    else:
                        conn.sendall(b"PAIR_REJECTED\n")
                        conn.close()
                        self._log(f"[SERVER] Invalid pairing code from {addr}")
                else:
                    conn.close()
        except OSError as exc:
            if self.running:
                self._log(f"[SERVER ERROR] {exc}")

    def connect_client(self):
        self._log("[UI] Connect as Client button clicked.")
        port = self._get_port()
        if port is None:
            return

        code = self.client_code_entry.get().strip()
        ip = self.ip_entry.get().strip() or HOST_DEFAULT
        if not code:
            messagebox.showwarning("Missing Code", "Enter the 6-digit pairing code first.")
            return

        self.disconnect(silent=True)
        self.role = "CLIENT"
        self.running = True
        self._recv_buffer = ""
        self._set_state("Waiting for Pair", "CLIENT")
        self._log(f"[CLIENT] Connecting to {ip}:{port} with code {code}...")
        threading.Thread(target=self._client_worker, args=(ip, port, code), daemon=True).start()

    def _client_worker(self, ip: str, port: int, code: str):
        try:
            cli = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            cli.settimeout(5.0)
            cli.connect((ip, port))
            cli.sendall(f"PAIR:{code}\n".encode("utf-8"))
            resp = cli.recv(1024).decode("utf-8", errors="ignore").strip()

            if resp == "PAIRED_OK":
                cli.settimeout(1.0)
                self.client_socket = cli
                self.conn_socket = cli
                self._set_state("Connected", "CLIENT")
                self._log("[CLIENT] Connected to server.")
                self._listen_peer(cli)
            elif resp == "PAIR_EXPIRED":
                self._log("[CLIENT] Pairing rejected: code expired or already used.")
                self._set_state("Disconnected", "CLIENT")
                cli.close()
            else:
                self._log("[CLIENT] Pairing rejected: invalid code.")
                self._set_state("Disconnected", "CLIENT")
                cli.close()
        except Exception as exc:
            self._log(f"[CLIENT ERROR] {exc}")
            self._set_state("Disconnected", "CLIENT")

    def _send_raw_message(self, text: str) -> bool:
        clean = text.strip()
        if not clean:
            return False
        if len(clean) > MAX_MSG_LEN:
            clean = clean[:MAX_MSG_LEN]

        if self.state != "Connected" or self.conn_socket is None:
            return False

        try:
            payload = f"MSG:{clean}\n".encode("utf-8")
            self.conn_socket.sendall(payload)
            return True
        except Exception as exc:
            self._log(f"[SEND ERROR] {exc}")
            return False

    def send_message(self):
        text = self.msg_entry.get().strip()
        if not text:
            return
        if len(text) > MAX_MSG_LEN:
            text = text[:MAX_MSG_LEN]

        if self.state != "Connected" or self.conn_socket is None:
            messagebox.showinfo("Not Connected", "Connect first before sending a message.")
            return

        if self._send_raw_message(text):
            self.msg_entry.delete(0, "end")
            self._log(f"[YOU] {text}")

    def send_ping(self):
        self._log("[UI] Ping Peer button clicked.")
        if self.state != "Connected" or self.conn_socket is None:
            messagebox.showinfo("Not Connected", "Connect first before pinging peer.")
            return

        try:
            self.last_ping_sent_at = time.monotonic()
            self.conn_socket.sendall(b"CMD:PING\n")
            self._log("[PING] Sent PING to connected peer...")
        except Exception as exc:
            self._log(f"[PING ERROR] {exc}")

    def _handle_incoming_line(self, line: str):
        clean = line.strip()
        if not clean:
            return
        if clean == "DISCONNECT":
            self._log("[LINK] Peer requested disconnect.")
            self.disconnect(silent=True)
        elif clean == "CMD:PING":
            self._log("[PING] Received PING from peer; sending PONG...")
            if self.conn_socket is not None:
                try:
                    self.conn_socket.sendall(b"CMD:PONG\n")
                except Exception as exc:
                    self._log(f"[PONG ERROR] {exc}")
        elif clean == "CMD:PONG":
            if self.last_ping_sent_at is not None:
                rtt_ms = int((time.monotonic() - self.last_ping_sent_at) * 1000)
                self.last_ping_sent_at = None
                self._log(f"[PONG] Peer alive! Round-trip: {rtt_ms}ms")
            else:
                self._log("[PONG] Peer alive!")
        elif clean == "CMD:BATTERY":
            self._log("[CMD] Peer requested battery status.")
            self.root.after(0, lambda: self.check_battery(share_with_peer=True))
        elif clean.startswith("MSG:"):
            body = clean[4:][:MAX_MSG_LEN]
            self._log(f"[PEER MSG] {body}")

    def _listen_peer(self, sock: socket.socket):
        while self.running and self.state == "Connected":
            try:
                raw = sock.recv(1024)
                if not raw:
                    self._log("[LINK] Peer disconnected.")
                    self.disconnect(silent=True)
                    break

                self._recv_buffer += raw.decode("utf-8", errors="ignore")
                while "\n" in self._recv_buffer:
                    line, self._recv_buffer = self._recv_buffer.split("\n", 1)
                    self._handle_incoming_line(line)
                    if not self.running or self.state != "Connected":
                        return
            except socket.timeout:
                continue
            except OSError:
                break

    def disconnect(self, silent: bool = False):
        self.running = False
        self._recv_buffer = ""
        for s in (self.conn_socket, self.client_socket, self.server_socket):
            if s is not None:
                try:
                    if s is self.conn_socket:
                        s.sendall(b"DISCONNECT\n")
                except Exception:
                    pass
                try:
                    s.close()
                except Exception:
                    pass

        self.conn_socket = None
        self.client_socket = None
        self.server_socket = None
        self.pairing_code = None
        self.code_expires_at = None
        self.connected_since = None
        self.last_ping_sent_at = None
        self._set_code_display("------", "Left: --")
        self._set_state("Disconnected", None)
        if not silent:
            self._log("[SESSION] Disconnected.")

    def _on_close(self):
        self.disconnect(silent=True)
        self.root.destroy()

    def _find_tool(self, name: str, fallbacks: list):
        found = shutil.which(name)
        if found:
            return found
        for path in fallbacks:
            if os.path.exists(path):
                return path
        return None

    def _find_adb(self):
        return self._find_tool("adb", [r"C:\adb\adb.exe", r"C:\scrcpy\adb.exe"])

    def _find_scrcpy(self):
        return self._find_tool("scrcpy", [r"C:\scrcpy\scrcpy.exe"])

    def _get_target_serial(self):
        self.refresh_adb_devices()
        if not self.connected_devices:
            messagebox.showwarning(
                "No Ready ADB Device",
                "Connect an authorized Android device with USB debugging enabled first.",
            )
            return None
        chosen = self.selected_device_var.get()
        return chosen if chosen in self.connected_devices else self.connected_devices[0]

    def _update_device_dropdown(self, ready_serials: list):
        menu = self.device_menu["menu"]
        menu.delete(0, "end")

        current = self.selected_device_var.get()
        if not ready_serials:
            self.selected_device_var.set("No Device")
            menu.add_command(
                label="No Device",
                command=lambda val="No Device": self.selected_device_var.set(val),
            )
            return

        for serial in ready_serials:
            menu.add_command(
                label=serial,
                command=lambda val=serial: self.selected_device_var.set(val),
            )

        if current in ready_serials:
            self.selected_device_var.set(current)
        else:
            self.selected_device_var.set(ready_serials[0])

    def refresh_adb_devices(self):
        adb_path = self._find_adb()
        if not adb_path:
            self.connected_devices = []
            self._update_device_dropdown([])
            self.adb_summary_label.configure(text="ADB Devices: adb.exe not found")
            self._log("[ADB] adb not found in PATH or C:\\scrcpy\\adb.exe.")
            return

        try:
            proc = subprocess.run(
                [adb_path, "devices"],
                capture_output=True,
                text=True,
                timeout=5,
            )
            lines = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
            devices = []
            for line in lines[1:]:
                parts = line.split()
                if len(parts) >= 2:
                    devices.append((parts[0], parts[1]))

            ready = [serial for serial, status in devices if status == "device"]
            self.connected_devices = ready
            self._update_device_dropdown(ready)

            if not devices:
                self.adb_summary_label.configure(text="ADB Devices: None attached")
                self._log("[ADB] No Android devices detected.")
            else:
                formatted = ", ".join(f"{s} ({st})" for s, st in devices)
                self.adb_summary_label.configure(text=f"ADB Devices: {formatted}")
                self._log(f"[ADB] Detected: {formatted}")
        except Exception as exc:
            self.connected_devices = []
            self._update_device_dropdown([])
            self.adb_summary_label.configure(text="ADB Devices: Check failed")
            self._log(f"[ADB ERROR] {exc}")

    def check_battery(self, share_with_peer: bool = True):
        self._log("[UI] Checking battery status...")
        target_serial = self._get_target_serial()
        if not target_serial:
            return

        adb_path = self._find_adb()
        if not adb_path:
            self._log("[ERROR] adb not found.")
            return

        try:
            proc = subprocess.run(
                [adb_path, "-s", target_serial, "shell", "dumpsys", "battery"],
                capture_output=True,
                text=True,
                timeout=8,
            )
            out = proc.stdout
            level_match = re.search(r"level:\s*(\d+)", out)
            status_match = re.search(r"status:\s*(\d+)", out)
            temp_match = re.search(r"temperature:\s*(\d+)", out)

            level_str = f"{level_match.group(1)}%" if level_match else "N/A"
            status_map = {
                "1": "Unknown",
                "2": "Charging",
                "3": "Discharging",
                "4": "Not charging",
                "5": "Full",
            }
            status_str = status_map.get(status_match.group(1), status_match.group(1)) if status_match else "N/A"
            temp_str = f"{int(temp_match.group(1)) / 10:.1f}C" if temp_match else "N/A"

            summary = f"Battery ({target_serial}): Level {level_str} | Status {status_str} | Temp {temp_str}"
            self._log(f"[BATTERY] {summary}")
            if share_with_peer and self._send_raw_message(summary):
                self._log("[BATTERY] Sent battery info to connected peer.")
        except Exception as exc:
            self._log(f"[BATTERY ERROR] {exc}")

    def request_peer_battery(self):
        self._log("[UI] Request Peer Battery button clicked.")
        if self.state != "Connected" or self.conn_socket is None:
            messagebox.showinfo("Not Connected", "Connect first before requesting peer battery.")
            return

        try:
            self.conn_socket.sendall(b"CMD:BATTERY\n")
            self._log("[CMD] Requested battery status from connected peer.")
        except Exception as exc:
            self._log(f"[CMD ERROR] {exc}")

    def take_screenshot(self):
        self._log("[UI] Take Screenshot button clicked.")
        target_serial = self._get_target_serial()
        if not target_serial:
            return

        adb_path = self._find_adb()
        if not adb_path:
            self._log("[ERROR] adb not found.")
            return

        save_dir = self._get_screenshot_dir()
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        file_path = os.path.join(save_dir, f"screenshot_{target_serial}_{stamp}.png")

        try:
            proc = subprocess.run(
                [adb_path, "-s", target_serial, "exec-out", "screencap", "-p"],
                capture_output=True,
                timeout=15,
            )
            if proc.returncode != 0 or not proc.stdout.startswith(b"\x89PNG"):
                err_txt = proc.stderr.decode("utf-8", errors="ignore").strip()
                self._log(f"[SCREENSHOT ERROR] Failed to capture image. {err_txt}")
                return

            with open(file_path, "wb") as f:
                f.write(proc.stdout)
            self._log(f"[SCREENSHOT] Saved ({target_serial}) to {file_path}")
        except Exception as exc:
            self._log(f"[SCREENSHOT ERROR] {exc}")

    def open_phone(self):
        self._log("[UI] Open Selected Phone (scrcpy) button clicked.")
        target_serial = self._get_target_serial()
        if not target_serial:
            return

        scrcpy_path = self._find_scrcpy()
        if not scrcpy_path:
            self._log("[ERROR] scrcpy not found in PATH or C:\\scrcpy\\scrcpy.exe.")
            messagebox.showwarning("scrcpy Not Found", "Install scrcpy or add it to PATH first.")
            return

        cmd = [scrcpy_path, "-s", target_serial]
        if self.turn_screen_off_var.get():
            cmd.append("--turn-screen-off")
        max_sz = self.max_size_var.get()
        if max_sz and max_sz != "Full":
            cmd.extend(["-m", max_sz])

        try:
            subprocess.Popen(cmd)
            self._log(f"[SCRCPY] Launched for {target_serial}: {' '.join(cmd)}")
        except Exception as exc:
            self._log(f"[SCRCPY ERROR] {exc}")


def main():
    root = tk.Tk()
    MyPhoneBridgeApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()