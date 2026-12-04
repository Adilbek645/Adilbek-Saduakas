"""Задание 1. Главное окно библиотечной системы на Tkinter.

Запуск: python task1_library_window.py
"""

import tkinter as tk
from tkinter import messagebox


class LibraryWindow(tk.Tk):
    BACKGROUND = "#f4f7fb"
    BUTTON_COLOR = "#2563a6"
    HOVER_COLOR = "#347fc9"
    PRESSED_COLOR = "#174779"

    def __init__(self):
        super().__init__()
        self.title("Библиотечная система")
        self.minsize(600, 400)
        self.configure(bg=self.BACKGROUND)
        self.center_window(800, 600)

        # Строка состояния остаётся внизу при изменении размера окна.
        footer = tk.Frame(self, bg="#e3eaf3")
        footer.pack(side="bottom", fill="x")
        self.status = tk.StringVar(value="Система готова к работе")
        tk.Label(
            footer, textvariable=self.status, bg="#e3eaf3", fg="#334155",
            font=("Arial", 10), anchor="w", padx=14, pady=6,
        ).pack(fill="x")

        header = tk.Frame(self, bg=self.BACKGROUND)
        header.pack(fill="x", padx=24, pady=(22, 10))
        self.welcome = tk.Label(
            header, text="Добро пожаловать в библиотечную систему",
            bg=self.BACKGROUND, fg="#17324f", font=("Arial", 18, "bold"),
            wraplength=750, justify="center",
        )
        self.welcome.pack(fill="x", pady=(0, 10))
        tk.Label(
            header,
            text="Работа с каталогом книг, читателями,\nвыдачей и возвратом литературы.",
            bg=self.BACKGROUND, fg="#475569", font=("Arial", 11),
            justify="center",
        ).pack()

        menu = tk.Frame(self, bg=self.BACKGROUND)
        menu.pack(expand=True, pady=(0, 12))
        self.buttons = {}
        for title in ("Каталог книг", "Читатели", "Выдача и возврат", "Выход"):
            command = self.destroy if title == "Выход" else (
                lambda section=title: self.open_section(section)
            )
            button = tk.Button(
                menu, text=title, command=command, width=30,
                font=("Arial", 12), bg=self.BUTTON_COLOR, fg="white",
                activebackground=self.PRESSED_COLOR, activeforeground="white",
                relief="flat", bd=0, cursor="hand2", pady=7,
            )
            button.pack(pady=5)
            button.bind("<Enter>", lambda event: event.widget.configure(bg=self.HOVER_COLOR))
            button.bind("<Leave>", lambda event: event.widget.configure(bg=self.BUTTON_COLOR))
            self.buttons[title] = button

        self.bind("<Configure>", self.resize_heading)

    def center_window(self, width, height):
        x = max(0, (self.winfo_screenwidth() - width) // 2)
        y = max(0, (self.winfo_screenheight() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def resize_heading(self, event):
        if event.widget is self:
            self.welcome.configure(wraplength=max(300, event.width - 48))

    def open_section(self, section):
        messagebox.showinfo(
            section, f"Выбран раздел «{section}».\nФункции раздела будут добавлены позже.",
            parent=self,
        )
        self.status.set(f"Выбран раздел: {section}")


if __name__ == "__main__":
    LibraryWindow().mainloop()
