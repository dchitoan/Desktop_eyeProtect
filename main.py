# main.py

from app import EyeRestApp, add_to_startup

if __name__ == "__main__":
    add_to_startup()
    app = EyeRestApp(total_minutes=15)
    app.run_tray_icon()
