"""Задания 1 и 2. Библиотечная система на Tkinter в одном файле.

Запуск: python library_system.py
Откройте «Каталог книг», чтобы добавить книгу или найти её по названию.
Каталог хранится в памяти до закрытия программы.
"""

from datetime import date
import tkinter as tk
from tkinter import messagebox


class LibraryApp(tk.Tk):
    BACKGROUND = "#f4f7fb"
    TEXT_COLOR = "#17324f"
    BUTTON_COLOR = "#2563a6"
    HOVER_COLOR = "#347fc9"
    PRESSED_COLOR = "#174779"
    FIELDS = (
        ("title", "Название книги"),
        ("author", "Автор"),
        ("year", "Год издания"),
        ("genre", "Жанр"),
        ("quantity", "Количество экземпляров"),
    )

    def __init__(self):
        super().__init__()
        self.title("Библиотечная система")
        self.minsize(600, 400)
        self.configure(bg=self.BACKGROUND)
        self.center_window(800, 600)
        self.protocol("WM_DELETE_WINDOW", self.request_exit)
        self.catalog = []
        self.entries = {}
        self.form_buttons = {}

        footer = tk.Frame(self, bg="#e3eaf3")
        footer.pack(side="bottom", fill="x")
        self.status = tk.StringVar(value="Система готова к работе")
        tk.Label(
            footer, textvariable=self.status, bg="#e3eaf3", fg="#334155",
            font=("Arial", 10), anchor="w", padx=12, pady=5,
        ).pack(fill="x")

        self.main_menu = tk.Frame(self, bg=self.BACKGROUND)
        self.book_form = tk.Frame(self, bg=self.BACKGROUND)
        self.build_main_menu()
        self.build_book_form()
        self.show_main_menu()
        self.bind("<Configure>", self.resize_heading)

    def center_window(self, width, height):
        x = max(0, (self.winfo_screenwidth() - width) // 2)
        y = max(0, (self.winfo_screenheight() - height) // 2)
        self.geometry(f"{width}x{height}+{x}+{y}")

    def make_button(self, parent, text, command, width=20):
        button = tk.Button(
            parent, text=text, command=command, width=width,
            font=("Arial", 10), bg=self.BUTTON_COLOR, fg="white",
            activebackground=self.PRESSED_COLOR, activeforeground="white",
            relief="flat", bd=0, cursor="hand2", pady=5,
        )
        button.bind("<Enter>", lambda event: event.widget.configure(bg=self.HOVER_COLOR))
        button.bind("<Leave>", lambda event: event.widget.configure(bg=self.BUTTON_COLOR))
        return button

    def build_main_menu(self):
        header = tk.Frame(self.main_menu, bg=self.BACKGROUND)
        header.pack(fill="x", pady=(10, 10))
        self.welcome = tk.Label(
            header, text="Добро пожаловать в библиотечную систему",
            font=("Arial", 18, "bold"), bg=self.BACKGROUND, fg=self.TEXT_COLOR,
            wraplength=736, justify="center",
        )
        self.welcome.pack(fill="x", pady=(0, 8))
        tk.Label(
            header,
            text="Работа с каталогом книг, читателями,\nвыдачей и возвратом литературы.",
            font=("Arial", 11), bg=self.BACKGROUND, fg="#475569",
            justify="center",
        ).pack()
        menu = tk.Frame(self.main_menu, bg=self.BACKGROUND)
        menu.pack(expand=True, pady=(0, 8))
        actions = (
            ("Каталог книг", self.show_book_form),
            ("Читатели", lambda: self.show_section("Читатели")),
            ("Выдача и возврат", lambda: self.show_section("Выдача и возврат")),
            ("Выход", self.request_exit),
        )
        self.menu_buttons = {}
        for title, command in actions:
            button = self.make_button(menu, title, command, width=30)
            button.configure(font=("Arial", 12), pady=7)
            button.pack(pady=5)
            self.menu_buttons[title] = button

    def resize_heading(self, event):
        if event.widget is self:
            self.welcome.configure(wraplength=max(300, event.width - 64))

    def build_book_form(self):
        tk.Label(
            self.book_form, text="Добавление новой книги",
            font=("Arial", 18, "bold"), bg=self.BACKGROUND, fg=self.TEXT_COLOR,
        ).pack(pady=(0, 6))

        # Каждая подпись и её поле находятся в одной строке grid.
        fields_frame = tk.Frame(self.book_form, bg=self.BACKGROUND)
        fields_frame.pack(fill="x")
        fields_frame.columnconfigure(1, weight=1)
        for row, (key, label) in enumerate(self.FIELDS):
            tk.Label(
                fields_frame, text=label, font=("Arial", 11),
                bg=self.BACKGROUND, fg=self.TEXT_COLOR, anchor="w",
            ).grid(row=row, column=0, sticky="w", padx=(0, 14), pady=3)
            entry = tk.Entry(
                fields_frame, width=28, font=("Arial", 11),
                bg="white", fg="#172b42", relief="solid", bd=1,
            )
            entry.grid(row=row, column=1, sticky="ew", pady=3, ipady=2)
            self.entries[key] = entry

        buttons_frame = tk.Frame(self.book_form, bg=self.BACKGROUND)
        buttons_frame.pack(fill="x", pady=(6, 6))
        for column in range(3):
            buttons_frame.columnconfigure(column, weight=1, uniform="actions")
        actions = (
            ("Добавить книгу", self.add_book, 0, 0, 1),
            ("Очистить поля", self.clear_fields, 0, 1, 1),
            ("Показать данные", self.show_data, 0, 2, 1),
            ("Вернуться в главное меню", self.show_main_menu, 1, 0, 2),
            ("Выход", self.request_exit, 1, 2, 1),
        )
        for title, command, row, column, span in actions:
            button = self.make_button(buttons_frame, title, command)
            button.grid(
                row=row, column=column, columnspan=span,
                sticky="ew", padx=3, pady=3,
            )
            self.form_buttons[title] = button

        search_frame = tk.Frame(self.book_form, bg=self.BACKGROUND)
        search_frame.pack(fill="x")
        search_frame.columnconfigure(0, weight=1)
        tk.Label(
            search_frame, text="Поиск книги", font=("Arial", 11),
            bg=self.BACKGROUND, fg=self.TEXT_COLOR,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 4))
        self.search_entry = tk.Entry(
            search_frame, width=28, font=("Arial", 11),
            bg="white", fg="#172b42", relief="solid", bd=1,
        )
        self.search_entry.grid(row=1, column=0, sticky="ew", ipady=2, padx=(0, 8))
        self.search_button = self.make_button(search_frame, "Найти", self.find_book, width=12)
        self.search_button.grid(row=1, column=1, sticky="e")
        self.search_entry.bind("<Return>", lambda event: self.find_book())

    def show_book_form(self):
        self.main_menu.pack_forget()
        self.book_form.pack(fill="both", expand=True, padx=16, pady=8)
        self.status.set(f"Книг в каталоге: {len(self.catalog)}. Введите сведения о новой книге.")
        self.entries["title"].focus_set()

    def show_main_menu(self):
        self.book_form.pack_forget()
        self.main_menu.pack(fill="both", expand=True, padx=16, pady=12)
        self.status.set("Система готова к работе")

    def show_section(self, section):
        messagebox.showinfo(section, f"Открыт раздел «{section}».", parent=self)

    def validate_book(self):
        values = {key: entry.get().strip() for key, entry in self.entries.items()}
        for key, label in self.FIELDS:
            if not values[key]:
                self.warn(f"Заполните поле «{label}». Одних пробелов недостаточно.", key)
                return None

        year_text = values["year"]
        if len(year_text) != 4 or not year_text.isascii() or not year_text.isdigit():
            self.warn("Год издания должен состоять из четырёх цифр, например 2024.", "year")
            return None
        year = int(year_text)
        current_year = date.today().year
        if year < 1 or year > current_year:
            self.warn(f"Год издания должен быть от 0001 до {current_year}.", "year")
            return None

        try:
            quantity = int(values["quantity"])
        except ValueError:
            self.warn("Количество экземпляров должно быть целым положительным числом.", "quantity")
            return None
        if quantity <= 0:
            self.warn("Количество экземпляров должно быть больше нуля.", "quantity")
            return None

        return {
            "title": values["title"], "author": values["author"],
            "year": year, "genre": values["genre"], "quantity": quantity,
        }

    def warn(self, text, field):
        messagebox.showwarning("Проверьте данные", text, parent=self)
        self.entries[field].focus_set()

    @staticmethod
    def book_info(book):
        return (
            f"Название книги: {book['title']}\n"
            f"Автор: {book['author']}\n"
            f"Год издания: {book['year']:04d}\n"
            f"Жанр: {book['genre']}\n"
            f"Количество экземпляров: {book['quantity']}"
        )

    def add_book(self):
        book = self.validate_book()
        if book is None:
            return
        self.catalog.append(book)
        messagebox.showinfo("Книга добавлена", f"Книга «{book['title']}» добавлена в каталог.", parent=self)
        self.clear_fields()
        self.status.set(f"Книга добавлена. Книг в каталоге: {len(self.catalog)}")

    def clear_fields(self):
        for entry in self.entries.values():
            entry.delete(0, tk.END)
        self.search_entry.delete(0, tk.END)
        self.entries["title"].focus_set()
        self.status.set("Поля очищены")

    def show_data(self):
        book = self.validate_book()
        if book is not None:
            messagebox.showinfo("Введённые данные", self.book_info(book), parent=self)

    def find_book(self):
        query = self.search_entry.get().strip()
        if not query:
            messagebox.showwarning("Поиск книги", "Введите название книги для поиска.", parent=self)
            self.search_entry.focus_set()
            return
        found = [book for book in self.catalog if query.casefold() in book["title"].casefold()]
        if found:
            messagebox.showinfo(
                "Результат поиска", "\n\n".join(self.book_info(book) for book in found), parent=self,
            )
            self.status.set(f"Найдено книг: {len(found)}")
        else:
            messagebox.showinfo("Результат поиска", "Книги с таким названием не найдены.", parent=self)
            self.status.set("Совпадений не найдено")

    def request_exit(self):
        if messagebox.askyesno("Выход", "Закрыть приложение?", parent=self):
            self.destroy()


if __name__ == "__main__":
    LibraryApp().mainloop()
