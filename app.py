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

DEFAULT_TIME_MINUTES = 20 # Minutes

class EyeRestApp:
    def __init__(self, total_minutes=DEFAULT_TIME_MINUTES):
        self.minutes_left = total_minutes
        self.total_minutes = total_minutes
        self.running = True
        self.icon = None
        self.popup_open = False
        self.popup_window = None

        # Load teasing & idioms lists at startup
        self.teasing_lines = self.load_lines("teasing.txt")
        self.idiom_lines = self.load_lines("idioms.txt")


    def create_progress_clock_icon(self, minutes_left: int, total_minutes: int) -> Image.Image:
        size = 64
        image = Image.new('RGBA', (size, size), (255, 255, 255, 0))
        draw = ImageDraw.Draw(image)

        # Background circle
        draw.ellipse((4, 4, size - 4, size - 4), fill='white', outline='black', width=2)

        # Progress arc (angle starts at 12 o'clock, clockwise)
        angle = 360 * (minutes_left / total_minutes)
        draw.pieslice((4, 4, size - 4, size - 4), start=270, end=270 + angle, fill='skyblue')

        # Optional: Number in the center
        try:
            font = ImageFont.truetype("arial.ttf", 18)
        except:
            font = ImageFont.load_default()

        #text = str(int(minutes_left*60)) + 's'
        #bbox = draw.textbbox((0, 0), text, font=font)
        #text_width = bbox[2] - bbox[0]
        #text_height = bbox[3] - bbox[1]
        #text_position = ((size - text_width) // 2, (size - text_height) // 2)
        #draw.text(text_position, text, fill='black', font=font)

        return image

    def load_lines(self, file_path):
        # Handle both development and packaged environments
        possible_paths = [
            file_path,  # Current directory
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
        if self.popup_open and self.popup_window:
            # Restore if minimized, bring to front
            self.popup_window.deiconify()
            self.popup_window.lift()
            self.popup_window.attributes('-topmost', True)
            self.popup_window.after(100, lambda: self.popup_window.attributes('-topmost', False))
            return

        self.popup_open = True

        def popup():
            win = tk.Tk()
            self.popup_window = win  # Store the reference

            win.title("Relax your Eyes")
            win.attributes('-topmost', True)

            # Center the popup

            screen_width = win.winfo_screenwidth()
            screen_height = win.winfo_screenheight()
            width, height = int(screen_width*0.5), int(screen_height*0.5)
            x = int((screen_width // 2) - (width // 2))
            y = int((screen_height // 2) - (height // 2))
            win.geometry(f"{width}x{height}+{x}+{y}")

            font = tkfont.Font(family="Helvetica", size=14, weight="bold")

            # Load random lines
            teasing_line = random.choice(self.teasing_lines) if self.teasing_lines else ""
            idiom_line = random.choice(self.idiom_lines) if self.idiom_lines else ""
            message = f"{teasing_line}\n\n{idiom_line}"

            label = tk.Label(
                win,
                text=message,
                font=font,
                wraplength=480,
                justify="center"
            )            
            label.pack(pady=20)

            def close_popup():
                self.popup_open = False
                self.popup_window = None
                win.destroy()
                self.reset_timer()

            btn = tk.Button(win, text="Got it!", font=("Helvetica", 12), command=close_popup)
            btn.pack(pady=10)

            # Add Enter and Esc key bindings
            win.bind('<Return>', lambda event: close_popup())
            win.bind('<Escape>', lambda event: close_popup())

            win.mainloop()

        threading.Thread(target=popup).start()

    def countdown_loop(self):
        while self.running:
            time_to_sleep = self.total_minutes/10 # Seconds
            time.sleep(time_to_sleep)
            self.minutes_left -= time_to_sleep/60 
            if self.minutes_left < 0:
                self.minutes_left = 0
            self.icon.title = f"{int(self.minutes_left*60)}s-{int(self.total_minutes)}mins"
            self.icon.icon = self.create_progress_clock_icon(self.minutes_left, self.total_minutes)
            if self.minutes_left <= 0:
                self.show_custom_popup()
                # self.reset_timer() ware move to close_popup()

    def run_tray_icon(self):
        menu = Menu(
            MenuItem('Set Timer', self.set_timer),
            MenuItem('Reset Timer', self.reset_timer),
            MenuItem('Quit', self.quit_app)
        )
        self.icon = Icon("EyeRest", self.create_progress_clock_icon(self.minutes_left, self.total_minutes), menu=menu)
        self.icon.title = f"{self.minutes_left}/{self.total_minutes} min left"
        threading.Thread(target=self.countdown_loop, daemon=True).start()
        self.icon.run()

    def reset_timer(self, icon=None, item=None):
        self.minutes_left = self.total_minutes
        if self.icon:
            self.icon.title = f"{self.minutes_left} min left"
            self.icon.icon = self.create_progress_clock_icon(self.minutes_left, self.total_minutes)

    def set_timer(self, icon=None, item=None):
        def ask_new_time():
            root = tk.Tk()
            root.withdraw()
            new_time = simpledialog.askinteger("Reset Timer", "Enter new countdown time (minutes):", minvalue=1, maxvalue=180)
            root.destroy()

            if new_time:
                self.total_minutes = new_time
                self.reset_timer()

        threading.Thread(target=ask_new_time).start()

    def quit_app(self, icon=None, item=None):
        self.running = False
        if self.icon:
            self.icon.stop()

def add_to_startup(app_name="EyeRestApp", file_path=None):
    if file_path is None:
        file_path = os.path.realpath(sys.argv[0])
    key = r"Software\Microsoft\Windows\CurrentVersion\Run"
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as regkey:
        winreg.SetValueEx(regkey, app_name, 0, winreg.REG_SZ, file_path)
