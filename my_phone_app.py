import random

code = f"{random.randint(100000, 999999)}"
print("=== MY PHONE BRIDGE ===")
print("Pairing Code:", code)
ans = input("Enter code: ").strip()
print("Connected!" if ans == code else "Wrong code!")