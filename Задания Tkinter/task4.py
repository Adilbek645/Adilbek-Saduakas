import tkinter as tk


def main():
    root = tk.Tk()
    root.title("Форма ввода данных")
    root.columnconfigure(1, weight=1)

    tk.Label(root, text="Имя").grid(row=0, column=0, sticky="w", padx=16, pady=(16, 6))
    name_entry = tk.Entry(root, width=26)
    name_entry.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=(16, 6))

    tk.Label(root, text="Возраст").grid(row=1, column=0, sticky="w", padx=16, pady=6)
    age_entry = tk.Entry(root, width=26)
    age_entry.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

    result = tk.Label(root, wraplength=300)
    result.grid(row=3, column=0, columnspan=2, padx=16, pady=(4, 16))

    def show_data():
        name = name_entry.get().strip()
        age = age_entry.get().strip()
        if not name or not age:
            result.config(text="Пожалуйста, заполните все поля.")
            return
        result.config(text=f"{name}, вам {age} лет")

    button = tk.Button(root, text="Показать данные", command=show_data)
    button.grid(row=2, column=0, columnspan=2, pady=8)

    root.mainloop()


if __name__ == "__main__":
    main()
