import tkinter as tk


def main():
    root = tk.Tk()
    root.title("Кнопка и обработчик")

    label = tk.Label(root, text="Нажмите кнопку", width=24)
    label.pack(padx=20, pady=(18, 10))

    def change_text():
        label.config(text="Задание выполнено!")

    button = tk.Button(root, text="Выполнить", command=change_text)
    button.pack(padx=20, pady=(0, 18))

    root.mainloop()


if __name__ == "__main__":
    main()
