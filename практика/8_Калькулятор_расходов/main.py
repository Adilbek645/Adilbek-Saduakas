"""Практическое задание «Калькулятор расходов» (Tkinter)."""
import csv
import os
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk, messagebox

BASE = os.path.dirname(os.path.abspath(__file__))
EXPENSES_FILE = os.path.join(BASE, "expenses.csv")
BUDGET_FILE = os.path.join(BASE, "budget.csv")
DATE_FMT = "%d.%m.%Y"

CATEGORIES = ["Продукты", "Транспорт", "Коммунальные услуги", "Развлечения", "Образование", "Здоровье",
              "Одежда", "Другие расходы"]
PAYMENTS = ["Наличные", "Банковская карта", "Перевод", "Электронный кошелёк"]
FIELDS = ["id", "name", "category", "amount", "date", "payment", "note"]


def parse_date(s):
    return datetime.strptime(s.strip(), DATE_FMT).date()


def money(x):
    return f"{x:,.2f}".replace(",", " ") + " ₸"


class ExpenseApp:
    def __init__(self, root):
        self.root = root
        root.title("Калькулятор расходов")
        root.geometry("1100x720")
        root.minsize(900, 650)
        self.expenses = []
        self.budget = 0.0
        self.editing_id = None
        self.build_ui()
        self.load_data()
        self.refresh()

    # ================================================================ UI
    def build_ui(self):
        main = ttk.Frame(self.root, padding=6)
        main.pack(fill="both", expand=True)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(1, weight=1)

        # ---- форма
        form = ttk.LabelFrame(main, text="Расход", padding=6)
        form.grid(row=0, column=0, rowspan=2, sticky="nsw", padx=(0, 6))
        self.v = {k: tk.StringVar() for k in FIELDS}
        rows = [("Название", "name", None), ("Сумма, ₸", "amount", None), ("Категория", "category", CATEGORIES),
                ("Дата (ДД.ММ.ГГГГ)", "date", None), ("Способ оплаты", "payment", PAYMENTS),
                ("Примечание", "note", None)]
        for i, (t, k, vals) in enumerate(rows):
            ttk.Label(form, text=t).grid(row=i, column=0, sticky="w", pady=2)
            if vals:
                ttk.Combobox(form, textvariable=self.v[k], values=vals, state="readonly", width=22).grid(row=i, column=1)
            else:
                ttk.Entry(form, textvariable=self.v[k], width=24).grid(row=i, column=1, pady=2)
        self.v["date"].set(date.today().strftime(DATE_FMT))
        bf = ttk.Frame(form)
        bf.grid(row=6, column=0, columnspan=2, sticky="ew", pady=6)
        self.add_btn = ttk.Button(bf, text="Добавить расход", command=self.add_expense)
        self.add_btn.pack(fill="x", pady=1)
        self.save_btn = ttk.Button(bf, text="Сохранить изменения", command=self.save_edit, state="disabled")
        self.save_btn.pack(fill="x", pady=1)
        ttk.Button(bf, text="Изменить выбранный", command=self.start_edit).pack(fill="x", pady=1)
        ttk.Button(bf, text="Удалить выбранный", command=self.delete_expense).pack(fill="x", pady=1)
        ttk.Button(bf, text="Очистить форму", command=self.clear_form).pack(fill="x", pady=1)

        # ---- бюджет и итоги
        tot = ttk.LabelFrame(form, text="Итоги", padding=6)
        tot.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(6, 0))
        self.budget_var = tk.StringVar()
        ttk.Label(tot, text="Месячный бюджет:").grid(row=0, column=0, sticky="w")
        ttk.Entry(tot, textvariable=self.budget_var, width=12).grid(row=0, column=1, sticky="w")
        ttk.Button(tot, text="Установить", command=self.set_budget).grid(row=0, column=2, padx=3)
        self.summary = tk.StringVar()
        ttk.Label(tot, textvariable=self.summary, justify="left").grid(row=1, column=0, columnspan=3, sticky="w", pady=4)
        self.rest_label = tk.Label(tot, text="", font=("Segoe UI", 11, "bold"))
        self.rest_label.grid(row=2, column=0, columnspan=3, sticky="w")
        ttk.Button(tot, text="Статистика по категориям", command=self.show_categories).grid(row=3, column=0, columnspan=3, sticky="ew", pady=(6, 1))
        ttk.Button(tot, text="Очистить все данные", command=self.clear_all).grid(row=4, column=0, columnspan=3, sticky="ew")

        # ---- поиск / фильтры / сортировка
        sf = ttk.LabelFrame(main, text="Поиск, фильтры и сортировка", padding=6)
        sf.grid(row=0, column=1, sticky="ew")
        self.q = tk.StringVar()
        self.f_cat, self.f_pay = tk.StringVar(value="Все"), tk.StringVar(value="Все")
        self.f_from, self.f_to, self.f_min, self.f_max = (tk.StringVar() for _ in range(4))
        self.sort_var, self.desc = tk.StringVar(value="Без сортировки"), tk.BooleanVar()
        r1 = ttk.Frame(sf)
        r1.pack(fill="x")
        ttk.Label(r1, text="Название:").pack(side="left")
        ttk.Entry(r1, textvariable=self.q, width=18).pack(side="left", padx=3)
        ttk.Button(r1, text="Найти", command=self.refresh).pack(side="left")
        ttk.Button(r1, text="Сбросить поиск", command=lambda: self.q.set("")).pack(side="left", padx=3)
        ttk.Label(r1, text="Сортировка:").pack(side="left", padx=(12, 2))
        ttk.Combobox(r1, textvariable=self.sort_var, state="readonly", width=14,
                     values=["Без сортировки", "Название", "Сумма", "Дата", "Категория"]).pack(side="left")
        ttk.Radiobutton(r1, text="по возрастанию", variable=self.desc, value=False, command=self.refresh).pack(side="left", padx=2)
        ttk.Radiobutton(r1, text="по убыванию", variable=self.desc, value=True, command=self.refresh).pack(side="left")
        r2 = ttk.Frame(sf)
        r2.pack(fill="x", pady=(4, 0))
        ttk.Label(r2, text="Категория:").pack(side="left")
        ttk.Combobox(r2, textvariable=self.f_cat, values=["Все"] + CATEGORIES, state="readonly", width=17).pack(side="left", padx=2)
        ttk.Label(r2, text="Оплата:").pack(side="left")
        ttk.Combobox(r2, textvariable=self.f_pay, values=["Все"] + PAYMENTS, state="readonly", width=16).pack(side="left", padx=2)
        for t, var, w in (("Дата с:", self.f_from, 10), ("по:", self.f_to, 10), ("Сумма от:", self.f_min, 7),
                          ("до:", self.f_max, 7)):
            ttk.Label(r2, text=t).pack(side="left", padx=(4, 1))
            ttk.Entry(r2, textvariable=var, width=w).pack(side="left")
        ttk.Button(r2, text="Применить", command=self.refresh).pack(side="left", padx=3)
        ttk.Button(r2, text="Показать все", command=self.show_all).pack(side="left")
        for var in (self.q, self.f_cat, self.f_pay, self.sort_var):
            var.trace_add("write", lambda *a: self.refresh())  # поиск во время ввода

        # ---- таблица
        tf = ttk.LabelFrame(main, text="Расходы", padding=6)
        tf.grid(row=1, column=1, sticky="nsew", pady=(6, 0))
        tf.columnconfigure(0, weight=1)
        tf.rowconfigure(0, weight=1)
        cols = [("id", "№"), ("name", "Название"), ("category", "Категория"), ("amount", "Сумма"),
                ("date", "Дата"), ("payment", "Способ оплаты"), ("note", "Примечание")]
        self.tree = ttk.Treeview(tf, columns=[k for k, _ in cols], show="headings")
        for (k, t), w in zip(cols, [45, 180, 150, 110, 90, 140, 220]):
            self.tree.heading(k, text=t)
            self.tree.column(k, width=w, minwidth=40, anchor="e" if k == "amount" else "w")
        vs = ttk.Scrollbar(tf, orient="vertical", command=self.tree.yview)
        hs = ttk.Scrollbar(tf, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<Double-1>", lambda e: self.start_edit())
        self.shown_var = tk.StringVar()
        ttk.Label(tf, textvariable=self.shown_var).grid(row=2, column=0, sticky="w")

    # ============================================================ данные
    def load_data(self):
        bad = 0
        try:
            if os.path.exists(EXPENSES_FILE):
                with open(EXPENSES_FILE, encoding="utf-8-sig", newline="") as fh:
                    reader = csv.DictReader(fh)
                    if reader.fieldnames is None or not set(FIELDS) <= set(reader.fieldnames):
                        raise ValueError("неверный заголовок файла")
                    for r in reader:
                        try:
                            e = {k: (r.get(k) or "").strip() for k in FIELDS}
                            e["id"] = int(e["id"])
                            e["amount"] = float(e["amount"])
                            parse_date(e["date"])
                            if e["amount"] <= 0:
                                raise ValueError
                            self.expenses.append(e)
                        except (ValueError, AttributeError):
                            bad += 1
        except (OSError, csv.Error, ValueError, UnicodeDecodeError) as err:
            messagebox.showerror("Ошибка загрузки", f"Файл расходов повреждён: {err}\nНачинаем с пустого списка.")
            self.expenses = []
        if bad:
            messagebox.showwarning("Повреждённые данные", f"Пропущено повреждённых записей: {bad}")
        try:
            if os.path.exists(BUDGET_FILE):
                with open(BUDGET_FILE, encoding="utf-8-sig", newline="") as fh:
                    rows = list(csv.DictReader(fh))
                self.budget = float(rows[0]["budget"]) if rows else 0.0
        except (OSError, csv.Error, ValueError, KeyError, IndexError):
            messagebox.showwarning("Бюджет", "Файл бюджета повреждён, бюджет сброшен.")
            self.budget = 0.0
        self.budget_var.set(f"{self.budget:g}" if self.budget else "")

    def save_data(self):
        try:
            with open(EXPENSES_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=FIELDS)
                w.writeheader()
                w.writerows(self.expenses)
            with open(BUDGET_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=["budget"])
                w.writeheader()
                w.writerow({"budget": self.budget})
        except OSError as err:
            messagebox.showerror("Ошибка записи", f"Не удалось сохранить данные:\n{err}")

    # ============================================================ логика
    def read_form(self):
        d = {k: self.v[k].get().strip() for k in FIELDS if k != "id"}
        if not d["name"] or not d["amount"] or not d["date"]:
            raise ValueError("Заполните название, сумму и дату.")
        try:
            d["amount"] = float(d["amount"].replace(",", ".").replace(" ", ""))
        except ValueError:
            raise ValueError("Сумма должна быть числом.")
        if d["amount"] <= 0:
            raise ValueError("Сумма должна быть положительным числом.")
        try:
            parse_date(d["date"])
        except ValueError:
            raise ValueError("Дата должна быть в формате ДД.ММ.ГГГГ.")
        if d["category"] not in CATEGORIES:
            raise ValueError("Выберите категорию.")
        if d["payment"] not in PAYMENTS:
            raise ValueError("Выберите способ оплаты.")
        return d

    def add_expense(self):
        try:
            d = self.read_form()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        d["id"] = max([e["id"] for e in self.expenses], default=0) + 1
        self.expenses.append(d)
        self.after_change()
        self.clear_form()

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите запись в таблице.")
            return None
        return next((e for e in self.expenses if str(e["id"]) == sel[0]), None)

    def start_edit(self):
        e = self.selected()
        if not e:
            return
        for k in FIELDS:
            self.v[k].set(f"{e[k]:g}" if k == "amount" else e[k])
        self.editing_id = e["id"]
        self.add_btn.configure(state="disabled")
        self.save_btn.configure(state="normal")

    def save_edit(self):
        e = next((x for x in self.expenses if x["id"] == self.editing_id), None)
        if not e:
            self.clear_form()
            return
        try:
            d = self.read_form()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        e.update(d)
        self.after_change()
        self.clear_form()

    def delete_expense(self):
        e = self.selected()
        if e and messagebox.askyesno("Удаление", f"Удалить расход «{e['name']}» на {money(e['amount'])}?"):
            self.expenses.remove(e)
            self.after_change()

    def after_change(self):
        self.save_data()  # запись после каждого добавления, изменения, удаления
        self.refresh()
        if self.budget and self.total() > self.budget:
            messagebox.showwarning("Бюджет превышен",
                                   f"Расходы превышают бюджет на {money(self.total() - self.budget)}!")

    def set_budget(self):
        try:
            b = float(self.budget_var.get().replace(",", ".").replace(" ", "") or 0)
            if b < 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Бюджет должен быть неотрицательным числом.")
            return
        self.budget = b
        self.after_change()

    def clear_form(self):
        for k in FIELDS:
            self.v[k].set("")
        self.v["date"].set(date.today().strftime(DATE_FMT))
        self.editing_id = None
        self.add_btn.configure(state="normal")
        self.save_btn.configure(state="disabled")

    def clear_all(self):
        if messagebox.askyesno("Очистка", "Удалить ВСЕ расходы и сбросить бюджет? Действие необратимо."):
            self.expenses.clear()
            self.budget = 0.0
            self.budget_var.set("")
            self.save_data()
            self.clear_form()
            self.refresh()

    def show_all(self):
        self.q.set("")
        self.f_cat.set("Все")
        self.f_pay.set("Все")
        for v in (self.f_from, self.f_to, self.f_min, self.f_max):
            v.set("")
        self.sort_var.set("Без сортировки")
        self.refresh()

    # ======================================================= отображение
    def total(self):
        return sum(e["amount"] for e in self.expenses)

    def filtered(self):
        rows = list(self.expenses)
        q = self.q.get().strip().lower()
        if q:
            rows = [e for e in rows if q in e["name"].lower()]
        if self.f_cat.get() != "Все":
            rows = [e for e in rows if e["category"] == self.f_cat.get()]
        if self.f_pay.get() != "Все":
            rows = [e for e in rows if e["payment"] == self.f_pay.get()]
        try:
            if self.f_from.get().strip():
                rows = [e for e in rows if parse_date(e["date"]) >= parse_date(self.f_from.get())]
            if self.f_to.get().strip():
                rows = [e for e in rows if parse_date(e["date"]) <= parse_date(self.f_to.get())]
            if self.f_min.get().strip():
                rows = [e for e in rows if e["amount"] >= float(self.f_min.get().replace(",", "."))]
            if self.f_max.get().strip():
                rows = [e for e in rows if e["amount"] <= float(self.f_max.get().replace(",", "."))]
        except ValueError:
            messagebox.showerror("Ошибка фильтра", "Даты — в формате ДД.ММ.ГГГГ, суммы — числами.")
        key = {"Название": lambda e: e["name"].lower(), "Сумма": lambda e: e["amount"],
               "Дата": lambda e: parse_date(e["date"]), "Категория": lambda e: e["category"]}.get(self.sort_var.get())
        if key:
            rows.sort(key=key, reverse=self.desc.get())
        return rows

    def refresh(self):
        rows = self.filtered()
        self.tree.delete(*self.tree.get_children())
        for e in rows:
            self.tree.insert("", "end", iid=str(e["id"]), values=(
                e["id"], e["name"], e["category"], money(e["amount"]), e["date"], e["payment"], e["note"]))
        self.shown_var.set(f"Показано записей: {len(rows)} на сумму {money(sum(e['amount'] for e in rows))}")
        n, total = len(self.expenses), self.total()
        if n:
            big = max(self.expenses, key=lambda e: e["amount"])
            small = min(self.expenses, key=lambda e: e["amount"])
            big_text = "{} ({})".format(big["name"], money(big["amount"]))
            small_text = "{} ({})".format(small["name"], money(small["amount"]))
            avg = money(total / n)
        else:
            big_text = small_text = "—"
            avg = money(0)
        budget_text = money(self.budget) if self.budget else "не задан"
        self.summary.set(f"Записей: {n}\nОбщая сумма: {money(total)}\nСредняя сумма: {avg}\n"
                         f"Самый крупный: {big_text}\nСамый маленький: {small_text}\nБюджет: {budget_text}")
        if self.budget:
            rest = self.budget - total
            self.rest_label.configure(text=f"Остаток: {money(rest)}", fg="red" if rest < 0 else "green")
        else:
            self.rest_label.configure(text="Остаток: —", fg="black")

    def show_categories(self):
        win = tk.Toplevel(self.root)
        win.title("Статистика по категориям")
        win.geometry("480x380")
        total = self.total()
        tree = ttk.Treeview(win, columns=("cat", "sum", "pct", "n"), show="headings")
        for k, t, w in (("cat", "Категория", 170), ("sum", "Сумма", 120), ("pct", "Процент", 80), ("n", "Записей", 70)):
            tree.heading(k, text=t)
            tree.column(k, width=w)
        tree.pack(fill="both", expand=True, padx=6, pady=6)
        for c in CATEGORIES:
            items = [e for e in self.expenses if e["category"] == c]
            s = sum(e["amount"] for e in items)
            tree.insert("", "end", values=(c, money(s), f"{s / total * 100:.1f}%" if total else "0%", len(items)))
        ttk.Label(win, text=f"Всего: {money(total)}", font=("Segoe UI", 10, "bold")).pack(pady=4)


if __name__ == "__main__":
    root = tk.Tk()
    ExpenseApp(root)
    root.mainloop()
