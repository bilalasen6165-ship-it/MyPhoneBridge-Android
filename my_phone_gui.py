import random
import tkinter as tk
from tkinter import messagebox


def make_code():
  return f"{random.randint(100000, 999999)}"


def verify():
  if code_entry.get().strip() == code_var.get():
    status_lbl.config(
        text="Status: Connected (Zero-Drain Mode)", fg="#1b5e20"
    )
    messagebox.showinfo("MyPhoneBridge", "ግንኙነት ተሳክቷል! (Connected)")
  else:
    status_lbl.config(text="Status: Wrong Code", fg="#b71c1c")
    messagebox.showerror("Error", "የገባው ኮድ የተሳሳተ ነው።")


def refresh():
  code_var.set(make_code())
  code_entry.delete(0, tk.END)
  status_lbl.config(text="Status: Waiting for Code", fg="#0d47a1")


root = tk.Tk()
root.title("MyPhoneBridge Desktop")
root.geometry("400x250")

code_var = tk.StringVar(value=make_code())

tk.Label(
    root, text="MyPhoneBridge", font=("Arial", 16, "bold"), pady=8
).pack()
tk.Label(
    root, textvariable=code_var, font=("Consolas", 24, "bold"), pady=6
).pack()

code_entry = tk.Entry(root, font=("Arial", 12), justify="center", width=15)
code_entry.pack(pady=4)

btns = tk.Frame(root)
btns.pack(pady=8)

tk.Button(
    btns, text="Connect", command=verify, width=11, bg="#1976d2", fg="white"
).pack(side=tk.LEFT, padx=4)
tk.Button(btns, text="New Code", command=refresh, width=11).pack(
    side=tk.LEFT, padx=4
)

status_lbl = tk.Label(
    root,
    text="Status: Waiting for Code",
    fg="#0d47a1",
    font=("Arial", 10, "bold"),
)
status_lbl.pack(pady=6)

root.mainloop()