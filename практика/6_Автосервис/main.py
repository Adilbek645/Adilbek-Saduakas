"""Практическое задание «Система управления автосервисом» (Tkinter)."""
import csv
import os
import re
import shutil
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk, messagebox

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE, "data")
BACKUP_DIR = os.path.join(BASE, "backups")
DATE_FMT = "%d.%m.%Y"
DT_FMT = "%d.%m.%Y %H:%M"

FILES = {
    "clients": ("clients.csv", ["id", "name", "phone", "email", "address", "note"]),
    "cars": ("cars.csv", ["plate", "brand", "model", "year", "color", "vin", "mileage", "owner_id"]),
    "orders": ("orders.csv", ["number", "date", "client_id", "client_name", "plate", "car", "reason",
                              "master", "deadline", "status", "discount", "services_total",
                              "parts_total", "total", "closed"]),
    "services": ("services.csv", ["number", "service", "qty", "price"]),
    "parts": ("parts.csv", ["number", "name", "article", "qty", "price"]),
    "history": ("status_history.csv", ["number", "datetime", "status"]),
}
NUMERIC = {"clients": ["id"], "cars": ["year", "mileage"], "orders": ["discount", "services_total",
           "parts_total", "total"], "services": ["qty", "price"], "parts": ["qty", "price"], "history": []}

BRANDS = ["Toyota", "Hyundai", "Kia", "Chevrolet", "Lada", "Volkswagen", "Nissan", "Mercedes-Benz",
          "BMW", "Audi", "Lexus", "Mitsubishi", "Skoda", "Renault", "Honda", "Mazda", "Другая"]
SERVICES = {"Диагностика": 8000, "Замена масла": 6000, "Ремонт двигателя": 120000,
            "Ремонт подвески": 35000, "Ремонт тормозов": 20000, "Шиномонтаж": 10000,
            "Кузовные работы": 50000, "Электрические работы": 15000}
MASTERS = ["Иванов А.", "Ахметов Б.", "Сериков Д.", "Ким В.", "Петров С."]
STATUSES = ["Принят", "Диагностика", "Выполняется", "Ожидает запчасти", "Готов", "Выдан клиенту", "Отменён"]
CLOSED = ("Выдан клиенту", "Отменён")


def parse_date(s):
    return datetime.strptime(s.strip(), DATE_FMT).date()


def money(x):
    return f"{float(x):,.0f}".replace(",", " ") + " ₸"


def to_num(s, kind=float):
    return kind(str(s).replace(",", ".").replace(" ", ""))


def make_tree(parent, cols, widths, height=8):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=[c[0] for c in cols], show="headings", height=height)
    for (k, t), w in zip(cols, widths):
        tree.heading(k, text=t)
        tree.column(k, width=w, minwidth=40)
    vs = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    hs = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vs.grid(row=0, column=1, sticky="ns")
    hs.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return frame, tree


def form_rows(parent, rows, vars_, width=28):
    """rows: (подпись, ключ, список значений или None, readonly)."""
    widgets = {}
    for i, (label, key, values, ro) in enumerate(rows):
        ttk.Label(parent, text=label).grid(row=i, column=0, sticky="w", pady=1, padx=(0, 4))
        if values is not None:
            w = ttk.Combobox(parent, textvariable=vars_[key], values=values, width=width - 2,
                             state="readonly" if ro else "normal")
        else:
            w = ttk.Entry(parent, textvariable=vars_[key], width=width)
        w.grid(row=i, column=1, pady=1, sticky="w")
        widgets[key] = w
    return widgets


class AutoServiceApp:
    def __init__(self, root):
        self.root = root
        root.title("Система управления автосервисом")
        root.geometry("1200x780")
        root.minsize(1000, 700)
        self.db = {k: [] for k in FILES}
        self.edit_client_id = None
        self.edit_car_plate = None
        self.edit_order = None
        self.cur_services, self.cur_parts = [], []
        self.load_data()
        self.build_ui()
        self.refresh_all()
        self.check_overdue(silent_if_none=True)

    # ============================================================ данные
    def load_data(self):
        os.makedirs(DATA_DIR, exist_ok=True)
        bad = 0
        for key, (fname, fields) in FILES.items():
            path = os.path.join(DATA_DIR, fname)
            if not os.path.exists(path):
                continue
            try:
                with open(path, encoding="utf-8-sig", newline="") as fh:
                    for r in csv.DictReader(fh):
                        try:
                            row = {f: (r.get(f) or "").strip() for f in fields}
                            for f in NUMERIC[key]:
                                to_num(row[f])
                            if key == "orders":
                                parse_date(row["date"])
                                parse_date(row["deadline"])
                            self.db[key].append(row)
                        except (ValueError, AttributeError):
                            bad += 1
            except (OSError, csv.Error, UnicodeDecodeError) as err:
                messagebox.showerror("Ошибка загрузки", f"Файл {fname} повреждён или недоступен:\n{err}")
        if bad:
            messagebox.showwarning("Повреждённые данные", f"Пропущено повреждённых строк: {bad}")

    def save_data(self):
        try:
            os.makedirs(DATA_DIR, exist_ok=True)
            for key, (fname, fields) in FILES.items():
                path = os.path.join(DATA_DIR, fname)
                with open(path + ".tmp", "w", encoding="utf-8-sig", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=fields)
                    w.writeheader()
                    w.writerows(self.db[key])
                os.replace(path + ".tmp", path)
        except OSError as err:
            messagebox.showerror("Ошибка записи", f"Не удалось сохранить данные:\n{err}")

    def make_backup(self):
        self.save_data()
        try:
            dst = os.path.join(BACKUP_DIR, f"backup_{datetime.now():%Y%m%d_%H%M%S}")
            shutil.copytree(DATA_DIR, dst)
            messagebox.showinfo("Резервная копия", f"Копия создана:\n{dst}")
        except OSError as err:
            messagebox.showerror("Ошибка", f"Не удалось создать копию:\n{err}")

    # ============================================================ UI
    def build_ui(self):
        top = ttk.Frame(self.root, padding=(6, 6, 6, 0))
        top.pack(fill="x")
        ttk.Label(top, text="Автосервис", font=("Segoe UI", 14, "bold")).pack(side="left")
        ttk.Button(top, text="Резервная копия", command=self.make_backup).pack(side="right")
        ttk.Button(top, text="Проверить сроки", command=self.check_overdue).pack(side="right", padx=4)
        self.nb = ttk.Notebook(self.root)
        self.nb.pack(fill="both", expand=True, padx=6, pady=6)
        self.build_clients()
        self.build_cars()
        self.build_order()
        self.build_orders()
        self.build_stats()
        self.nb.bind("<<NotebookTabChanged>>", lambda e: self.refresh_stats())

    # ---------------------------------------------------------- клиенты
    def build_clients(self):
        tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(tab, text="Клиенты")
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)
        form = ttk.LabelFrame(tab, text="Регистрация клиента", padding=6)
        form.grid(row=0, column=0, sticky="nw", padx=(0, 6))
        self.clv = {k: tk.StringVar() for k in ("name", "phone", "email", "address", "note")}
        form_rows(form, [("Ф.И.О.", "name", None, 0), ("Телефон", "phone", None, 0),
                         ("Эл. почта", "email", None, 0), ("Адрес", "address", None, 0),
                         ("Примечание", "note", None, 0)], self.clv)
        bf = ttk.Frame(form)
        bf.grid(row=5, column=0, columnspan=2, sticky="ew", pady=6)
        self.cl_add = ttk.Button(bf, text="Создать клиента", command=self.add_client)
        self.cl_add.pack(fill="x")
        self.cl_save = ttk.Button(bf, text="Сохранить изменения", command=self.save_client, state="disabled")
        self.cl_save.pack(fill="x")
        ttk.Button(bf, text="Изменить выбранного", command=self.edit_client).pack(fill="x")
        ttk.Button(bf, text="Удалить выбранного", command=self.delete_client).pack(fill="x")
        ttk.Button(bf, text="Очистить форму", command=self.clear_client).pack(fill="x")
        lf = ttk.LabelFrame(tab, text="Клиенты", padding=6)
        lf.grid(row=0, column=1, sticky="nsew")
        f, self.cl_tree = make_tree(lf, [("id", "№"), ("name", "Ф.И.О."), ("phone", "Телефон"),
                                         ("email", "Почта"), ("cars", "Автомобилей")], [50, 250, 140, 200, 100], 20)
        f.pack(fill="both", expand=True)
        self.cl_tree.bind("<Double-1>", lambda e: self.edit_client())

    # -------------------------------------------------------- автомобили
    def build_cars(self):
        tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(tab, text="Автомобили")
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(0, weight=1)
        form = ttk.LabelFrame(tab, text="Регистрация автомобиля", padding=6)
        form.grid(row=0, column=0, sticky="nw", padx=(0, 6))
        self.cav = {k: tk.StringVar() for k in ("plate", "brand", "model", "year", "color", "vin", "mileage", "owner")}
        w = form_rows(form, [("Госномер", "plate", None, 0), ("Марка", "brand", BRANDS, 1),
                             ("Модель", "model", None, 0), ("Год", "year", None, 0), ("Цвет", "color", None, 0),
                             ("VIN-код (17)", "vin", None, 0), ("Пробег, км", "mileage", None, 0),
                             ("Владелец", "owner", [], 1)], self.cav)
        self.owner_cb, self.plate_entry = w["owner"], w["plate"]
        bf = ttk.Frame(form)
        bf.grid(row=8, column=0, columnspan=2, sticky="ew", pady=6)
        self.car_add = ttk.Button(bf, text="Создать автомобиль", command=self.add_car)
        self.car_add.pack(fill="x")
        self.car_save = ttk.Button(bf, text="Сохранить изменения", command=self.save_car, state="disabled")
        self.car_save.pack(fill="x")
        ttk.Button(bf, text="Изменить выбранный", command=self.edit_car).pack(fill="x")
        ttk.Button(bf, text="Удалить выбранный", command=self.delete_car).pack(fill="x")
        ttk.Button(bf, text="Очистить форму", command=self.clear_car).pack(fill="x")
        lf = ttk.LabelFrame(tab, text="Автомобили", padding=6)
        lf.grid(row=0, column=1, sticky="nsew")
        f, self.car_tree = make_tree(lf, [("plate", "Госномер"), ("brand", "Марка"), ("model", "Модель"),
                                          ("year", "Год"), ("mileage", "Пробег"), ("owner", "Владелец"),
                                          ("vin", "VIN")], [90, 110, 110, 60, 90, 200, 170], 20)
        f.pack(fill="both", expand=True)
        self.car_tree.bind("<Double-1>", lambda e: self.edit_car())

    # -------------------------------------------------------------- заказ
    def build_order(self):
        tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(tab, text="Заказ")
        tab.columnconfigure(1, weight=1)
        form = ttk.LabelFrame(tab, text="Форма заказа", padding=6)
        form.grid(row=0, column=0, rowspan=2, sticky="nw", padx=(0, 6))
        self.ov = {k: tk.StringVar() for k in ("number", "client", "car", "date", "reason", "master",
                                               "deadline", "status", "discount")}
        ttk.Label(form, text="Номер заказа").grid(row=0, column=0, sticky="w")
        ttk.Label(form, textvariable=self.ov["number"], font=("Segoe UI", 10, "bold")).grid(row=0, column=1, sticky="w")
        frm = ttk.Frame(form)
        frm.grid(row=1, column=0, columnspan=2)
        w = form_rows(frm, [("Клиент", "client", [], 1), ("Автомобиль", "car", [], 1),
                            ("Дата (ДД.ММ.ГГГГ)", "date", None, 0), ("Причина обращения", "reason", None, 0),
                            ("Мастер", "master", MASTERS, 1), ("Срок (ДД.ММ.ГГГГ)", "deadline", None, 0),
                            ("Статус", "status", STATUSES, 1), ("Скидка, %", "discount", None, 0)], self.ov)
        self.order_client_cb, self.order_car_cb = w["client"], w["car"]
        self.order_client_cb.bind("<<ComboboxSelected>>", lambda e: self.update_order_cars())
        self.ov["discount"].trace_add("write", lambda *a: self.update_totals())
        self.totals_var = tk.StringVar()
        ttk.Label(form, textvariable=self.totals_var, justify="left",
                  font=("Segoe UI", 10)).grid(row=2, column=0, columnspan=2, sticky="w", pady=6)
        bf = ttk.Frame(form)
        bf.grid(row=3, column=0, columnspan=2, sticky="ew")
        self.order_btn = ttk.Button(bf, text="Оформить заказ", command=self.submit_order)
        self.order_btn.pack(fill="x")
        ttk.Button(bf, text="Очистить форму", command=self.clear_order).pack(fill="x")

        # услуги
        sf = ttk.LabelFrame(tab, text="Услуги", padding=6)
        sf.grid(row=0, column=1, sticky="nsew")
        self.sv_name, self.sv_qty, self.sv_price = tk.StringVar(), tk.StringVar(value="1"), tk.StringVar()
        bar = ttk.Frame(sf)
        bar.pack(fill="x")
        cb = ttk.Combobox(bar, textvariable=self.sv_name, values=list(SERVICES), state="readonly", width=22)
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", lambda e: self.sv_price.set(str(SERVICES[self.sv_name.get()])))
        ttk.Label(bar, text="Кол-во").pack(side="left", padx=(6, 1))
        ttk.Entry(bar, textvariable=self.sv_qty, width=5).pack(side="left")
        ttk.Label(bar, text="Цена").pack(side="left", padx=(6, 1))
        ttk.Entry(bar, textvariable=self.sv_price, width=10).pack(side="left")
        ttk.Button(bar, text="Добавить услугу", command=self.add_service).pack(side="left", padx=4)
        ttk.Button(bar, text="Удалить", command=lambda: self.remove_line(self.sv_tree, self.cur_services)).pack(side="left")
        f, self.sv_tree = make_tree(sf, [("service", "Услуга"), ("qty", "Количество"), ("price", "Цена"),
                                         ("cost", "Стоимость")], [220, 90, 110, 120], 6)
        f.pack(fill="both", expand=True, pady=4)

        # запчасти
        pf = ttk.LabelFrame(tab, text="Запчасти", padding=6)
        pf.grid(row=1, column=1, sticky="nsew", pady=(6, 0))
        tab.rowconfigure(1, weight=1)
        self.pt = {k: tk.StringVar() for k in ("name", "article", "qty", "price")}
        self.pt["qty"].set("1")
        bar = ttk.Frame(pf)
        bar.pack(fill="x")
        for label, k, wd in (("Название", "name", 18), ("Артикул", "article", 11), ("Кол-во", "qty", 5),
                             ("Цена за ед.", "price", 9)):
            ttk.Label(bar, text=label).pack(side="left", padx=(4, 1))
            ttk.Entry(bar, textvariable=self.pt[k], width=wd).pack(side="left")
        ttk.Button(bar, text="Добавить", command=self.add_part).pack(side="left", padx=4)
        ttk.Button(bar, text="Удалить", command=lambda: self.remove_line(self.pt_tree, self.cur_parts)).pack(side="left")
        f, self.pt_tree = make_tree(pf, [("name", "Название"), ("article", "Артикул"), ("qty", "Количество"),
                                         ("price", "Цена за ед."), ("cost", "Итого")], [200, 110, 90, 110, 120], 6)
        f.pack(fill="both", expand=True, pady=4)

    # ------------------------------------------------------ список заказов
    def build_orders(self):
        tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(tab, text="Список заказов")
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(2, weight=1)
        sf = ttk.LabelFrame(tab, text="Поиск, фильтрация, сортировка", padding=6)
        sf.grid(row=0, column=0, sticky="ew")
        self.q = tk.StringVar()
        self.f = {k: tk.StringVar(value="Все") for k in ("status", "master", "brand")}
        self.f_from, self.f_to, self.f_min, self.f_max = (tk.StringVar() for _ in range(4))
        self.sort_var, self.desc = tk.StringVar(value="Номер"), tk.BooleanVar()
        r1 = ttk.Frame(sf)
        r1.pack(fill="x")
        ttk.Label(r1, text="Поиск (заказ, клиент, телефон, госномер, VIN):").pack(side="left")
        ttk.Entry(r1, textvariable=self.q, width=26).pack(side="left", padx=3)
        ttk.Label(r1, text="Сортировка:").pack(side="left", padx=(10, 1))
        ttk.Combobox(r1, textvariable=self.sort_var, values=["Номер", "Дата", "Срок", "Стоимость", "Статус"],
                     state="readonly", width=10).pack(side="left")
        ttk.Checkbutton(r1, text="убыв.", variable=self.desc, command=self.refresh_orders).pack(side="left", padx=3)
        r2 = ttk.Frame(sf)
        r2.pack(fill="x", pady=(4, 0))
        for label, var, vals, wd in (("Статус:", self.f["status"], ["Все"] + STATUSES, 15),
                                     ("Мастер:", self.f["master"], ["Все"] + MASTERS, 11),
                                     ("Марка:", self.f["brand"], ["Все"] + BRANDS, 12)):
            ttk.Label(r2, text=label).pack(side="left", padx=(4, 1))
            ttk.Combobox(r2, textvariable=var, values=vals, state="readonly", width=wd).pack(side="left")
        for label, var, wd in (("Дата с:", self.f_from, 10), ("по:", self.f_to, 10),
                               ("Сумма от:", self.f_min, 8), ("до:", self.f_max, 8)):
            ttk.Label(r2, text=label).pack(side="left", padx=(4, 1))
            ttk.Entry(r2, textvariable=var, width=wd).pack(side="left")
        ttk.Button(r2, text="Применить", command=self.refresh_orders).pack(side="left", padx=4)
        ttk.Button(r2, text="Сброс", command=self.reset_filters).pack(side="left")
        for v in [self.q, self.sort_var] + list(self.f.values()):
            v.trace_add("write", lambda *a: self.refresh_orders())

        ab = ttk.Frame(tab)
        ab.grid(row=1, column=0, sticky="ew", pady=4)
        ttk.Button(ab, text="Просмотр заказа", command=self.view_order).pack(side="left", padx=2)
        ttk.Button(ab, text="Изменить заказ", command=self.edit_order_form).pack(side="left", padx=2)
        ttk.Label(ab, text="Новый статус:").pack(side="left", padx=(12, 2))
        self.new_status = tk.StringVar()
        ttk.Combobox(ab, textvariable=self.new_status, values=STATUSES, state="readonly", width=16).pack(side="left")
        ttk.Button(ab, text="Изменить статус", command=self.change_status).pack(side="left", padx=2)
        cols = [("number", "Номер"), ("date", "Дата"), ("client", "Клиент"), ("car", "Автомобиль"),
                ("master", "Мастер"), ("total", "Стоимость"), ("deadline", "Срок"), ("status", "Статус")]
        f, self.ord_tree = make_tree(tab, cols, [90, 90, 200, 200, 110, 110, 90, 130], 16)
        f.grid(row=2, column=0, sticky="nsew")
        self.ord_tree.tag_configure("overdue", foreground="white", background="#d9534f")
        self.ord_tree.tag_configure("closed", foreground="gray")
        self.ord_tree.bind("<Double-1>", lambda e: self.view_order())
        self.ord_count = tk.StringVar()
        ttk.Label(tab, textvariable=self.ord_count).grid(row=3, column=0, sticky="w")

    # ---------------------------------------------------------- статистика
    def build_stats(self):
        tab = ttk.Frame(self.nb, padding=6)
        self.nb.add(tab, text="Статистика")
        self.stats_text = tk.Text(tab, font=("Consolas", 10), wrap="none")
        self.stats_text.pack(fill="both", expand=True)

    # ====================================================== клиенты: логика
    def client(self, cid):
        return next((c for c in self.db["clients"] if c["id"] == str(cid)), None)

    def client_label(self, c):
        return f"{c['id']}: {c['name']} ({c['phone']})"

    def active_orders(self, client_id=None, plate=None):
        return [o for o in self.db["orders"] if o["status"] not in CLOSED and
                (client_id is None or o["client_id"] == str(client_id)) and (plate is None or o["plate"] == plate)]

    def read_client(self, exclude=None):
        d = {k: v.get().strip() for k, v in self.clv.items()}
        d["phone"] = re.sub(r"[\s\-()]", "", d["phone"])
        if len(d["name"].split()) < 2 or not re.fullmatch(r"[A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүІі\s\-.]+", d["name"]):
            raise ValueError("Введите Ф.И.О. (минимум фамилия и имя, только буквы).")
        if not re.fullmatch(r"(\+7|8)\d{10}", d["phone"]):
            raise ValueError("Телефон: формат +7XXXXXXXXXX или 8XXXXXXXXXX.")
        if d["email"] and not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", d["email"]):
            raise ValueError("Неверный адрес электронной почты.")
        if not d["email"]:
            raise ValueError("Укажите электронную почту.")
        tail = d["phone"][-10:]
        if any(c["phone"][-10:] == tail and c["id"] != exclude for c in self.db["clients"]):
            raise ValueError("Клиент с таким номером телефона уже зарегистрирован.")
        return d

    def add_client(self):
        try:
            d = self.read_client()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        d["id"] = str(max([int(c["id"]) for c in self.db["clients"]], default=0) + 1)
        self.db["clients"].append(d)
        self.save_data()
        self.clear_client()
        self.refresh_all()
        messagebox.showinfo("Готово", f"Клиент №{d['id']} зарегистрирован.")

    def selected_iid(self, tree, what):
        sel = tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", f"Выберите {what} в таблице.")
            return None
        return sel[0]

    def edit_client(self):
        cid = self.selected_iid(self.cl_tree, "клиента")
        c = self.client(cid) if cid else None
        if not c:
            return
        for k in self.clv:
            self.clv[k].set(c[k])
        self.edit_client_id = c["id"]
        self.cl_add.configure(state="disabled")
        self.cl_save.configure(state="normal")

    def save_client(self):
        c = self.client(self.edit_client_id)
        if not c:
            return
        try:
            d = self.read_client(exclude=c["id"])
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        c.update(d)
        for o in self.db["orders"]:
            if o["client_id"] == c["id"]:
                o["client_name"] = c["name"]
        self.save_data()
        self.clear_client()
        self.refresh_all()

    def delete_client(self):
        cid = self.selected_iid(self.cl_tree, "клиента")
        c = self.client(cid) if cid else None
        if not c:
            return
        if self.active_orders(client_id=c["id"]):
            messagebox.showerror("Удаление запрещено", "У клиента есть активные заказы.")
            return
        cars = [x for x in self.db["cars"] if x["owner_id"] == c["id"]]
        if messagebox.askyesno("Удаление", f"Удалить клиента {c['name']}?\n"
                               f"Вместе с ним будут удалены его автомобили: {len(cars)}."):
            self.db["clients"].remove(c)
            for x in cars:
                self.db["cars"].remove(x)
            self.save_data()
            self.clear_client()
            self.refresh_all()

    def clear_client(self):
        for v in self.clv.values():
            v.set("")
        self.edit_client_id = None
        self.cl_add.configure(state="normal")
        self.cl_save.configure(state="disabled")

    # =================================================== автомобили: логика
    def car(self, plate):
        return next((c for c in self.db["cars"] if c["plate"] == plate), None)

    def read_car(self, exclude=None):
        d = {k: v.get().strip() for k, v in self.cav.items()}
        d["plate"] = d["plate"].upper().replace(" ", "")
        d["vin"] = d["vin"].upper().replace(" ", "")
        if not re.fullmatch(r"[0-9A-ZА-Я]{5,10}", d["plate"]):
            raise ValueError("Госномер: 5–10 букв и цифр, например 123ABC01.")
        if not d["brand"] or not d["model"]:
            raise ValueError("Укажите марку и модель.")
        try:
            year = int(d["year"])
        except ValueError:
            raise ValueError("Год должен быть целым числом.")
        if not 1950 <= year <= date.today().year + 1:
            raise ValueError(f"Год выпуска должен быть от 1950 до {date.today().year + 1}.")
        try:
            mileage = int(d["mileage"].replace(" ", ""))
        except ValueError:
            raise ValueError("Пробег должен быть целым числом.")
        if mileage < 0:
            raise ValueError("Пробег не может быть отрицательным.")
        if not re.fullmatch(r"[A-HJ-NPR-Z0-9]{17}", d["vin"]):
            raise ValueError("VIN-код: 17 символов, латиница и цифры без I, O, Q.")
        if not d["owner"]:
            raise ValueError("Выберите владельца.")
        for c in self.db["cars"]:
            if c["plate"] == exclude:
                continue
            if c["plate"] == d["plate"]:
                raise ValueError("Автомобиль с таким госномером уже есть.")
            if c["vin"] == d["vin"]:
                raise ValueError("Автомобиль с таким VIN-кодом уже есть.")
        d["year"], d["mileage"] = str(year), str(mileage)
        d["owner_id"] = d.pop("owner").split(":")[0]
        return d

    def add_car(self):
        try:
            d = self.read_car()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        self.db["cars"].append(d)
        self.save_data()
        self.clear_car()
        self.refresh_all()
        messagebox.showinfo("Готово", f"Автомобиль {d['plate']} зарегистрирован.")

    def edit_car(self):
        plate = self.selected_iid(self.car_tree, "автомобиль")
        c = self.car(plate) if plate else None
        if not c:
            return
        for k in ("plate", "brand", "model", "year", "color", "vin", "mileage"):
            self.cav[k].set(c[k])
        owner = self.client(c["owner_id"])
        self.cav["owner"].set(self.client_label(owner) if owner else "")
        self.edit_car_plate = c["plate"]
        self.car_add.configure(state="disabled")
        self.car_save.configure(state="normal")

    def save_car(self):
        c = self.car(self.edit_car_plate)
        if not c:
            return
        try:
            d = self.read_car(exclude=c["plate"])
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        old = c["plate"]
        c.update(d)
        for o in self.db["orders"]:
            if o["plate"] == old:
                o["plate"] = c["plate"]
                o["car"] = f"{c['brand']} {c['model']} {c['plate']}"
        self.save_data()
        self.clear_car()
        self.refresh_all()

    def delete_car(self):
        plate = self.selected_iid(self.car_tree, "автомобиль")
        c = self.car(plate) if plate else None
        if not c:
            return
        if self.active_orders(plate=c["plate"]):
            messagebox.showerror("Удаление запрещено", "По автомобилю есть активные заказы.")
            return
        if messagebox.askyesno("Удаление", f"Удалить автомобиль {c['plate']}?"):
            self.db["cars"].remove(c)
            self.save_data()
            self.clear_car()
            self.refresh_all()

    def clear_car(self):
        for v in self.cav.values():
            v.set("")
        self.edit_car_plate = None
        self.car_add.configure(state="normal")
        self.car_save.configure(state="disabled")

    # ======================================================== заказ: логика
    def next_order_number(self):
        nums = [int(o["number"][4:]) for o in self.db["orders"] if o["number"][4:].isdigit()]
        return f"ORD-{max(nums, default=0) + 1:04d}"

    def update_order_cars(self):
        cid = self.ov["client"].get().split(":")[0]
        cars = [f"{c['plate']}: {c['brand']} {c['model']}" for c in self.db["cars"] if c["owner_id"] == cid]
        self.order_car_cb["values"] = cars
        if self.ov["car"].get() not in cars:
            self.ov["car"].set(cars[0] if len(cars) == 1 else "")

    def add_service(self):
        try:
            name = self.sv_name.get()
            if not name:
                raise ValueError("Выберите услугу.")
            qty = to_num(self.sv_qty.get(), int)
            price = to_num(self.sv_price.get())
            if qty <= 0 or price <= 0:
                raise ValueError("Количество и цена должны быть положительными.")
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err) if "услуг" in str(err) or "положит" in str(err)
                                 else "Количество — целое число, цена — число.")
            return
        self.cur_services.append({"service": name, "qty": str(qty), "price": str(price)})
        self.sv_qty.set("1")
        self.refresh_lines()

    def add_part(self):
        d = {k: v.get().strip() for k, v in self.pt.items()}
        try:
            if not d["name"] or not d["article"]:
                raise ValueError("Укажите название и артикул запчасти.")
            qty = to_num(d["qty"], int)
            price = to_num(d["price"])
            if qty <= 0 or price <= 0:
                raise ValueError("Количество и цена должны быть положительными.")
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err) if "запчаст" in str(err) or "положит" in str(err)
                                 else "Количество — целое число, цена — число.")
            return
        self.cur_parts.append({"name": d["name"], "article": d["article"], "qty": str(qty), "price": str(price)})
        for k in ("name", "article", "price"):
            self.pt[k].set("")
        self.pt["qty"].set("1")
        self.refresh_lines()

    def remove_line(self, tree, lst):
        sel = tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите строку.")
            return
        del lst[int(sel[0])]
        self.refresh_lines()

    def refresh_lines(self):
        self.sv_tree.delete(*self.sv_tree.get_children())
        for i, s in enumerate(self.cur_services):
            self.sv_tree.insert("", "end", iid=str(i), values=(
                s["service"], s["qty"], money(s["price"]), money(to_num(s["qty"]) * to_num(s["price"]))))
        self.pt_tree.delete(*self.pt_tree.get_children())
        for i, p in enumerate(self.cur_parts):
            self.pt_tree.insert("", "end", iid=str(i), values=(
                p["name"], p["article"], p["qty"], money(p["price"]), money(to_num(p["qty"]) * to_num(p["price"]))))
        self.update_totals()

    def calc_totals(self):
        svc = sum(to_num(s["qty"]) * to_num(s["price"]) for s in self.cur_services)
        parts = sum(to_num(p["qty"]) * to_num(p["price"]) for p in self.cur_parts)
        try:
            disc = to_num(self.ov["discount"].get() or 0)
        except ValueError:
            disc = None
        return svc, parts, disc

    def update_totals(self):
        svc, parts, disc = self.calc_totals()
        if disc is None or not 0 <= disc <= 100:
            self.totals_var.set(f"Услуги: {money(svc)}\nЗапчасти: {money(parts)}\nСкидка: неверное значение")
            return
        d = (svc + parts) * disc / 100
        self.totals_var.set(f"Услуги: {money(svc)}\nЗапчасти: {money(parts)}\n"
                            f"Скидка {disc:g}%: −{money(d)}\nИТОГО: {money(svc + parts - d)}")

    def submit_order(self):
        o = {k: v.get().strip() for k, v in self.ov.items()}
        try:
            if not o["client"]:
                raise ValueError("Выберите клиента.")
            if not o["car"]:
                raise ValueError("Выберите автомобиль клиента.")
            if not self.cur_services:
                raise ValueError("Добавьте хотя бы одну услугу.")
            if not o["reason"]:
                raise ValueError("Укажите причину обращения.")
            if not o["master"]:
                raise ValueError("Выберите мастера.")
            try:
                d1, d2 = parse_date(o["date"]), parse_date(o["deadline"])
            except ValueError:
                raise ValueError("Даты должны быть в формате ДД.ММ.ГГГГ.")
            if d2 < d1:
                raise ValueError("Срок не может быть раньше даты заказа.")
            svc, parts, disc = self.calc_totals()
            if disc is None or not 0 <= disc <= 100:
                raise ValueError("Скидка должна быть числом от 0 до 100 процентов.")
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        cl = self.client(o["client"].split(":")[0])
        car = self.car(o["car"].split(":")[0])
        if not cl or not car:
            messagebox.showerror("Ошибка", "Клиент или автомобиль не найден.")
            return
        total = (svc + parts) * (1 - disc / 100)
        rec = {"date": o["date"], "client_id": cl["id"], "client_name": cl["name"], "plate": car["plate"],
               "car": f"{car['brand']} {car['model']} {car['plate']}", "reason": o["reason"],
               "master": o["master"], "deadline": o["deadline"], "status": o["status"] or "Принят",
               "discount": f"{disc:g}", "services_total": f"{svc:.2f}", "parts_total": f"{parts:.2f}",
               "total": f"{total:.2f}", "closed": ""}
        if self.edit_order:
            order = self.edit_order
            if order["status"] == "Выдан клиенту":
                messagebox.showerror("Ошибка", "Заказ выдан клиенту и не может быть изменён.")
                return
            old_status = order["status"]
            order.update(rec)
            number = order["number"]
            self.db["services"] = [s for s in self.db["services"] if s["number"] != number]
            self.db["parts"] = [p for p in self.db["parts"] if p["number"] != number]
            if old_status != order["status"]:
                self.add_history(order)
            msg = f"Заказ {number} изменён."
        else:
            number = self.next_order_number()
            rec["number"] = number
            self.db["orders"].append(rec)
            self.add_history(rec)
            msg = f"Заказ {number} оформлен.\nИтого: {money(total)}"
        self.db["services"] += [dict(s, number=number) for s in self.cur_services]
        self.db["parts"] += [dict(p, number=number) for p in self.cur_parts]
        self.save_data()
        self.clear_order()
        self.refresh_all()
        messagebox.showinfo("Готово", msg)

    def add_history(self, order):
        self.db["history"].append({"number": order["number"], "datetime": f"{datetime.now():{DT_FMT}}",
                                   "status": order["status"]})
        if order["status"] in ("Готов", "Выдан клиенту") and not order["closed"]:
            order["closed"] = date.today().strftime(DATE_FMT)

    def clear_order(self):
        for v in self.ov.values():
            v.set("")
        self.ov["number"].set(self.next_order_number())
        self.ov["date"].set(date.today().strftime(DATE_FMT))
        self.ov["status"].set("Принят")
        self.ov["discount"].set("0")
        self.cur_services, self.cur_parts = [], []
        self.edit_order = None
        self.order_btn.configure(text="Оформить заказ")
        self.refresh_lines()

    # ================================================ список заказов: логика
    def order(self, number):
        return next((o for o in self.db["orders"] if o["number"] == number), None)

    def selected_order(self):
        n = self.selected_iid(self.ord_tree, "заказ")
        return self.order(n) if n else None

    def is_overdue(self, o):
        return o["status"] not in CLOSED + ("Готов",) and parse_date(o["deadline"]) < date.today()

    def edit_order_form(self):
        o = self.selected_order()
        if not o:
            return
        if o["status"] == "Выдан клиенту":
            messagebox.showerror("Ошибка", "Заказ со статусом «Выдан клиенту» изменять нельзя.")
            return
        self.clear_order()
        self.edit_order = o
        cl = self.client(o["client_id"])
        self.ov["number"].set(o["number"])
        self.ov["client"].set(self.client_label(cl) if cl else "")
        self.update_order_cars()
        car = self.car(o["plate"])
        self.ov["car"].set(f"{car['plate']}: {car['brand']} {car['model']}" if car else "")
        for k in ("date", "reason", "master", "deadline", "status", "discount"):
            self.ov[k].set(o[k])
        self.cur_services = [{k: s[k] for k in ("service", "qty", "price")} for s in self.db["services"]
                             if s["number"] == o["number"]]
        self.cur_parts = [{k: p[k] for k in ("name", "article", "qty", "price")} for p in self.db["parts"]
                          if p["number"] == o["number"]]
        self.order_btn.configure(text="Сохранить изменения заказа")
        self.refresh_lines()
        self.nb.select(2)

    def change_status(self):
        o = self.selected_order()
        if not o:
            return
        new = self.new_status.get()
        if not new:
            messagebox.showerror("Ошибка", "Выберите новый статус.")
            return
        if o["status"] == "Выдан клиенту":
            messagebox.showerror("Ошибка", "Заказ уже выдан клиенту — изменение запрещено.")
            return
        if new == o["status"]:
            return
        o["status"] = new
        self.add_history(o)
        self.save_data()
        self.refresh_all()

    def view_order(self):
        o = self.selected_order()
        if not o:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Заказ {o['number']}")
        win.geometry("620x560")
        cl = self.client(o["client_id"])
        car = self.car(o["plate"])
        lines = [f"ЗАКАЗ {o['number']} от {o['date']}    Статус: {o['status']}",
                 f"Срок: {o['deadline']}" + ("   ⚠ ПРОСРОЧЕН" if self.is_overdue(o) else ""), "",
                 f"Клиент: {o['client_name']}" + (f", тел. {cl['phone']}, {cl['email']}" if cl else ""),
                 f"Автомобиль: {o['car']}" + (f", {car['year']} г., VIN {car['vin']}, пробег {car['mileage']} км" if car else ""),
                 f"Мастер: {o['master']}", f"Причина: {o['reason']}", "", "УСЛУГИ:"]
        for s in self.db["services"]:
            if s["number"] == o["number"]:
                lines.append(f"  {s['service']}: {s['qty']} × {money(s['price'])} = {money(to_num(s['qty']) * to_num(s['price']))}")
        lines.append("ЗАПЧАСТИ:")
        parts = [p for p in self.db["parts"] if p["number"] == o["number"]]
        lines += [f"  {p['name']} ({p['article']}): {p['qty']} × {money(p['price'])} = "
                  f"{money(to_num(p['qty']) * to_num(p['price']))}" for p in parts] or ["  нет"]
        lines += ["", f"Услуги: {money(o['services_total'])}", f"Запчасти: {money(o['parts_total'])}",
                  f"Скидка: {o['discount']}%", f"ИТОГО: {money(o['total'])}", "", "ИСТОРИЯ СТАТУСОВ:"]
        lines += [f"  {h['datetime']} — {h['status']}" for h in self.db["history"] if h["number"] == o["number"]]
        txt = tk.Text(win, font=("Consolas", 10), wrap="word")
        txt.insert("1.0", "\n".join(lines))
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True, padx=6, pady=6)

    def check_overdue(self, silent_if_none=False):
        late = [o for o in self.db["orders"] if self.is_overdue(o)]
        if late:
            messagebox.showwarning("Нарушение срока", "Просроченные заказы:\n" + "\n".join(
                f"{o['number']} — {o['client_name']}, срок {o['deadline']}, {o['status']}" for o in late))
        elif not silent_if_none:
            messagebox.showinfo("Сроки", "Просроченных заказов нет.")

    def reset_filters(self):
        self.q.set("")
        for v in self.f.values():
            v.set("Все")
        for v in (self.f_from, self.f_to, self.f_min, self.f_max):
            v.set("")
        self.refresh_orders()

    # ======================================================= отображение
    def refresh_all(self):
        labels = [self.client_label(c) for c in self.db["clients"]]
        self.owner_cb["values"] = labels
        self.order_client_cb["values"] = labels
        self.cl_tree.delete(*self.cl_tree.get_children())
        for c in self.db["clients"]:
            n = sum(1 for x in self.db["cars"] if x["owner_id"] == c["id"])
            self.cl_tree.insert("", "end", iid=c["id"], values=(c["id"], c["name"], c["phone"], c["email"], n))
        self.car_tree.delete(*self.car_tree.get_children())
        for x in self.db["cars"]:
            owner = self.client(x["owner_id"])
            self.car_tree.insert("", "end", iid=x["plate"], values=(
                x["plate"], x["brand"], x["model"], x["year"], x["mileage"], owner["name"] if owner else "—", x["vin"]))
        if not self.edit_order:
            self.ov["number"].set(self.next_order_number())
            if not self.ov["date"].get():
                self.clear_order()
        self.refresh_orders()
        self.refresh_stats()

    def refresh_orders(self):
        rows = list(self.db["orders"])
        q = self.q.get().strip().lower()
        if q:
            def match(o):
                cl, car = self.client(o["client_id"]), self.car(o["plate"])
                hay = [o["number"], o["client_name"], o["plate"], cl["phone"] if cl else "", car["vin"] if car else ""]
                return any(q in h.lower() for h in hay)
            rows = [o for o in rows if match(o)]
        if self.f["status"].get() != "Все":
            rows = [o for o in rows if o["status"] == self.f["status"].get()]
        if self.f["master"].get() != "Все":
            rows = [o for o in rows if o["master"] == self.f["master"].get()]
        if self.f["brand"].get() != "Все":
            rows = [o for o in rows if o["car"].startswith(self.f["brand"].get())]
        try:
            if self.f_from.get().strip():
                rows = [o for o in rows if parse_date(o["date"]) >= parse_date(self.f_from.get())]
            if self.f_to.get().strip():
                rows = [o for o in rows if parse_date(o["date"]) <= parse_date(self.f_to.get())]
            if self.f_min.get().strip():
                rows = [o for o in rows if to_num(o["total"]) >= to_num(self.f_min.get())]
            if self.f_max.get().strip():
                rows = [o for o in rows if to_num(o["total"]) <= to_num(self.f_max.get())]
        except ValueError:
            messagebox.showerror("Ошибка фильтра", "Даты — ДД.ММ.ГГГГ, суммы — числа.")
        key = {"Номер": lambda o: o["number"], "Дата": lambda o: parse_date(o["date"]),
               "Срок": lambda o: parse_date(o["deadline"]), "Стоимость": lambda o: to_num(o["total"]),
               "Статус": lambda o: STATUSES.index(o["status"]) if o["status"] in STATUSES else 99}[self.sort_var.get()]
        rows.sort(key=key, reverse=self.desc.get())
        self.ord_tree.delete(*self.ord_tree.get_children())
        for o in rows:
            tag = ("overdue",) if self.is_overdue(o) else (("closed",) if o["status"] in CLOSED else ())
            self.ord_tree.insert("", "end", iid=o["number"], tags=tag, values=(
                o["number"], o["date"], o["client_name"], o["car"], o["master"], money(o["total"]),
                o["deadline"], o["status"]))
        self.ord_count.set(f"Показано заказов: {len(rows)} из {len(self.db['orders'])}   "
                           f"(красным — просроченные)")

    def refresh_stats(self):
        orders = self.db["orders"]
        active = [o for o in orders if o["status"] not in CLOSED]
        done = [o for o in orders if o["status"] == "Выдан клиенту"]
        cancelled = [o for o in orders if o["status"] == "Отменён"]
        valid = [o for o in orders if o["status"] != "Отменён"]
        total = sum(to_num(o["total"]) for o in valid)
        lines = ["ОБЩАЯ СТАТИСТИКА", "-" * 50,
                 f"Всего заказов:       {len(orders)}", f"Активных:            {len(active)}",
                 f"Завершённых (выданы): {len(done)}", f"Отменённых:          {len(cancelled)}",
                 f"Просроченных:        {sum(1 for o in orders if self.is_overdue(o))}",
                 f"Общая стоимость:     {money(total)}",
                 f"Средняя стоимость:   {money(total / len(valid)) if valid else money(0)}",
                 f"Клиентов: {len(self.db['clients'])}, автомобилей: {len(self.db['cars'])}", "",
                 "ОТЧЁТ МАСТЕРОВ", "-" * 50,
                 f"{'Мастер':<14}{'Заказов':>8}{'Стоимость работ':>20}{'Ср. ремонт, дн.':>18}"]
        for m in MASTERS:
            mo = [o for o in valid if o["master"] == m]
            work = sum(to_num(o["services_total"]) for o in mo)
            durations = [(parse_date(o["closed"]) - parse_date(o["date"])).days for o in mo if o["closed"]]
            avg = f"{sum(durations) / len(durations):.1f}" if durations else "—"
            lines.append(f"{m:<14}{len(mo):>8}{money(work):>20}{avg:>18}")
        self.stats_text.configure(state="normal")
        self.stats_text.delete("1.0", "end")
        self.stats_text.insert("1.0", "\n".join(lines))
        self.stats_text.configure(state="disabled")


if __name__ == "__main__":
    root = tk.Tk()
    AutoServiceApp(root)
    root.mainloop()
