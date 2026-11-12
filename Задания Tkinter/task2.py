import tkinter as tk


def main():
    root = tk.Tk()
    root.title("Информация")

    name = tk.Label(root, text="ФИО: Айдана Садыкова", font=("Segoe UI", 18, "bold"))
    group = tk.Label(root, text="Группа: ИС-21", fg="#24436A")
    subject = tk.Label(root, text="Дисциплина: Программирование на Python", fg="#24436A")

    name.pack(padx=24, pady=(18, 10))
    group.pack(padx=24, pady=(0, 6))
    subject.pack(padx=24, pady=(0, 18))

    root.mainloop()


if __name__ == "__main__":
    main()
