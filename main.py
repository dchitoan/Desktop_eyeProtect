# main.py

from app import EyeRestApp, add_to_startup
import threading
import winreg
import sys
import os


if __name__ == "__main__":
    add_to_startup()
    app = EyeRestApp(total_minutes=1)
    threading.Thread(target=app.run_tray_icon, daemon=True).start()
    app.root.mainloop()  # Tk must run in main thread
