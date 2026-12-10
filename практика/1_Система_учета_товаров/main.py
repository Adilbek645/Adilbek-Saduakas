"""Практическое задание «Система учёта товаров» (Tkinter)."""
import csv
import os
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, filedialog

BASE = os.path.dirname(os.path.abspath(__file__))
PRODUCTS_FILE = os.path.join(BASE, "products.csv")
JOURNAL_FILE = os.path.join(BASE, "journal.csv")

CATEGORIES = ["Продукты", "Бытовая техника", "Канцелярские товары", "Одежда",
              "Строительные материалы", "Другие товары"]
UNITS = ["шт", "кг", "л", "м", "упак", "компл"]
DATE_FMT = "%d.%m.%Y"
FIELDS = ["sku", "name", "category", "maker", "price", "qty", "unit", "date", "min_qty"]
JOURNAL_FIELDS = ["date", "sku", "name", "operation", "qty", "rest"]


def now_str():
    return datetime.now().strftime("%d.%m.%Y %H:%M")


def make_tree(parent, columns, widths):
    """Treeview с вертикальной и горизонтальной прокруткой."""
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings")
    for (key, title), w in zip(columns, widths):
        tree.heading(key, text=title)
        tree.column(key, width=w, minwidth=50, anchor="w")
    vs = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    hs = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vs.grid(row=0, column=1, sticky="ns")
    hs.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return frame, tree


class InventoryApp:
    def __init__(self, root):
        self.root = root
        root.title("Система учёта товаров")
        root.geometry("1100x720")
        root.minsize(900, 650)

        self.products = []   # список словарей
        self.journal = []
        self.editing_sku = None

        self.build_ui()
        self.load_data()
        self.refresh()
        low = self.low_stock()
        if low:
            messagebox.showwarning("Низкий остаток",
                                   f"Товаров ниже минимального остатка: {len(low)}.\n"
                                   "Они выделены красным в таблице.")

    # ------------------------------------------------------------------ UI
    def build_ui(self):
        top = ttk.Frame(self.root, padding=6)
        top.pack(fill="both", expand=True)
        top.columnconfigure(1, weight=1)
        top.rowconfigure(1, weight=1)

        # --- форма товара
        form = ttk.LabelFrame(top, text="Данные о товаре", padding=6)
        form.grid(row=0, column=0, rowspan=2, sticky="nsw", padx=(0, 6))
        self.v = {k: tk.StringVar() for k in FIELDS}
        rows = [("Артикул", "sku", "entry"), ("Название", "name", "entry"),
                ("Категория", "category", CATEGORIES), ("Производитель", "maker", "entry"),
                ("Цена, ₸", "price", "entry"), ("Количество", "qty", "entry"),
                ("Ед. измерения", "unit", UNITS), ("Дата поступления\n(ДД.ММ.ГГГГ)", "date", "entry"),
                ("Мин. остаток", "min_qty", "entry")]
        self.sku_entry = None
        for i, (label, key, kind) in enumerate(rows):
            ttk.Label(form, text=label).grid(row=i, column=0, sticky="w", pady=2)
            if kind == "entry":
                w = ttk.Entry(form, textvariable=self.v[key], width=24)
            else:
                w = ttk.Combobox(form, textvariable=self.v[key], values=kind, state="readonly", width=22)
            w.grid(row=i, column=1, pady=2)
            if key == "sku":
                self.sku_entry = w
        self.v["date"].set(datetime.now().strftime(DATE_FMT))

        btns = ttk.Frame(form)
        btns.grid(row=len(rows), column=0, columnspan=2, pady=6, sticky="ew")
        self.add_btn = ttk.Button(btns, text="Добавить товар", command=self.add_product)
        self.add_btn.pack(fill="x", pady=1)
        ttk.Button(btns, text="Изменить товар", command=self.start_edit).pack(fill="x", pady=1)
        self.save_btn = ttk.Button(btns, text="Сохранить изменения", command=self.save_edit, state="disabled")
        self.save_btn.pack(fill="x", pady=1)
        ttk.Button(btns, text="Удалить товар", command=self.delete_product).pack(fill="x", pady=1)
        ttk.Button(btns, text="Очистить форму", command=self.clear_form).pack(fill="x", pady=1)

        # --- операции склада
        ops = ttk.LabelFrame(form, text="Складские операции", padding=6)
        ops.grid(row=len(rows) + 1, column=0, columnspan=2, sticky="ew")
        ttk.Label(ops, text="Количество:").grid(row=0, column=0, sticky="w")
        self.op_qty = tk.StringVar()
        ttk.Entry(ops, textvariable=self.op_qty, width=10).grid(row=0, column=1, sticky="w")
        ttk.Button(ops, text="Приход", command=lambda: self.stock_op(True)).grid(row=1, column=0, sticky="ew", pady=2)
        ttk.Button(ops, text="Расход", command=lambda: self.stock_op(False)).grid(row=1, column=1, sticky="ew", pady=2)
        ttk.Button(ops, text="Подробности", command=self.show_details).grid(row=2, column=0, sticky="ew")
        ttk.Button(ops, text="Отчёт", command=self.show_report).grid(row=2, column=1, sticky="ew")
        ttk.Button(ops, text="Список для закупки", command=self.purchase_list).grid(row=3, column=0, columnspan=2, sticky="ew", pady=2)

        # --- поиск, фильтры, сортировка
        search = ttk.LabelFrame(top, text="Поиск, фильтрация и сортировка", padding=6)
        search.grid(row=0, column=1, sticky="ew")
        self.search_var = tk.StringVar()
        self.search_by = tk.StringVar(value="Название")
        self.filter_cat = tk.StringVar(value="Все")
        self.filter_avail = tk.StringVar(value="Все")
        self.sort_by = tk.StringVar(value="Без сортировки")
        self.sort_desc = tk.BooleanVar()
        ttk.Label(search, text="Найти:").grid(row=0, column=0)
        e = ttk.Entry(search, textvariable=self.search_var, width=20)
        e.grid(row=0, column=1, padx=2)
        ttk.Combobox(search, textvariable=self.search_by, values=["Артикул", "Название", "Производитель"],
                     state="readonly", width=13).grid(row=0, column=2, padx=2)
        ttk.Button(search, text="Найти", command=self.refresh).grid(row=0, column=3, padx=2)
        ttk.Button(search, text="Показать все товары", command=self.show_all).grid(row=0, column=4, padx=2)
        self.search_var.trace_add("write", lambda *a: self.refresh())  # поиск во время ввода

        ttk.Label(search, text="Категория:").grid(row=1, column=0, pady=4)
        ttk.Combobox(search, textvariable=self.filter_cat, values=["Все"] + CATEGORIES,
                     state="readonly", width=18).grid(row=1, column=1)
        ttk.Combobox(search, textvariable=self.filter_avail,
                     values=["Все", "В наличии", "Нет в наличии", "Ниже минимума"],
                     state="readonly", width=13).grid(row=1, column=2)
        ttk.Combobox(search, textvariable=self.sort_by,
                     values=["Без сортировки", "Название", "Цена", "Количество"],
                     state="readonly", width=14).grid(row=1, column=3)
        ttk.Checkbutton(search, text="по убыванию", variable=self.sort_desc,
                        command=self.refresh).grid(row=1, column=4)
        for var in (self.filter_cat, self.filter_avail, self.sort_by, self.search_by):
            var.trace_add("write", lambda *a: self.refresh())

        # --- таблицы
        nb = ttk.Notebook(top)
        nb.grid(row=1, column=1, sticky="nsew", pady=(6, 0))
        cols = [("sku", "Артикул"), ("name", "Название"), ("category", "Категория"),
                ("maker", "Производитель"), ("price", "Цена"), ("qty", "Количество"),
                ("unit", "Ед."), ("min_qty", "Мин."), ("total", "Стоимость")]
        f, self.tree = make_tree(nb, cols, [80, 160, 130, 120, 80, 85, 50, 50, 100])
        self.tree.tag_configure("low", foreground="white", background="#d9534f")
        self.tree.bind("<Double-1>", lambda e: self.show_details())
        nb.add(f, text="Товары")
        jcols = [("date", "Дата"), ("sku", "Артикул"), ("name", "Название"),
                 ("operation", "Операция"), ("qty", "Количество"), ("rest", "Остаток")]
        jf, self.jtree = make_tree(nb, jcols, [130, 90, 180, 110, 90, 90])
        nb.add(jf, text="Журнал операций")

        # --- итоги
        self.summary = tk.StringVar()
        ttk.Label(top, textvariable=self.summary, font=("Segoe UI", 10, "bold"),
                  padding=4).grid(row=2, column=0, columnspan=2, sticky="w")

    # ------------------------------------------------------------- данные
    def load_data(self):
        self.products, self.journal = [], []
        try:
            if os.path.exists(PRODUCTS_FILE):
                with open(PRODUCTS_FILE, encoding="utf-8-sig", newline="") as fh:
                    for row in csv.DictReader(fh):
                        try:
                            row["price"] = float(row["price"])
                            row["qty"] = float(row["qty"])
                            row["min_qty"] = float(row.get("min_qty") or 0)
                            self.products.append({k: row.get(k, "") for k in FIELDS})
                        except (ValueError, KeyError, TypeError):
                            continue  # повреждённая строка пропускается
            if os.path.exists(JOURNAL_FILE):
                with open(JOURNAL_FILE, encoding="utf-8-sig", newline="") as fh:
                    self.journal = [{k: r.get(k, "") for k in JOURNAL_FIELDS} for r in csv.DictReader(fh)]
        except (OSError, csv.Error) as err:
            messagebox.showerror("Ошибка загрузки", f"Не удалось прочитать данные:\n{err}")

    def save_data(self):
        try:
            with open(PRODUCTS_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=FIELDS)
                w.writeheader()
                w.writerows(self.products)
            with open(JOURNAL_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=JOURNAL_FIELDS)
                w.writeheader()
                w.writerows(self.journal)
        except OSError as err:
            messagebox.showerror("Ошибка сохранения", f"Не удалось сохранить данные:\n{err}")

    def log(self, p, operation, qty):
        self.journal.append({"date": now_str(), "sku": p["sku"], "name": p["name"],
                             "operation": operation, "qty": fmt(qty), "rest": fmt(p["qty"])})

    # ---------------------------------------------------------- проверки
    def read_form(self, check_sku=True):
        d = {k: self.v[k].get().strip() for k in FIELDS}
        if not all(d[k] for k in ("sku", "name", "category", "maker", "price", "qty", "date")):
            raise ValueError("Заполните все поля: артикул, название, категорию, производителя, цену, количество и дату.")
        if d["category"] not in CATEGORIES:
            raise ValueError("Выберите категорию из списка.")
        if not d["unit"]:
            raise ValueError("Выберите единицу измерения.")
        try:
            d["price"] = float(d["price"].replace(",", "."))
            d["qty"] = float(d["qty"].replace(",", "."))
            d["min_qty"] = float(d["min_qty"].replace(",", ".") or 0)
        except ValueError:
            raise ValueError("Цена, количество и минимальный остаток должны быть числами.")
        if d["price"] <= 0 or d["qty"] <= 0:
            raise ValueError("Цена и количество должны быть положительными числами.")
        if d["min_qty"] < 0:
            raise ValueError("Минимальный остаток не может быть отрицательным.")
        try:
            datetime.strptime(d["date"], DATE_FMT)
        except ValueError:
            raise ValueError("Дата должна быть в формате ДД.ММ.ГГГГ.")
        if check_sku and self.find(d["sku"]):
            raise ValueError(f"Товар с артикулом «{d['sku']}» уже существует.")
        return d

    def find(self, sku):
        return next((p for p in self.products if p["sku"] == sku), None)

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Сначала выберите товар в таблице.")
            return None
        return self.find(sel[0])

    # ---------------------------------------------------------- действия
    def add_product(self):
        try:
            d = self.read_form()
        except ValueError as err:
            messagebox.showerror("Ошибка ввода", str(err))
            return
        self.products.append(d)
        self.log(d, "Добавление", d["qty"])
        self.save_data()
        self.refresh()
        messagebox.showinfo("Готово", f"Товар «{d['name']}» добавлен.\nСтоимость позиции: {fmt(d['price'] * d['qty'])} ₸")
        self.clear_form()

    def start_edit(self):
        p = self.selected()
        if not p:
            return
        for k in FIELDS:
            self.v[k].set(fmt(p[k]) if isinstance(p[k], float) else p[k])
        self.editing_sku = p["sku"]
        self.sku_entry.configure(state="disabled")  # артикул не меняется
        self.save_btn.configure(state="normal")
        self.add_btn.configure(state="disabled")

    def save_edit(self):
        p = self.find(self.editing_sku)
        if not p:
            self.clear_form()
            return
        try:
            d = self.read_form(check_sku=False)
        except ValueError as err:
            messagebox.showerror("Ошибка ввода", str(err))
            return
        d["sku"] = p["sku"]
        p.update(d)
        self.log(p, "Изменение", p["qty"])
        self.save_data()
        self.refresh()
        messagebox.showinfo("Готово", "Изменения сохранены, стоимость пересчитана.")
        self.clear_form()

    def delete_product(self):
        p = self.selected()
        if not p:
            return
        if messagebox.askyesno("Подтверждение", f"Удалить товар «{p['name']}»?"):
            self.products.remove(p)
            self.log(p, "Удаление", p["qty"])
            self.save_data()
            self.refresh()
            self.clear_form()

    def stock_op(self, incoming):
        p = self.selected()
        if not p:
            return
        try:
            q = float(self.op_qty.get().replace(",", "."))
            if q <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Количество операции должно быть положительным числом.")
            return
        if incoming:
            p["qty"] += q
            self.log(p, "Поступление", q)
        else:
            if q > p["qty"]:
                messagebox.showerror("Ошибка", f"Недостаточно товара. Остаток: {fmt(p['qty'])} {p['unit']}.")
                return
            p["qty"] -= q
            self.log(p, "Расход", q)
            if p["qty"] < p["min_qty"]:
                messagebox.showwarning("Низкий остаток", f"Остаток «{p['name']}» ниже минимального!")
        self.op_qty.set("")
        self.save_data()
        self.refresh()

    def clear_form(self):
        for k in FIELDS:
            self.v[k].set("")
        self.v["date"].set(datetime.now().strftime(DATE_FMT))
        self.editing_sku = None
        self.sku_entry.configure(state="normal")
        self.save_btn.configure(state="disabled")
        self.add_btn.configure(state="normal")

    def show_all(self):
        self.search_var.set("")
        self.filter_cat.set("Все")
        self.filter_avail.set("Все")
        self.sort_by.set("Без сортировки")
        self.refresh()

    def low_stock(self):
        return [p for p in self.products if p["qty"] < p["min_qty"] or p["qty"] == 0]

    # ------------------------------------------------------- отображение
    def refresh(self):
        text = self.search_var.get().strip().lower()
        key = {"Артикул": "sku", "Название": "name", "Производитель": "maker"}[self.search_by.get()]
        items = [p for p in self.products if text in str(p[key]).lower()]
        if self.filter_cat.get() != "Все":
            items = [p for p in items if p["category"] == self.filter_cat.get()]
        av = self.filter_avail.get()
        if av == "В наличии":
            items = [p for p in items if p["qty"] > 0]
        elif av == "Нет в наличии":
            items = [p for p in items if p["qty"] == 0]
        elif av == "Ниже минимума":
            items = [p for p in items if p["qty"] < p["min_qty"]]
        sort_key = {"Название": lambda p: p["name"].lower(), "Цена": lambda p: p["price"],
                    "Количество": lambda p: p["qty"]}.get(self.sort_by.get())
        if sort_key:
            items.sort(key=sort_key, reverse=self.sort_desc.get())

        self.tree.delete(*self.tree.get_children())
        for p in items:
            tag = ("low",) if p["qty"] < p["min_qty"] or p["qty"] == 0 else ()
            self.tree.insert("", "end", iid=p["sku"], tags=tag, values=(
                p["sku"], p["name"], p["category"], p["maker"], fmt(p["price"]), fmt(p["qty"]),
                p["unit"], fmt(p["min_qty"]), fmt(p["price"] * p["qty"])))
        self.jtree.delete(*self.jtree.get_children())
        for j in reversed(self.journal):
            self.jtree.insert("", "end", values=[j[k] for k in JOURNAL_FIELDS])

        units = sum(p["qty"] for p in self.products)
        total = sum(p["qty"] * p["price"] for p in self.products)
        self.summary.set(f"Наименований: {len(self.products)}    Всего единиц: {fmt(units)}    "
                         f"Общая стоимость: {fmt(total)} ₸    Ниже минимума: {len(self.low_stock())}    "
                         f"Показано: {len(items)}")

    def show_details(self):
        p = self.selected()
        if not p:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Подробности: {p['name']}")
        win.geometry("520x420")
        info = (f"Артикул: {p['sku']}\nНазвание: {p['name']}\nКатегория: {p['category']}\n"
                f"Производитель: {p['maker']}\nЦена: {fmt(p['price'])} ₸ за {p['unit']}\n"
                f"Остаток: {fmt(p['qty'])} {p['unit']}\nМинимальный запас: {fmt(p['min_qty'])} {p['unit']}\n"
                f"Стоимость остатка: {fmt(p['price'] * p['qty'])} ₸\nДата поступления: {p['date']}\n"
                f"Состояние: {'НИЖЕ МИНИМУМА' if p['qty'] < p['min_qty'] else 'в норме'}")
        ttk.Label(win, text=info, justify="left", padding=10).pack(anchor="w")
        lf = ttk.LabelFrame(win, text="Последние операции", padding=4)
        lf.pack(fill="both", expand=True, padx=8, pady=8)
        f, t = make_tree(lf, [("date", "Дата"), ("operation", "Операция"), ("qty", "Кол-во"), ("rest", "Остаток")],
                         [140, 120, 80, 80])
        f.pack(fill="both", expand=True)
        for j in [j for j in self.journal if j["sku"] == p["sku"]][-10:][::-1]:
            t.insert("", "end", values=(j["date"], j["operation"], j["qty"], j["rest"]))

    def report_text(self):
        low = [p for p in self.products if 0 < p["qty"] < p["min_qty"]]
        absent = [p for p in self.products if p["qty"] == 0]
        lines = ["ОТЧЁТ ПО СКЛАДУ", f"Дата формирования: {now_str()}", "",
                 f"Количество наименований: {len(self.products)}",
                 f"Количество единиц: {fmt(sum(p['qty'] for p in self.products))}",
                 f"Общая стоимость: {fmt(sum(p['qty'] * p['price'] for p in self.products))} ₸", "",
                 "Товары с низким остатком:"]
        lines += [f"  {p['sku']} {p['name']}: {fmt(p['qty'])} из мин. {fmt(p['min_qty'])} {p['unit']}" for p in low] or ["  нет"]
        lines += ["", "Отсутствующие товары:"]
        lines += [f"  {p['sku']} {p['name']}" for p in absent] or ["  нет"]
        return "\n".join(lines)

    def show_report(self):
        win = tk.Toplevel(self.root)
        win.title("Отчёт")
        win.geometry("560x460")
        txt = tk.Text(win, wrap="word", font=("Consolas", 10))
        txt.pack(fill="both", expand=True, padx=6, pady=6)
        report = self.report_text()
        txt.insert("1.0", report)

        def save():
            path = filedialog.asksaveasfilename(defaultextension=".txt", initialfile="report.txt",
                                                filetypes=[("Текст", "*.txt")])
            if path:
                try:
                    with open(path, "w", encoding="utf-8") as fh:
                        fh.write(report)
                    messagebox.showinfo("Готово", "Отчёт сохранён.", parent=win)
                except OSError as err:
                    messagebox.showerror("Ошибка", str(err), parent=win)
        ttk.Button(win, text="Сохранить в файл", command=save).pack(pady=4)

    def purchase_list(self):
        low = self.low_stock()
        if not low:
            messagebox.showinfo("Закупка", "Все товары в достаточном количестве.")
            return
        lines = [f"{p['sku']} {p['name']}: заказать {fmt(max(p['min_qty'] - p['qty'], 1))} {p['unit']}" for p in low]
        messagebox.showwarning("Список для закупки", "\n".join(lines))


def fmt(x):
    if isinstance(x, float):
        return str(int(x)) if x == int(x) else f"{x:.2f}"
    return str(x)


if __name__ == "__main__":
    root = tk.Tk()
    InventoryApp(root)
    root.mainloop()
