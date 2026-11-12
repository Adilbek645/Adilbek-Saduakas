import tkinter as tk


def main():
    root = tk.Tk()
    root.title("Регистрация студента")
    root.columnconfigure(1, weight=1)

    tk.Label(root, text="ФИО").grid(row=0, column=0, sticky="w", padx=16, pady=(16, 6))
    name_entry = tk.Entry(root, width=32)
    name_entry.grid(row=0, column=1, sticky="ew", padx=(0, 16), pady=(16, 6))

    tk.Label(root, text="Группа").grid(row=1, column=0, sticky="w", padx=16, pady=6)
    group_entry = tk.Entry(root, width=32)
    group_entry.grid(row=1, column=1, sticky="ew", padx=(0, 16), pady=6)

    tk.Label(root, text="Возраст").grid(row=2, column=0, sticky="w", padx=16, pady=6)
    age_entry = tk.Entry(root, width=32)
    age_entry.grid(row=2, column=1, sticky="ew", padx=(0, 16), pady=6)

    course = tk.IntVar(value=1)
    tk.Label(root, text="Курс").grid(row=3, column=0, sticky="w", padx=16, pady=6)
    course_options = tk.Frame(root)
    course_options.grid(row=3, column=1, sticky="w", pady=6)
    for number in range(1, 5):
        tk.Radiobutton(course_options, text=str(number), variable=course, value=number).pack(side=tk.LEFT)

    consent = tk.BooleanVar(value=False)
    tk.Checkbutton(root, text="Согласен на обработку данных", variable=consent).grid(
        row=4, column=0, columnspan=2, sticky="w", padx=16, pady=4
    )

    status = tk.Label(root, fg="#A12323", wraplength=300, justify="left")
    status.grid(row=6, column=0, columnspan=2, sticky="w", padx=16, pady=(0, 10))

    card = tk.Frame(root, relief="groove", borderwidth=2, padx=12, pady=8)
    tk.Label(card, text="Карточка студента", font=("Segoe UI", 11, "bold")).pack(anchor="w")
    card_details = tk.Label(card, justify="left", wraplength=280)
    card_details.pack(anchor="w", pady=(4, 0))

    def save_student(event=None):
        name = name_entry.get().strip()
        group = group_entry.get().strip()
        age_text = age_entry.get().strip()
        card.grid_remove()

        if not name or not group or not age_text:
            status.config(text="Пожалуйста, заполните все поля.")
            return
        try:
            age = int(age_text)
        except ValueError:
            status.config(text="Введите возраст целым числом.")
            return
        if not consent.get():
            status.config(text="Отметьте согласие на обработку данных.")
            return

        status.config(text="")
        card_details.config(text=f"ФИО: {name}\nГруппа: {group}\nВозраст: {age}\nКурс: {course.get()}")
        card.grid(row=7, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 16))

    def clear_form():
        name_entry.delete(0, tk.END)
        group_entry.delete(0, tk.END)
        age_entry.delete(0, tk.END)
        course.set(1)
        consent.set(False)
        status.config(text="")
        card.grid_remove()
        name_entry.focus_set()

    buttons = tk.Frame(root)
    buttons.grid(row=5, column=0, columnspan=2, sticky="w", padx=16, pady=8)
    tk.Button(buttons, text="Сохранить", command=save_student).pack(side=tk.LEFT, padx=(0, 6))
    tk.Button(buttons, text="Очистить", command=clear_form).pack(side=tk.LEFT)

    root.bind("<Return>", save_student)
    name_entry.focus_set()
    root.mainloop()


if __name__ == "__main__":
    main()
