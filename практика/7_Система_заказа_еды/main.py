"""Практическое задание «Система заказа еды» (Tkinter)."""
import csv
import json
import os
import re
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox

BASE = os.path.dirname(os.path.abspath(__file__))
MENU_FILE = os.path.join(BASE, "menu.csv")
ORDERS_FILE = os.path.join(BASE, "orders.csv")

CATEGORIES = ["Горячие блюда", "Салаты", "Супы", "Напитки", "Десерты"]
ADDONS = {"Дополнительный сыр": 400, "Соус": 250, "Овощи": 350, "Мясо": 900, "Хлеб": 150}
SIZES = {"Стандартная": 1.0, "Большая": 1.4}
DELIVERY = {"Доставка курьером": 1000, "Самовывоз": 0, "Заказ в заведении": 0}
PAYMENTS = ["Наличные", "Банковская карта", "Перевод", "Оплата при получении"]
STATUSES = ["Новый", "Готовится", "Готов", "Передан курьеру", "Доставлен", "Отменён"]
PROMO = {"STUDENT": 0.05}
MENU_FIELDS = ["name", "category", "price", "time", "available", "sizes"]
ORDER_FIELDS = ["number", "created", "name", "phone", "email", "address", "comment", "items",
                "delivery", "payment", "promo", "dishes", "addons", "delivery_cost", "discount",
                "total", "status"]

DEFAULT_MENU = [
    ("Плов по-домашнему", "Горячие блюда", 2800, 25, 1, 1), ("Бешбармак", "Горячие блюда", 3900, 35, 1, 1),
    ("Лагман", "Горячие блюда", 2600, 20, 1, 1), ("Стейк из говядины", "Горячие блюда", 5900, 30, 1, 0),
    ("Куриное филе гриль", "Горячие блюда", 3200, 20, 1, 0), ("Цезарь с курицей", "Салаты", 2400, 10, 1, 1),
    ("Греческий салат", "Салаты", 2100, 10, 1, 1), ("Оливье", "Салаты", 1800, 5, 0, 1),
    ("Борщ", "Супы", 1900, 10, 1, 1), ("Шорпа", "Супы", 2300, 15, 1, 1),
    ("Крем-суп грибной", "Супы", 2000, 12, 1, 1), ("Чай чёрный", "Напитки", 600, 3, 1, 1),
    ("Морс ягодный", "Напитки", 800, 2, 1, 1), ("Кофе латте", "Напитки", 1200, 5, 1, 1),
    ("Чизкейк", "Десерты", 1700, 5, 1, 0), ("Медовик", "Десерты", 1500, 5, 1, 0),
    ("Мороженое", "Десерты", 1100, 3, 1, 0),
]


def money(x):
    return f"{x:,.0f}".replace(",", " ") + " ₸"


def make_tree(parent, cols, widths, height=8, hscroll=True):
    frame = ttk.Frame(parent)
    tree = ttk.Treeview(frame, columns=[c[0] for c in cols], show="headings", height=height)
    for (k, t), w in zip(cols, widths):
        tree.heading(k, text=t)
        tree.column(k, width=w, minwidth=40)
    vs = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=vs.set)
    tree.grid(row=0, column=0, sticky="nsew")
    vs.grid(row=0, column=1, sticky="ns")
    if hscroll:
        hs = ttk.Scrollbar(frame, orient="horizontal", command=tree.xview)
        tree.configure(xscrollcommand=hs.set)
        hs.grid(row=1, column=0, sticky="ew")
    frame.rowconfigure(0, weight=1)
    frame.columnconfigure(0, weight=1)
    return frame, tree


class FoodApp:
    def __init__(self, root):
        self.root = root
        root.title("Система заказа еды")
        root.geometry("1250x780")
        root.minsize(900, 650)
        self.menu, self.orders, self.cart = [], [], []
        self.editing = None
        self.load_data()
        self.build_ui()
        self.refresh_menu()
        self.refresh_orders()
        self.recalc()

    # ============================================================ данные
    def load_data(self):
        try:
            if os.path.exists(MENU_FILE):
                with open(MENU_FILE, encoding="utf-8-sig", newline="") as fh:
                    for r in csv.DictReader(fh):
                        try:
                            self.menu.append({"name": r["name"], "category": r["category"], "price": float(r["price"]),
                                              "time": int(r["time"]), "available": r["available"] == "1",
                                              "sizes": r["sizes"] == "1"})
                        except (KeyError, ValueError, TypeError):
                            continue
        except (OSError, csv.Error) as err:
            messagebox.showerror("Ошибка", f"Не удалось прочитать меню:\n{err}")
        menu_missing = len(self.menu) < 15
        if menu_missing:
            self.menu = [dict(zip(MENU_FIELDS, d)) for d in DEFAULT_MENU]
            for m in self.menu:
                m["price"], m["available"], m["sizes"] = float(m["price"]), bool(m["available"]), bool(m["sizes"])
        try:
            if os.path.exists(ORDERS_FILE):
                with open(ORDERS_FILE, encoding="utf-8-sig", newline="") as fh:
                    for r in csv.DictReader(fh):
                        try:
                            o = {k: r.get(k, "") or "" for k in ORDER_FIELDS}
                            o["items"] = json.loads(o["items"])
                            for k in ("dishes", "addons", "delivery_cost", "discount", "total"):
                                o[k] = float(o[k])
                            if o["status"] not in STATUSES:
                                o["status"] = "Новый"
                            self.orders.append(o)
                        except (ValueError, TypeError):
                            continue
        except (OSError, csv.Error) as err:
            messagebox.showerror("Ошибка", f"Не удалось прочитать заказы:\n{err}")
        if menu_missing and not os.path.exists(ORDERS_FILE):
            self.save_data()  # первый запуск: записываем меню по умолчанию

    def save_data(self):
        try:
            with open(MENU_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=MENU_FIELDS)
                w.writeheader()
                for m in self.menu:
                    w.writerow(dict(m, available=int(m["available"]), sizes=int(m["sizes"])))
            with open(ORDERS_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=ORDER_FIELDS)
                w.writeheader()
                for o in self.orders:
                    w.writerow(dict(o, items=json.dumps(o["items"], ensure_ascii=False)))
        except OSError as err:
            messagebox.showerror("Ошибка записи", str(err))

    # ================================================================ UI
    def build_ui(self):
        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, padx=6, pady=6)
        self.nb = nb
        tab = ttk.Frame(nb, padding=4)
        nb.add(tab, text="Новый заказ")
        tab.columnconfigure(0, weight=3)
        tab.columnconfigure(1, weight=2)
        tab.rowconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)

        # ---- меню
        mf = ttk.LabelFrame(tab, text="Меню", padding=4)
        mf.grid(row=0, column=0, sticky="nsew", padx=(0, 4))
        mf.columnconfigure(0, weight=1)
        mf.rowconfigure(1, weight=1)
        bar = ttk.Frame(mf)
        bar.grid(row=0, column=0, sticky="ew")
        self.q, self.f_cat, self.f_price = tk.StringVar(), tk.StringVar(value="Все"), tk.StringVar()
        self.only_avail = tk.BooleanVar()
        ttk.Label(bar, text="Поиск:").pack(side="left")
        ttk.Entry(bar, textvariable=self.q, width=14).pack(side="left", padx=2)
        ttk.Combobox(bar, textvariable=self.f_cat, values=["Все"] + CATEGORIES, state="readonly",
                     width=13).pack(side="left", padx=2)
        ttk.Label(bar, text="Цена до:").pack(side="left")
        ttk.Entry(bar, textvariable=self.f_price, width=7).pack(side="left", padx=2)
        ttk.Checkbutton(bar, text="Только доступные", variable=self.only_avail,
                        command=self.refresh_menu).pack(side="left", padx=2)
        ttk.Button(bar, text="Показать всё", command=self.reset_menu).pack(side="left", padx=2)
        for v in (self.q, self.f_cat, self.f_price):
            v.trace_add("write", lambda *a: self.refresh_menu())
        f, self.menu_tree = make_tree(mf, [("name", "Название"), ("category", "Категория"), ("price", "Цена"),
                                           ("time", "Время приготовления"), ("available", "Наличие")],
                                      [180, 120, 80, 140, 80], 10, hscroll=False)
        f.grid(row=1, column=0, sticky="nsew", pady=3)
        self.menu_tree.tag_configure("na", foreground="gray")
        self.menu_tree.bind("<<TreeviewSelect>>", lambda e: self.on_dish())

        # ---- параметры позиции
        pf = ttk.LabelFrame(tab, text="Параметры позиции", padding=4)
        pf.grid(row=1, column=0, sticky="nsew", padx=(0, 4), pady=(4, 0))
        self.dish_var = tk.StringVar(value="Выберите блюдо в меню")
        ttk.Label(pf, textvariable=self.dish_var, font=("Segoe UI", 10, "bold")).grid(row=0, column=0, columnspan=4, sticky="w")
        self.qty_var, self.size_var, self.wish_var = tk.StringVar(value="1"), tk.StringVar(), tk.StringVar()
        ttk.Label(pf, text="Порций:").grid(row=1, column=0, sticky="w")
        ttk.Spinbox(pf, from_=1, to=50, textvariable=self.qty_var, width=5).grid(row=1, column=1, sticky="w")
        ttk.Label(pf, text="Размер:").grid(row=1, column=2, sticky="w")
        self.size_cb = ttk.Combobox(pf, textvariable=self.size_var, state="disabled", width=16,
                                    values=[f"{k} (×{v})" for k, v in SIZES.items()])
        self.size_cb.grid(row=1, column=3, sticky="w")
        af = ttk.LabelFrame(pf, text="Дополнительные ингредиенты", padding=3)
        af.grid(row=2, column=0, columnspan=4, sticky="ew", pady=3)
        self.addon_vars = {}
        for i, (n, p) in enumerate(ADDONS.items()):
            v = tk.BooleanVar()
            ttk.Checkbutton(af, text=f"{n} +{money(p)}", variable=v).grid(row=i // 3, column=i % 3, sticky="w", padx=4)
            self.addon_vars[n] = v
        ttk.Label(pf, text="Пожелания:").grid(row=3, column=0, sticky="w")
        ttk.Entry(pf, textvariable=self.wish_var, width=40).grid(row=3, column=1, columnspan=3, sticky="w")
        ttk.Button(pf, text="Добавить в корзину", command=self.add_to_cart).grid(row=4, column=0, columnspan=4, sticky="ew", pady=4)

        # ---- корзина
        cf = ttk.LabelFrame(tab, text="Корзина", padding=4)
        cf.grid(row=0, column=1, sticky="nsew")
        cf.columnconfigure(0, weight=1)
        cf.rowconfigure(0, weight=1)
        f, self.cart_tree = make_tree(cf, [("dish", "Блюдо"), ("qty", "Кол-во"), ("addons", "Добавки"),
                                           ("unit", "Цена за ед."), ("cost", "Стоимость")], [150, 55, 140, 85, 90], 8)
        f.grid(row=0, column=0, sticky="nsew")
        cb = ttk.Frame(cf)
        cb.grid(row=1, column=0, sticky="ew", pady=3)
        self.new_qty = tk.StringVar(value="1")
        ttk.Spinbox(cb, from_=1, to=50, textvariable=self.new_qty, width=4).pack(side="left")
        ttk.Button(cb, text="Изменить кол-во", command=self.change_qty).pack(side="left", padx=2)
        ttk.Button(cb, text="Удалить позицию", command=self.remove_item).pack(side="left", padx=2)
        ttk.Button(cb, text="Очистить корзину", command=self.clear_cart).pack(side="left", padx=2)
        self.calc_var = tk.StringVar()
        ttk.Label(cf, textvariable=self.calc_var, justify="left", font=("Segoe UI", 10)).grid(row=2, column=0, sticky="w")

        # ---- клиент и оформление
        of = ttk.LabelFrame(tab, text="Оформление заказа", padding=4)
        of.grid(row=1, column=1, sticky="nsew", pady=(4, 0))
        self.cv = {k: tk.StringVar() for k in ("name", "phone", "email", "address", "promo")}
        for i, (t, k) in enumerate([("Ф. И. О.", "name"), ("Телефон", "phone"), ("Эл. почта", "email"),
                                    ("Адрес доставки", "address"), ("Промокод", "promo")]):
            ttk.Label(of, text=t).grid(row=i, column=0, sticky="w")
            ttk.Entry(of, textvariable=self.cv[k], width=30).grid(row=i, column=1, columnspan=2, sticky="w", pady=1)
        self.cv["promo"].trace_add("write", lambda *a: self.recalc())
        ttk.Label(of, text="Комментарий").grid(row=5, column=0, sticky="nw")
        self.comment = tk.Text(of, width=30, height=2)
        self.comment.grid(row=5, column=1, columnspan=2, sticky="w")
        self.delivery_var, self.payment_var = tk.StringVar(), tk.StringVar()
        df = ttk.LabelFrame(of, text="Способ получения", padding=2)
        df.grid(row=6, column=0, columnspan=2, sticky="nsew", pady=2)
        for d, c in DELIVERY.items():
            ttk.Radiobutton(df, text=f"{d}" + (f" (+{money(c)})" if c else ""), value=d,
                            variable=self.delivery_var, command=self.recalc).pack(anchor="w")
        pf2 = ttk.LabelFrame(of, text="Способ оплаты", padding=2)
        pf2.grid(row=6, column=2, sticky="nsew", pady=2, padx=(4, 0))
        for p in PAYMENTS:
            ttk.Radiobutton(pf2, text=p, value=p, variable=self.payment_var).pack(anchor="w")
        bb = ttk.Frame(of)
        bb.grid(row=7, column=0, columnspan=3, sticky="ew")
        self.order_btn = ttk.Button(bb, text="Оформить заказ", command=self.place_order)
        self.order_btn.pack(side="left", expand=True, fill="x")
        ttk.Button(bb, text="Очистить форму", command=self.clear_form).pack(side="left", expand=True, fill="x")

        # ---- оформленные заказы
        tab2 = ttk.Frame(nb, padding=4)
        nb.add(tab2, text="Оформленные заказы")
        tab2.columnconfigure(0, weight=1)
        tab2.rowconfigure(1, weight=1)
        ab = ttk.Frame(tab2)
        ab.grid(row=0, column=0, sticky="ew", pady=3)
        ttk.Button(ab, text="Подробности", command=self.show_details).pack(side="left", padx=2)
        ttk.Button(ab, text="Изменить заказ", command=self.edit_order).pack(side="left", padx=2)
        ttk.Button(ab, text="Отменить заказ", command=self.cancel_order).pack(side="left", padx=2)
        ttk.Button(ab, text="Удалить запись", command=self.delete_order).pack(side="left", padx=2)
        ttk.Label(ab, text="   Статус:").pack(side="left")
        self.status_var = tk.StringVar()
        ttk.Combobox(ab, textvariable=self.status_var, values=STATUSES, state="readonly", width=16).pack(side="left", padx=2)
        ttk.Button(ab, text="Изменить статус", command=self.change_status).pack(side="left", padx=2)
        f, self.ord_tree = make_tree(tab2, [("number", "Номер"), ("name", "Клиент"), ("items", "Состав заказа"),
                                            ("delivery", "Получение"), ("payment", "Оплата"), ("total", "Сумма"),
                                            ("status", "Статус")], [110, 180, 420, 150, 140, 100, 120], 20)
        f.grid(row=1, column=0, sticky="nsew")
        self.ord_tree.tag_configure("cancel", foreground="gray")
        self.ord_tree.bind("<Double-1>", lambda e: self.show_details())

    # ============================================================== меню
    def reset_menu(self):
        self.q.set("")
        self.f_cat.set("Все")
        self.f_price.set("")
        self.only_avail.set(False)
        self.refresh_menu()

    def refresh_menu(self):
        q = self.q.get().strip().lower()
        try:
            max_price = float(self.f_price.get().replace(",", ".")) if self.f_price.get().strip() else None
        except ValueError:
            max_price = None
        self.menu_tree.delete(*self.menu_tree.get_children())
        for i, m in enumerate(self.menu):
            if q and q not in m["name"].lower():
                continue
            if self.f_cat.get() != "Все" and m["category"] != self.f_cat.get():
                continue
            if max_price is not None and m["price"] > max_price:
                continue
            if self.only_avail.get() and not m["available"]:
                continue
            self.menu_tree.insert("", "end", iid=str(i), tags=() if m["available"] else ("na",), values=(
                m["name"], m["category"], money(m["price"]), f"{m['time']} мин",
                "Есть" if m["available"] else "Нет"))

    def selected_dish(self):
        sel = self.menu_tree.selection()
        return self.menu[int(sel[0])] if sel else None

    def on_dish(self):
        m = self.selected_dish()
        if not m:
            return
        self.dish_var.set(f"{m['name']} — {money(m['price'])}" + ("" if m["available"] else " (нет в наличии)"))
        if m["sizes"]:
            self.size_cb.configure(state="readonly")
            self.size_cb.current(0)
        else:
            self.size_var.set("")
            self.size_cb.configure(state="disabled")

    # ============================================================ корзина
    def add_to_cart(self):
        m = self.selected_dish()
        if not m:
            messagebox.showerror("Ошибка", "Выберите блюдо в меню.")
            return
        if not m["available"]:
            messagebox.showerror("Ошибка", f"Блюдо «{m['name']}» сейчас недоступно.")
            return
        try:
            qty = int(self.qty_var.get())
            if qty <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Количество порций должно быть целым положительным числом.")
            return
        size = self.size_var.get().split(" (")[0] if m["sizes"] else ""
        addons = [n for n, v in self.addon_vars.items() if v.get()]
        unit_dish = m["price"] * SIZES.get(size, 1.0)
        unit_addons = sum(ADDONS[a] for a in addons)
        item = {"dish": m["name"], "size": size, "addons": addons, "wish": self.wish_var.get().strip(),
                "qty": qty, "unit_dish": unit_dish, "unit_addons": unit_addons}
        same = next((c for c in self.cart if c["dish"] == item["dish"] and c["size"] == size
                     and c["addons"] == addons and c["wish"] == item["wish"]), None)
        if same:
            same["qty"] += qty  # одинаковые блюда объединяются в одну строку
        else:
            self.cart.append(item)
        self.qty_var.set("1")
        self.wish_var.set("")
        for v in self.addon_vars.values():
            v.set(False)
        self.refresh_cart()

    def selected_item(self):
        sel = self.cart_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите позицию в корзине.")
            return None
        return int(sel[0])

    def change_qty(self):
        i = self.selected_item()
        if i is None:
            return
        try:
            q = int(self.new_qty.get())
            if q <= 0:
                raise ValueError
        except ValueError:
            messagebox.showerror("Ошибка", "Количество должно быть целым положительным числом.")
            return
        self.cart[i]["qty"] = q
        self.refresh_cart()

    def remove_item(self):
        i = self.selected_item()
        if i is not None:
            del self.cart[i]
            self.refresh_cart()

    def clear_cart(self, ask=True):
        if not self.cart:
            return
        if not ask or messagebox.askyesno("Очистка корзины", "Удалить все позиции из корзины?"):
            self.cart.clear()
            self.refresh_cart()

    @staticmethod
    def item_title(c):
        return c["dish"] + (f" ({c['size'].lower()})" if c["size"] else "")

    def refresh_cart(self):
        self.cart_tree.delete(*self.cart_tree.get_children())
        for i, c in enumerate(self.cart):
            unit = c["unit_dish"] + c["unit_addons"]
            self.cart_tree.insert("", "end", iid=str(i), values=(
                self.item_title(c), c["qty"], ", ".join(c["addons"]) or "—", money(unit), money(unit * c["qty"])))
        self.recalc()

    def totals(self):
        dishes = sum(c["unit_dish"] * c["qty"] for c in self.cart)
        addons = sum(c["unit_addons"] * c["qty"] for c in self.cart)
        delivery = DELIVERY.get(self.delivery_var.get(), 0) if self.cart else 0
        sub = dishes + addons
        rate = 0.10 if sub >= 20000 else 0.05 if sub >= 10000 else 0.0
        promo = self.cv["promo"].get().strip().upper()
        promo_ok = promo in PROMO
        if promo_ok:
            rate += PROMO[promo]
        discount = sub * rate
        return dishes, addons, delivery, discount, sub + delivery - discount, rate, promo, promo_ok

    def recalc(self):
        dishes, addons, delivery, discount, total, rate, promo, ok = self.totals()
        promo_line = "" if not promo else ("\nПромокод принят: +5%" if ok else "\nПромокод не найден")
        self.calc_var.set(f"Блюда: {money(dishes)}\nДобавки: {money(addons)}\nДоставка: {money(delivery)}\n"
                          f"Скидка {rate * 100:.0f}%: −{money(discount)}{promo_line}\nИТОГО: {money(total)}")

    # ========================================================== оформление
    def validate(self):
        d = {k: v.get().strip() for k, v in self.cv.items()}
        d["phone"] = re.sub(r"[\s\-()]", "", d["phone"])
        if len(d["name"].split()) < 2 or not re.fullmatch(r"[A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүІі\s\-.]+", d["name"]):
            raise ValueError("Введите Ф. И. О. (минимум фамилия и имя, только буквы).")
        if not re.fullmatch(r"(\+7|8)\d{10}", d["phone"]):
            raise ValueError("Телефон: формат +7XXXXXXXXXX или 8XXXXXXXXXX.")
        if d["email"] and not re.fullmatch(r"[\w.+-]+@[\w-]+(\.[\w-]+)+", d["email"]):
            raise ValueError("Неверный адрес электронной почты.")
        if not self.cart:
            raise ValueError("Корзина пуста.")
        if not self.delivery_var.get():
            raise ValueError("Выберите способ получения.")
        if not self.payment_var.get():
            raise ValueError("Выберите способ оплаты.")
        if self.delivery_var.get() == "Доставка курьером" and len(d["address"]) < 5:
            raise ValueError("Для доставки укажите адрес.")
        if d["promo"] and d["promo"].upper() not in PROMO:
            raise ValueError("Промокод недействителен.")
        return d

    def next_number(self):
        nums = [int(o["number"].split("-")[-1]) for o in self.orders if o["number"].split("-")[-1].isdigit()]
        return f"FD-{max(nums, default=0) + 1:05d}"

    def place_order(self):
        try:
            d = self.validate()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        dishes, addons, delivery, discount, total, *_ = self.totals()
        rec = dict(d, comment=self.comment.get("1.0", "end").strip(), items=[dict(c) for c in self.cart],
                   delivery=self.delivery_var.get(), payment=self.payment_var.get(), promo=d["promo"].upper(),
                   dishes=dishes, addons=addons, delivery_cost=delivery, discount=discount, total=total)
        if self.editing:
            self.editing.update(rec)
            msg = f"Заказ {self.editing['number']} изменён.\nСумма: {money(total)}"
        else:
            rec.update(number=self.next_number(), created=f"{datetime.now():%d.%m.%Y %H:%M}", status="Новый")
            self.orders.append(rec)
            msg = f"Заказ {rec['number']} оформлен!\nСумма к оплате: {money(total)}"
        self.save_data()
        self.refresh_orders()
        messagebox.showinfo("Успех", msg)
        self.clear_form()

    def clear_form(self):
        for v in self.cv.values():
            v.set("")
        self.comment.delete("1.0", "end")
        self.delivery_var.set("")
        self.payment_var.set("")
        self.cart.clear()
        self.editing = None
        self.order_btn.configure(text="Оформить заказ")
        self.refresh_cart()

    # ============================================================ заказы
    def composition(self, o):
        return "; ".join(f"{self.item_title(c)} ×{c['qty']}" + (f" + {', '.join(c['addons'])}" if c["addons"] else "")
                         for c in o["items"])

    def refresh_orders(self):
        self.ord_tree.delete(*self.ord_tree.get_children())
        for o in reversed(self.orders):
            self.ord_tree.insert("", "end", iid=o["number"], tags=("cancel",) if o["status"] == "Отменён" else (),
                                 values=(o["number"], o["name"], self.composition(o), o["delivery"], o["payment"],
                                         money(o["total"]), o["status"]))

    def selected_order(self):
        sel = self.ord_tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите заказ в таблице.")
            return None
        return next((o for o in self.orders if o["number"] == sel[0]), None)

    def change_status(self):
        o = self.selected_order()
        if not o:
            return
        if not self.status_var.get():
            messagebox.showerror("Ошибка", "Выберите статус.")
            return
        if self.status_var.get() == "Передан курьеру" and o["delivery"] != "Доставка курьером":
            messagebox.showerror("Ошибка", "Этот заказ без доставки курьером.")
            return
        o["status"] = self.status_var.get()
        self.save_data()
        self.refresh_orders()

    def cancel_order(self):
        o = self.selected_order()
        if not o:
            return
        if o["status"] in ("Доставлен", "Отменён"):
            messagebox.showerror("Ошибка", f"Заказ уже в статусе «{o['status']}».")
            return
        if messagebox.askyesno("Отмена", f"Отменить заказ {o['number']}?"):
            o["status"] = "Отменён"
            self.save_data()
            self.refresh_orders()

    def delete_order(self):
        o = self.selected_order()
        if o and messagebox.askyesno("Удаление", f"Удалить запись о заказе {o['number']}?"):
            self.orders.remove(o)
            self.save_data()
            self.refresh_orders()

    def edit_order(self):
        o = self.selected_order()
        if not o:
            return
        if o["status"] not in ("Новый", "Готовится"):
            messagebox.showerror("Ошибка", "Изменять можно только новые и готовящиеся заказы.")
            return
        self.clear_form()
        for k in ("name", "phone", "email", "address", "promo"):
            self.cv[k].set(o[k])
        self.comment.insert("1.0", o["comment"])
        self.delivery_var.set(o["delivery"])
        self.payment_var.set(o["payment"])
        self.cart = [dict(c) for c in o["items"]]
        self.editing = o
        self.order_btn.configure(text=f"Сохранить заказ {o['number']}")
        self.refresh_cart()
        self.nb.select(0)

    def show_details(self):
        o = self.selected_order()
        if not o:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Чек {o['number']}")
        win.geometry("480x520")
        lines = [f"ЭЛЕКТРОННЫЙ ЧЕК № {o['number']}", f"Дата: {o['created']}", f"Статус: {o['status']}", "",
                 f"Клиент: {o['name']}", f"Телефон: {o['phone']}", f"Почта: {o['email'] or '—'}",
                 f"Получение: {o['delivery']}", f"Адрес: {o['address'] or '—'}", f"Оплата: {o['payment']}",
                 f"Комментарий: {o['comment'] or '—'}", "", "СОСТАВ:"]
        for c in o["items"]:
            unit = c["unit_dish"] + c["unit_addons"]
            lines.append(f"  {self.item_title(c)} × {c['qty']} = {money(unit * c['qty'])}")
            if c["addons"]:
                lines.append(f"     добавки: {', '.join(c['addons'])}")
            if c["wish"]:
                lines.append(f"     пожелание: {c['wish']}")
        lines += ["", f"Блюда: {money(o['dishes'])}", f"Добавки: {money(o['addons'])}",
                  f"Доставка: {money(o['delivery_cost'])}",
                  f"Скидка: −{money(o['discount'])}" + (f" (промокод {o['promo']})" if o["promo"] else ""),
                  f"ИТОГО: {money(o['total'])}"]
        txt = tk.Text(win, font=("Consolas", 10), wrap="word")
        txt.insert("1.0", "\n".join(lines))
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True, padx=6, pady=6)


if __name__ == "__main__":
    root = tk.Tk()
    FoodApp(root)
    root.mainloop()
