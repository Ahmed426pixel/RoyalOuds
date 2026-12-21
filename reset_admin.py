"""Forgot the admin password? Run:  python reset_admin.py
It removes the admin login (nothing else) and prints a new setup code. Then open /admin and set a new login."""
import os
import config, store
from admin_setup_code import new_code

con = store.connect(config.DB_PATH)
store.init(con)
store.save_settings(con, {"admin_hash": "", "admin_user": ""})
print(f"Admin login removed. Open /admin and use this setup code: {new_code()}")
