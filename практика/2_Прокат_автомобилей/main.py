"""Практическое задание «Прокат автомобилей» (Tkinter)."""
import csv
import os
import re
import shutil
import tkinter as tk
from datetime import date, datetime
from tkinter import ttk, messagebox, simpledialog

BASE = os.path.dirname(os.path.abspath(__file__))
CARS_FILE = os.path.join(BASE, "cars.csv")
ORDERS_FILE = os.path.join(BASE, "orders.csv")
DATE_FMT = "%d.%m.%Y"

CLASSES = ["Эконом", "Комфорт", "Бизнес", "Внедорожник"]
GEARBOXES = ["Механика", "Автомат"]
SERVICES = {"Детское кресло": 1500, "Навигатор": 1000, "Дополнительный водитель": 3000,
            "Расширенная страховка": 4000, "Доставка автомобиля по адресу": 5000}  # ₸ за аренду, кресло/навигатор — за сутки
PER_DAY_SERVICES = {"Детское кресло", "Навигатор", "Расширенная страховка"}
FINE_RATE = 1.5  # 150 % суточной стоимости за день просрочки

CAR_FIELDS = ["plate", "brand", "model", "year", "color", "price", "cls", "gearbox", "status"]
ORDER_FIELDS = ["id", "client", "iin", "phone", "license", "age", "experience", "plate", "car",
                "start", "end", "days", "services", "base", "services_cost", "discount", "fine",
                "total", "status", "actual_return"]

DEFAULT_CARS = [
    ("123ABC01", "Toyota", "Camry", 2022, "Белый", 25000, "Бизнес", "Автомат"),
    ("234BCD01", "Toyota", "Corolla", 2021, "Серый", 16000, "Комфорт", "Автомат"),
    ("345CDE01", "Toyota", "Land Cruiser", 2020, "Чёрный", 45000, "Внедорожник", "Автомат"),
    ("456DEF02", "Hyundai", "Accent", 2020, "Синий", 11000, "Эконом", "Механика"),
    ("567EFG02", "Hyundai", "Elantra", 2022, "Белый", 15000, "Комфорт", "Автомат"),
    ("678FGH02", "Hyundai", "Tucson", 2023, "Красный", 24000, "Внедорожник", "Автомат"),
    ("789GHI05", "Kia", "Rio", 2021, "Серебристый", 10000, "Эконом", "Механика"),
    ("890HIJ05", "Kia", "K5", 2023, "Чёрный", 22000, "Бизнес", "Автомат"),
    ("901IJK05", "Chevrolet", "Cobalt", 2022, "Белый", 9000, "Эконом", "Механика"),
    ("012JKL07", "Chevrolet", "Tracker", 2023, "Зелёный", 17000, "Комфорт", "Автомат"),
    ("135KLM07", "Mercedes-Benz", "E-Class", 2022, "Чёрный", 50000, "Бизнес", "Автомат"),
    ("246LMN07", "Lada", "Niva Travel", 2021, "Хаки", 12000, "Внедорожник", "Механика"),
]


def parse_date(s):
    return datetime.strptime(s.strip(), DATE_FMT).date()


def money(x):
    return f"{x:,.0f}".replace(",", " ") + " ₸"


def make_tree(parent, columns, widths, height=8):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=[c[0] for c in columns], show="headings", height=height)
    for (key, title), w in zip(columns, widths):
        tree.heading(key, text=title)
        tree.column(key, width=w, minwidth=40)
    vs = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    hs = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vs.grid(row=0, column=1, sticky="ns")
    hs.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return frame, tree


def safe_write(path, fields, rows):
    """Запись через временный файл: старые данные не теряются при ошибке."""
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


class RentalApp:
    def __init__(self, root):
        self.root = root
        root.title("Прокат автомобилей")
        root.geometry("1150x760")
        root.minsize(850, 600)
        self.cars, self.orders = [], []
        self.editing_id = None
        self.build_ui()
        self.load_data()
        self.update_brand_lists()
        self.refresh()
        self.check_overdue()

    # ================================================================ UI
    def build_ui(self):
        main = ttk.Frame(self.root, padding=6)
        main.pack(fill="both", expand=True)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(1, weight=1)

        # ---- клиент
        cl = ttk.LabelFrame(main, text="Клиент", padding=6)
        cl.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.cv = {k: tk.StringVar() for k in ("client", "iin", "phone", "license", "age", "experience")}
        labels = [("Ф. И. О.", "client"), ("ИИН (12 цифр)", "iin"), ("Телефон", "phone"),
                  ("Вод. удостоверение", "license"), ("Возраст", "age"), ("Стаж, лет", "experience")]
        for i, (t, k) in enumerate(labels):
            ttk.Label(cl, text=t).grid(row=i, column=0, sticky="w", pady=1)
            ttk.Entry(cl, textvariable=self.cv[k], width=26).grid(row=i, column=1, pady=1)

        # ---- срок и услуги
        ttk.Label(cl, text="Дата начала").grid(row=6, column=0, sticky="w", pady=(8, 1))
        ttk.Label(cl, text="Дата возврата").grid(row=7, column=0, sticky="w")
        self.start_var = tk.StringVar(value=date.today().strftime(DATE_FMT))
        self.end_var = tk.StringVar()
        ttk.Entry(cl, textvariable=self.start_var, width=26).grid(row=6, column=1, pady=(8, 1))
        ttk.Entry(cl, textvariable=self.end_var, width=26).grid(row=7, column=1)
        ttk.Label(cl, text="формат ДД.ММ.ГГГГ", foreground="gray").grid(row=8, column=1, sticky="w")

        sv = ttk.LabelFrame(cl, text="Дополнительные услуги", padding=4)
        sv.grid(row=9, column=0, columnspan=2, sticky="ew", pady=4)
        self.svc_vars = {}
        for i, (name, price) in enumerate(SERVICES.items()):
            var = tk.BooleanVar()
            unit = "/сут" if name in PER_DAY_SERVICES else ""
            ttk.Checkbutton(sv, text=f"{name} ({money(price)}{unit})", variable=var,
                            command=self.update_calc).grid(row=i, column=0, sticky="w")
            self.svc_vars[name] = var

        # ---- расчёт
        calc = ttk.LabelFrame(cl, text="Расчёт стоимости", padding=4)
        calc.grid(row=10, column=0, columnspan=2, sticky="ew")
        self.calc_var = tk.StringVar(value="Выберите автомобиль и даты")
        ttk.Label(calc, textvariable=self.calc_var, justify="left").pack(anchor="w")

        b = ttk.Frame(cl)
        b.grid(row=11, column=0, columnspan=2, sticky="ew", pady=4)
        self.rent_btn = ttk.Button(b, text="Оформить аренду", command=self.make_rent)
        self.rent_btn.pack(side="left", expand=True, fill="x")
        self.save_btn = ttk.Button(b, text="Сохранить изменения", command=self.save_edit, state="disabled")
        self.save_btn.pack(side="left", expand=True, fill="x")
        ttk.Button(cl, text="Очистить форму", command=self.clear_form).grid(row=12, column=0, columnspan=2, sticky="ew")
        for var in (self.start_var, self.end_var):
            var.trace_add("write", lambda *a: self.update_calc())

        # ---- выбор автомобиля + каталог
        car = ttk.LabelFrame(main, text="Автомобиль (выберите строку в каталоге)", padding=6)
        car.grid(row=0, column=1, sticky="nsew")
        car.columnconfigure(0, weight=1)
        flt = ttk.Frame(car)
        flt.grid(row=0, column=0, sticky="ew")
        self.brand_var = tk.StringVar(value="Все")
        self.model_var = tk.StringVar(value="Все")
        self.cls_var = tk.StringVar(value="Все")
        self.gear_var = tk.StringVar(value="Все")
        self.car_status_var = tk.StringVar(value="Все")
        ttk.Label(flt, text="Марка").grid(row=0, column=0)
        self.brand_cb = ttk.Combobox(flt, textvariable=self.brand_var, state="readonly", width=14)
        self.brand_cb.grid(row=0, column=1, padx=2)
        ttk.Label(flt, text="Модель").grid(row=0, column=2)
        self.model_cb = ttk.Combobox(flt, textvariable=self.model_var, state="readonly", width=13)
        self.model_cb.grid(row=0, column=3, padx=2)
        ttk.Label(flt, text="Класс").grid(row=0, column=4)
        ttk.Combobox(flt, textvariable=self.cls_var, values=["Все"] + CLASSES, state="readonly",
                     width=12).grid(row=0, column=5, padx=2)
        ttk.Label(flt, text="КПП").grid(row=1, column=0, pady=3)
        ttk.Combobox(flt, textvariable=self.gear_var, values=["Все"] + GEARBOXES, state="readonly",
                     width=14).grid(row=1, column=1)
        ttk.Label(flt, text="Статус").grid(row=1, column=2)
        ttk.Combobox(flt, textvariable=self.car_status_var, values=["Все", "Свободен", "Арендован"],
                     state="readonly", width=13).grid(row=1, column=3)
        self.brand_cb.bind("<<ComboboxSelected>>", lambda e: self.on_brand())
        for v in (self.model_var, self.cls_var, self.gear_var, self.car_status_var):
            v.trace_add("write", lambda *a: self.refresh_cars())

        cols = [("plate", "Госномер"), ("brand", "Марка"), ("model", "Модель"), ("year", "Год"),
                ("color", "Цвет"), ("cls", "Класс"), ("gearbox", "КПП"), ("price", "Цена/сутки"),
                ("status", "Статус")]
        f, self.car_tree = make_tree(car, cols, [85, 100, 100, 50, 90, 90, 75, 90, 85], height=9)
        f.grid(row=1, column=0, sticky="nsew", pady=4)
        car.rowconfigure(1, weight=1)
        self.car_tree.tag_configure("busy", foreground="gray")
        self.car_tree.bind("<<TreeviewSelect>>", lambda e: self.update_calc())

        # ---- заказы
        orders = ttk.LabelFrame(main, text="Заказы", padding=6)
        orders.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(6, 0))
        orders.columnconfigure(0, weight=1)
        orders.rowconfigure(1, weight=1)
        sb = ttk.Frame(orders)
        sb.grid(row=0, column=0, sticky="ew")
        self.search_var = tk.StringVar()
        self.ord_status_var = tk.StringVar(value="Все")
        ttk.Label(sb, text="Поиск (Ф. И. О. / госномер):").pack(side="left")
        ttk.Entry(sb, textvariable=self.search_var, width=22).pack(side="left", padx=3)
        ttk.Label(sb, text="Статус заказа:").pack(side="left")
        ttk.Combobox(sb, textvariable=self.ord_status_var, state="readonly", width=11,
                     values=["Все", "Активен", "Завершён", "Отменён"]).pack(side="left", padx=3)
        ttk.Button(sb, text="Показать все", command=self.show_all).pack(side="left", padx=3)
        self.search_var.trace_add("write", lambda *a: self.refresh())
        self.ord_status_var.trace_add("write", lambda *a: self.refresh_orders())

        ocols = [("id", "№"), ("client", "Клиент"), ("car", "Автомобиль"), ("plate", "Госномер"),
                 ("start", "Дата начала"), ("end", "Дата возврата"), ("days", "Дней"),
                 ("total", "Сумма"), ("status", "Статус"), ("actual_return", "Факт. возврат")]
        f, self.ord_tree = make_tree(orders, ocols, [40, 190, 150, 90, 90, 95, 50, 100, 80, 95])
        f.grid(row=1, column=0, sticky="nsew", pady=4)
        self.ord_tree.tag_configure("overdue", foreground="white", background="#d9534f")
        self.ord_tree.tag_configure("done", foreground="gray")
        self.ord_tree.bind("<Double-1>", lambda e: self.show_details())

        ab = ttk.Frame(orders)
        ab.grid(row=2, column=0, sticky="ew")
        for text, cmd in [("Подробности", self.show_details), ("Изменить заказ", self.start_edit),
                          ("Оформить возврат", self.make_return), ("Отменить аренду", self.cancel_rent),
                          ("Удалить запись", self.delete_order)]:
            ttk.Button(ab, text=text, command=cmd).pack(side="left", padx=2)

    # ============================================================ данные
    def load_data(self):
        for path in (CARS_FILE, ORDERS_FILE):
            if os.path.exists(path):
                try:
                    shutil.copy(path, path + ".bak")  # копия на случай повреждения
                except OSError:
                    pass
        try:
            if os.path.exists(CARS_FILE):
                with open(CARS_FILE, encoding="utf-8-sig", newline="") as fh:
                    for r in csv.DictReader(fh):
                        try:
                            r["price"] = float(r["price"])
                            r["year"] = int(r["year"])
                            self.cars.append({k: r[k] for k in CAR_FIELDS})
                        except (ValueError, KeyError, TypeError):
                            continue
            if os.path.exists(ORDERS_FILE):
                with open(ORDERS_FILE, encoding="utf-8-sig", newline="") as fh:
                    for r in csv.DictReader(fh):
                        try:
                            for k in ("days", "id"):
                                r[k] = int(r[k])
                            for k in ("base", "services_cost", "discount", "fine", "total"):
                                r[k] = float(r[k])
                            parse_date(r["start"])
                            parse_date(r["end"])  # проверка, что даты не повреждены
                            self.orders.append({k: "" if r.get(k) is None else r[k] for k in ORDER_FIELDS})
                        except (ValueError, KeyError, TypeError):
                            continue
        except (OSError, csv.Error) as err:
            messagebox.showerror("Ошибка чтения", f"Файлы данных повреждены или недоступны:\n{err}\n"
                                 "Копии сохранены с расширением .bak")
        if not self.cars:
            self.cars = [dict(zip(CAR_FIELDS, list(c) + ["Свободен"])) for c in DEFAULT_CARS]
            for c in self.cars:
                c["price"] = float(c["price"])
            self.save_data()

    def save_data(self):
        try:
            safe_write(CARS_FILE, CAR_FIELDS, self.cars)
            safe_write(ORDERS_FILE, ORDER_FIELDS, self.orders)
        except OSError as err:
            messagebox.showerror("Ошибка записи", f"Не удалось сохранить данные:\n{err}")

    # =================================================== связанные списки
    def update_brand_lists(self):
        brands = sorted({c["brand"] for c in self.cars})
        self.brand_cb["values"] = ["Все"] + brands
        self.on_brand()

    def on_brand(self):
        b = self.brand_var.get()
        models = sorted({c["model"] for c in self.cars if b == "Все" or c["brand"] == b})
        self.model_cb["values"] = ["Все"] + models
        self.model_var.set("Все")
        self.refresh_cars()

    # ============================================================ расчёты
    def selected_car(self):
        sel = self.car_tree.selection()
        return next((c for c in self.cars if c["plate"] == sel[0]), None) if sel else None

    def read_dates(self, original=None):
        start = parse_date(self.start_var.get())
        end = parse_date(self.end_var.get())
        if start < date.today() and not (original and original["start"] == self.start_var.get().strip()):
            raise ValueError("Дата начала не может быть в прошлом.")
        if end <= start:
            raise ValueError("Дата возврата должна быть позже даты начала.")
        return start, end, (end - start).days

    @staticmethod
    def discount_rate(days):
        if days >= 30:
            return 0.15
        if days >= 14:
            return 0.10
        if days >= 7:
            return 0.05
        return 0.0

    def calc(self, car, days):
        base = days * car["price"]
        services = [n for n, v in self.svc_vars.items() if v.get()]
        svc = sum(SERVICES[n] * (days if n in PER_DAY_SERVICES else 1) for n in services)
        rate = self.discount_rate(days)
        discount = (base + svc) * rate
        return base, svc, discount, base + svc - discount, services, rate

    def update_calc(self):
        car = self.selected_car()
        if not car:
            self.calc_var.set("Выберите автомобиль в каталоге")
            return
        try:
            start = parse_date(self.start_var.get())
            end = parse_date(self.end_var.get())
            days = (end - start).days
            if days <= 0:
                raise ValueError
        except ValueError:
            self.calc_var.set(f"{car['brand']} {car['model']}, {money(car['price'])}/сутки\n"
                              "Укажите корректные даты")
            return
        base, svc, disc, total, _, rate = self.calc(car, days)
        self.calc_var.set(f"{car['brand']} {car['model']} ({car['plate']})\nДней аренды: {days}\n"
                          f"Основная стоимость: {money(base)}\nУслуги: {money(svc)}\n"
                          f"Скидка {int(rate * 100)}%: −{money(disc)}\nИТОГО: {money(total)}")

    # ========================================================== проверки
    def validate(self, original=None):
        d = {k: v.get().strip() for k, v in self.cv.items()}
        if not all(d.values()) or not self.end_var.get().strip():
            raise ValueError("Заполните все обязательные поля клиента и даты.")
        if not re.fullmatch(r"\d{12}", d["iin"]):
            raise ValueError("ИИН должен содержать ровно 12 цифр.")
        if not re.fullmatch(r"\+?\d{10,12}", d["phone"].replace(" ", "").replace("-", "")):
            raise ValueError("Телефон должен содержать 10–12 цифр, например +77011234567.")
        try:
            age, exp = int(d["age"]), int(d["experience"])
        except ValueError:
            raise ValueError("Возраст и стаж должны быть целыми числами.")
        if age < 21:
            raise ValueError("Клиент должен быть не младше 21 года.")
        if exp < 2:
            raise ValueError("Водительский стаж должен быть не менее 2 лет.")
        if exp > age - 16:
            raise ValueError("Стаж не соответствует возрасту.")
        try:
            start, end, days = self.read_dates(original)
        except ValueError as err:
            if "does not match" in str(err) or "unconverted" in str(err):
                raise ValueError("Дата должна быть в формате ДД.ММ.ГГГГ.")
            raise
        car = self.selected_car()
        if not car:
            raise ValueError("Выберите автомобиль в каталоге.")
        own_car = original and original["plate"] == car["plate"]
        if car["status"] != "Свободен" and not own_car:
            raise ValueError("Выбранный автомобиль уже арендован.")
        d["age"], d["experience"] = age, exp
        return d, car, start, end, days

    # =========================================================== действия
    def make_rent(self):
        try:
            d, car, start, end, days = self.validate()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        base, svc, disc, total, services, _ = self.calc(car, days)
        order = dict(d, id=max([o["id"] for o in self.orders], default=0) + 1, plate=car["plate"],
                     car=f"{car['brand']} {car['model']}", start=start.strftime(DATE_FMT),
                     end=end.strftime(DATE_FMT), days=days, services="; ".join(services), base=base,
                     services_cost=svc, discount=disc, fine=0.0, total=total, status="Активен",
                     actual_return="")
        self.orders.append(order)
        car["status"] = "Арендован"
        self.save_data()
        self.refresh()
        messagebox.showinfo("Аренда оформлена", f"Заказ №{order['id']} оформлен.\nК оплате: {money(total)}")
        self.clear_form()

    def selected_order(self):
        sel = self.ord_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите заказ в таблице.")
            return None
        return next((o for o in self.orders if str(o["id"]) == sel[0]), None)

    def car_by_plate(self, plate):
        return next((c for c in self.cars if c["plate"] == plate), None)

    def start_edit(self):
        o = self.selected_order()
        if not o:
            return
        if o["status"] != "Активен":
            messagebox.showerror("Ошибка", "Изменять можно только активный заказ.")
            return
        for k in self.cv:
            self.cv[k].set(o[k])
        self.start_var.set(o["start"])
        self.end_var.set(o["end"])
        for n, v in self.svc_vars.items():
            v.set(n in o["services"].split("; "))
        self.show_all()
        if self.car_tree.exists(o["plate"]):
            self.car_tree.selection_set(o["plate"])
            self.car_tree.see(o["plate"])
        self.editing_id = o["id"]
        self.rent_btn.configure(state="disabled")
        self.save_btn.configure(state="normal")

    def save_edit(self):
        o = next((x for x in self.orders if x["id"] == self.editing_id), None)
        if not o:
            self.clear_form()
            return
        try:
            d, car, start, end, days = self.validate(original=o)
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        base, svc, disc, total, services, _ = self.calc(car, days)
        if o["plate"] != car["plate"]:
            old = self.car_by_plate(o["plate"])
            if old:
                old["status"] = "Свободен"
            car["status"] = "Арендован"
        o.update(d, plate=car["plate"], car=f"{car['brand']} {car['model']}",
                 start=start.strftime(DATE_FMT), end=end.strftime(DATE_FMT), days=days,
                 services="; ".join(services), base=base, services_cost=svc, discount=disc, total=total)
        self.save_data()
        self.refresh()
        messagebox.showinfo("Готово", f"Заказ №{o['id']} изменён. Новая сумма: {money(total)}")
        self.clear_form()

    def make_return(self):
        o = self.selected_order()
        if not o:
            return
        if o["status"] != "Активен":
            messagebox.showerror("Ошибка", "Возврат по этому заказу уже оформлен или заказ отменён.")
            return
        s = simpledialog.askstring("Возврат", "Дата фактического возврата (ДД.ММ.ГГГГ):",
                                   initialvalue=date.today().strftime(DATE_FMT), parent=self.root)
        if s is None:
            return
        try:
            actual = parse_date(s)
        except ValueError:
            messagebox.showerror("Ошибка", "Неверный формат даты.")
            return
        if actual < parse_date(o["start"]):
            messagebox.showerror("Ошибка", "Дата возврата не может быть раньше начала аренды.")
            return
        late = (actual - parse_date(o["end"])).days
        car = self.car_by_plate(o["plate"])
        if late > 0:
            price = car["price"] if car else o["base"] / max(o["days"], 1)
            o["fine"] = late * price * FINE_RATE
            o["total"] += o["fine"]
            messagebox.showwarning("Просрочка", f"Просрочка возврата: {late} дн.\n"
                                   f"Штраф (150% суточной стоимости за день): {money(o['fine'])}\n"
                                   f"Итоговая сумма: {money(o['total'])}")
        o["status"] = "Завершён"
        o["actual_return"] = actual.strftime(DATE_FMT)
        if car:
            car["status"] = "Свободен"
        self.save_data()
        self.refresh()
        messagebox.showinfo("Возврат", f"Возврат по заказу №{o['id']} оформлен.")

    def cancel_rent(self):
        o = self.selected_order()
        if not o:
            return
        if o["status"] != "Активен":
            messagebox.showerror("Ошибка", "Отменить можно только активный заказ.")
            return
        if messagebox.askyesno("Отмена", f"Отменить аренду по заказу №{o['id']}?"):
            o["status"] = "Отменён"
            car = self.car_by_plate(o["plate"])
            if car:
                car["status"] = "Свободен"
            self.save_data()
            self.refresh()

    def delete_order(self):
        o = self.selected_order()
        if not o:
            return
        if messagebox.askyesno("Удаление", f"Удалить заказ №{o['id']} ({o['client']})?\nДействие необратимо."):
            if o["status"] == "Активен":
                car = self.car_by_plate(o["plate"])
                if car:
                    car["status"] = "Свободен"
            self.orders.remove(o)
            self.save_data()
            self.refresh()

    def show_details(self):
        o = self.selected_order()
        if not o:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Заказ №{o['id']}")
        win.geometry("430x480")
        text = (f"Заказ №{o['id']}   Статус: {o['status']}\n\n"
                f"Клиент: {o['client']}\nИИН: {o['iin']}\nТелефон: {o['phone']}\n"
                f"Удостоверение: {o['license']}\nВозраст: {o['age']}, стаж: {o['experience']} лет\n\n"
                f"Автомобиль: {o['car']} ({o['plate']})\nПериод: {o['start']} — {o['end']} ({o['days']} дн.)\n"
                f"Фактический возврат: {o['actual_return'] or '—'}\n"
                f"Услуги: {o['services'] or 'нет'}\n\n"
                f"Основная стоимость: {money(o['base'])}\nУслуги: {money(o['services_cost'])}\n"
                f"Скидка: −{money(o['discount'])}\nШтраф: {money(o['fine'])}\nИТОГО: {money(o['total'])}")
        ttk.Label(win, text=text, justify="left", padding=12).pack(anchor="w")
        ttk.Button(win, text="Закрыть", command=win.destroy).pack(pady=6)

    def check_overdue(self):
        late = [o for o in self.orders if o["status"] == "Активен" and parse_date(o["end"]) < date.today()]
        if late:
            messagebox.showwarning("Просрочка", "Просроченные аренды:\n" +
                                   "\n".join(f"№{o['id']} {o['client']} — {o['car']}, возврат {o['end']}" for o in late))

    # ======================================================= отображение
    def clear_form(self):
        for v in self.cv.values():
            v.set("")
        self.start_var.set(date.today().strftime(DATE_FMT))
        self.end_var.set("")
        for v in self.svc_vars.values():
            v.set(False)
        self.car_tree.selection_remove(*self.car_tree.selection())
        self.editing_id = None
        self.rent_btn.configure(state="normal")
        self.save_btn.configure(state="disabled")
        self.update_calc()

    def show_all(self):
        self.search_var.set("")
        self.brand_var.set("Все")
        self.on_brand()
        self.cls_var.set("Все")
        self.gear_var.set("Все")
        self.car_status_var.set("Все")
        self.ord_status_var.set("Все")
        self.refresh()

    def refresh(self):
        self.refresh_cars()
        self.refresh_orders()

    def refresh_cars(self):
        sel = self.car_tree.selection()
        q = self.search_var.get().strip().lower()
        self.car_tree.delete(*self.car_tree.get_children())
        for c in self.cars:
            if self.brand_var.get() not in ("Все", c["brand"]):
                continue
            if self.model_var.get() not in ("Все", "", c["model"]):
                continue
            if self.cls_var.get() not in ("Все", c["cls"]) or self.gear_var.get() not in ("Все", c["gearbox"]):
                continue
            if self.car_status_var.get() not in ("Все", c["status"]):
                continue
            if q and q not in c["plate"].lower() and not any(
                    q in o["client"].lower() for o in self.orders if o["plate"] == c["plate"]):
                continue
            self.car_tree.insert("", "end", iid=c["plate"], tags=("busy",) if c["status"] != "Свободен" else (),
                                 values=(c["plate"], c["brand"], c["model"], c["year"], c["color"], c["cls"],
                                         c["gearbox"], money(c["price"]), c["status"]))
        keep = [s for s in sel if self.car_tree.exists(s)]
        if keep:
            self.car_tree.selection_set(keep)
        self.update_calc()

    def refresh_orders(self):
        q = self.search_var.get().strip().lower()
        self.ord_tree.delete(*self.ord_tree.get_children())
        for o in self.orders:
            if q and q not in o["client"].lower() and q not in o["plate"].lower():
                continue
            if self.ord_status_var.get() not in ("Все", o["status"]):
                continue
            car = self.car_by_plate(o["plate"])
            if car and (self.brand_var.get() not in ("Все", car["brand"]) or self.cls_var.get() not in ("Все", car["cls"])):
                continue
            tag = ()
            if o["status"] == "Активен" and parse_date(o["end"]) < date.today():
                tag = ("overdue",)
            elif o["status"] != "Активен":
                tag = ("done",)
            self.ord_tree.insert("", "end", iid=str(o["id"]), tags=tag, values=(
                o["id"], o["client"], o["car"], o["plate"], o["start"], o["end"], o["days"],
                money(o["total"]), o["status"], o["actual_return"]))


if __name__ == "__main__":
    root = tk.Tk()
    RentalApp(root)
    root.mainloop()
