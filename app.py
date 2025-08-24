# app.py

import time
import threading
import tkinter as tk
from tkinter import font as tkfont
from tkinter import simpledialog
from pystray import Icon, Menu, MenuItem
from PIL import Image, ImageDraw, ImageFont
import os
import sys
import winreg
import random
import json

DEFAULT_TIME_MINUTES = 20 # Minutes
CONFIG_FILE = "eyerest_config.json"

class EyeRestApp:
    def __init__(self, total_minutes=None):
        # Hidden root for Tkinter (must run in main thread)
        self.root = tk.Tk()
        self.root.withdraw()

        # Load saved settings or use default
        if total_minutes is None:
            saved_settings = self.load_settings()
            total_minutes = saved_settings.get('total_minutes', DEFAULT_TIME_MINUTES)
            print(f"Loaded settings: {saved_settings}, using total_minutes: {total_minutes}")

        self.minutes_left = total_minutes
        self.total_minutes = total_minutes
        self.running = True
        self.icon = None
        self.popup_open = False
        self.popup_window = None

        # Load teasing & idioms lists at startup
        self.teasing_lines = self.load_lines("teasing.txt")
        self.idiom_lines = self.load_lines("idioms.txt")

        self.startup_enabled = is_in_startup()

    def load_settings(self):
        """Load settings from config file"""
        config_path = get_resource_path(CONFIG_FILE)
        try:
            if os.path.exists(config_path):
                with open(config_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
        except Exception as e:
            print(f"Error loading config: {e}")
        return {}

    def save_settings(self):
        """Save current settings to config file"""
        config_path = get_resource_path(CONFIG_FILE)
        try:
            settings = {
                'total_minutes': self.total_minutes
            }
            with open(config_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=2)
            print(f"Settings saved to {config_path}: {settings}")
        except Exception as e:
            print(f"Error saving config: {e}")

    def toggle_startup(self, icon=None, item=None):
        if self.startup_enabled:
            remove_from_startup()
            self.startup_enabled = False
        else:
            add_to_startup()
            self.startup_enabled = True
        # Cập nhật menu check state
        icon.update_menu()

    def create_progress_clock_icon(self, minutes_left: int, total_minutes: int) -> Image.Image:
        size = 64
        image = Image.new('RGBA', (size, size), (255, 255, 255, 0))
        draw = ImageDraw.Draw(image)

        # Background circle
        draw.ellipse((4, 4, size - 4, size - 4), fill='white', outline='black', width=2)

        # Progress arc (angle starts at 12 o'clock, clockwise)
        angle = 360 * (minutes_left / total_minutes)
        draw.pieslice((4, 4, size - 4, size - 4), start=270, end=270 + angle, fill='skyblue')

        return image

    def load_lines(self, file_path):
        # Handle both development and packaged environments
        
        path = get_resource_path(file_path)
        possible_paths = [
            path,  # Current directory
            file_path,
            os.path.join(os.path.dirname(sys.executable), file_path),  # PyInstaller executable directory
            os.path.join(os.path.dirname(__file__), file_path),  # Script directory
        ]
        
        for path in possible_paths:
            if os.path.exists(path):
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        return [line.strip() for line in f if line.strip()]
                except Exception as e:
                    print(f"Error reading {path}: {e}")
                    continue
        
        # Fallback: return default messages if files not found
        if file_path == "teasing.txt":
            return ["Time to give your eyes a break!", "Even superheroes need to blink!", "Your eyes are begging for mercy!"]
        elif file_path == "idioms.txt":
            return ["A stitch in time saves nine", "All work and no play makes Jack a dull boy", "Early to bed, early to rise"]
        
        return []

    def show_custom_popup(self):
        # Safety check: close any existing popup before creating new one
        if self.popup_open:
            return

        self.popup_open = True

        def create_popup():
            win = tk.Toplevel(self.root)
            self.popup_window = win
            win.title("Relax your Eyes")
            win.attributes('-topmost', True)

            # Center the popup
            screen_width = win.winfo_screenwidth()
            screen_height = win.winfo_screenheight()
            width, height = int(screen_width * 1.0), int(screen_height * 1.0)
            x = int((screen_width // 2) - (width // 2))
            y = int((screen_height // 2) - (height // 2))
            win.geometry(f"{width}x{height}+{x}+{y}")
            win.configure(bg='#e8f5e8')

            # Frame
            main_frame = tk.Frame(win, bg='#e8f5e8', padx=30, pady=30)
            main_frame.pack(fill='both', expand=True)

            font = tkfont.Font(family="Helvetica", size=14, weight="bold")
            teasing_line = random.choice(self.teasing_lines) if self.teasing_lines else ""
            idiom_line = random.choice(self.idiom_lines) if self.idiom_lines else ""
            message = f"{teasing_line}\n\n{idiom_line}"

            label = tk.Label(main_frame, text=message, font=font,
                             wraplength=480, justify="center",
                             bg='#e8f5e8', fg='#2d5a2d', pady=20)
            label.pack(pady=20)

            def close_popup():
                self.popup_open = False
                self.popup_window = None
                win.destroy()
                self.reset_timer()

            btn = tk.Button(main_frame, text="Got it!",
                            font=("Helvetica", 12, "bold"),
                            command=close_popup,
                            bg='#4CAF50', fg='white',
                            activebackground='#45a049',
                            activeforeground='white',
                            relief='flat', padx=30, pady=8,
                            cursor='hand2')
            btn.pack(pady=20)

            win.bind('<Return>', lambda e: close_popup())
            win.bind('<Escape>', lambda e: close_popup())
            win.protocol("WM_DELETE_WINDOW", close_popup)
            win.resizable(False, False)

        # Schedule popup safely on main thread
        self.root.after(0, create_popup)

    def countdown_loop(self):
        while self.running:
            time_to_sleep = 1  # second

            if self.minutes_left > 0:
                time.sleep(time_to_sleep)
                self.minutes_left -= time_to_sleep/60
                if self.minutes_left < 0:
                    self.minutes_left = 0

                mins = int(self.minutes_left*60 // 60)
                secs = int(self.minutes_left*60 % 60)
                self.icon.title = f"{mins:02d}:{secs:02d} / {self.total_minutes}mins"
                self.icon.icon = self.create_progress_clock_icon(self.minutes_left, self.total_minutes)
            else:
                if not self.popup_open:
                    self.root.after(0, self.show_custom_popup())
                time.sleep(time_to_sleep)


    def run_tray_icon(self):
        menu = Menu(
            MenuItem('Set Timer', self.set_timer),
            MenuItem('Reset Timer', self.reset_timer),
            MenuItem(
                lambda item: 'Run on startup',
                self.toggle_startup,
                checked=lambda item: self.startup_enabled
            ),
            MenuItem('Quit', self.quit_app)
        )
        self.icon = Icon("EyeRest", self.create_progress_clock_icon(self.minutes_left, self.total_minutes), menu=menu)
        self.icon.title = f"{int(self.minutes_left*60)}s-{int(self.total_minutes)}mins"
        threading.Thread(target=self.countdown_loop, daemon=True).start()
        self.icon.run()

    def reset_timer(self, icon=None, item=None):
        self.minutes_left = self.total_minutes
        if self.icon:
            self.icon.title = f"{self.minutes_left} min left"
            self.icon.icon = self.create_progress_clock_icon(self.minutes_left, self.total_minutes)
        

    def set_timer(self, icon=None, item=None):
        def ask_new_time():
            new_time = simpledialog.askinteger("Reset Timer",
                                               "Enter new countdown time (minutes):",
                                               minvalue=1, maxvalue=180,
                                               parent=self.root)
            if new_time:
                self.total_minutes = new_time
                self.save_settings()  # Save the new setting
                self.reset_timer()

        self.root.after(0, ask_new_time)

    def quit_app(self, icon=None, item=None):
        self.save_settings()  # Save current settings before quitting
        self.running = False
        if self.icon:
            self.icon.stop()
        if self.popup_window:
            try:
                self.popup_window.destroy()
            except:
                pass
        self.root.quit()



def add_to_startup(app_name="EyeRestApp", file_path=None):
    if file_path is None:
        if getattr(sys, 'frozen', False):
            file_path = sys.executable
        else:
            file_path = f'"{sys.executable}" "{os.path.realpath(sys.argv[0])}"'
    key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as regkey:
            winreg.SetValueEx(regkey, app_name, 0, winreg.REG_SZ, file_path)
    except PermissionError:
        print("Cannot add to startup: Permission denied")

def remove_from_startup(app_name="EyeRestApp"):
    key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as regkey:
            try:
                winreg.DeleteValue(regkey, app_name)
            except FileNotFoundError:
                pass  # Entry chưa tồn tại
    except PermissionError:
        print("Cannot remove from startup: Permission denied")

def is_in_startup(app_name="EyeRestApp"):
    key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_READ) as regkey:
            try:
                winreg.QueryValueEx(regkey, app_name)
                return True
            except FileNotFoundError:
                return False
    except PermissionError:
        return False


def get_resource_path(file_name):
    """Trả về path đúng khi chạy script hoặc exe PyInstaller"""
    if getattr(sys, 'frozen', False):
        # Khi chạy exe
        base_path = os.path.dirname(sys.executable)
    else:
        # Khi chạy script Python
        base_path = os.path.dirname(__file__)
    return os.path.join(base_path, file_name)