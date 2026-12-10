"""Практическое задание «Электронная очередь» (Tkinter)."""
import csv
import os
import re
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox

BASE = os.path.dirname(os.path.abspath(__file__))
QUEUE_FILE = os.path.join(BASE, "queue.csv")
HISTORY_FILE = os.path.join(BASE, "history.csv")
TIME_FMT = "%d.%m.%Y %H:%M:%S"

# услуга -> буква талона
SERVICES = {"Консультация": "A", "Поддержка": "A", "Получение документов": "B",
            "Подача заявления": "C", "Оплата": "D", "Другие услуги": "D"}
PRIORITIES = ["Обычный", "Льготный", "Предварительная запись"]
PRIORITY_RANK = {"Льготный": 0, "Предварительная запись": 1, "Обычный": 2}
STATUSES = ["Ожидает", "Вызван", "Обслуживается", "Завершён", "Отменён"]
ACTIVE = ("Ожидает", "Вызван", "Обслуживается")
WINDOWS = ["Окно №1", "Окно №2", "Окно №3", "Окно №4"]
DEFAULT_SERVICE_MIN = 5.0  # среднее время обслуживания, пока нет истории
FIELDS = ["ticket", "name", "phone", "service", "priority", "reg_time", "status", "window",
          "call_time", "start_time", "end_time", "wait_min", "serve_min"]


def now():
    return datetime.now().strftime(TIME_FMT)


def minutes(t1, t2):
    return round((datetime.strptime(t2, TIME_FMT) - datetime.strptime(t1, TIME_FMT)).total_seconds() / 60, 1)


def norm_phone(p):
    return re.sub(r"[\s\-()]", "", p)


def make_tree(parent, cols, widths, height=10):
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


class QueueApp:
    def __init__(self, root):
        self.root = root
        root.title("Электронная очередь")
        root.geometry("1150x760")
        root.minsize(900, 650)
        self.queue, self.history = [], []
        self.build_ui()
        self.load_data()
        self.refresh()
        self.tick()

    # ================================================================ UI
    def build_ui(self):
        main = ttk.Frame(self.root, padding=6)
        main.pack(fill="both", expand=True)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(1, weight=1)

        # ---- регистрация
        reg = ttk.LabelFrame(main, text="Регистрация посетителя", padding=6)
        reg.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.name_var, self.phone_var = tk.StringVar(), tk.StringVar()
        self.service_var, self.priority_var = tk.StringVar(), tk.StringVar(value="Обычный")
        self.clock_var = tk.StringVar()
        ttk.Label(reg, text="Ф.И.О.").grid(row=0, column=0, sticky="w")
        ttk.Entry(reg, textvariable=self.name_var, width=28).grid(row=0, column=1, pady=1)
        ttk.Label(reg, text="Телефон").grid(row=1, column=0, sticky="w")
        ttk.Entry(reg, textvariable=self.phone_var, width=28).grid(row=1, column=1, pady=1)
        ttk.Label(reg, text="Услуга").grid(row=2, column=0, sticky="w")
        ttk.Combobox(reg, textvariable=self.service_var, values=list(SERVICES), state="readonly",
                     width=26).grid(row=2, column=1, pady=1)
        ttk.Label(reg, text="Приоритет").grid(row=3, column=0, sticky="w")
        ttk.Combobox(reg, textvariable=self.priority_var, values=PRIORITIES, state="readonly",
                     width=26).grid(row=3, column=1, pady=1)
        ttk.Label(reg, text="Время регистрации").grid(row=4, column=0, sticky="w")
        ttk.Label(reg, textvariable=self.clock_var).grid(row=4, column=1, sticky="w")
        ttk.Button(reg, text="Получить талон", command=self.get_ticket).grid(row=5, column=0, columnspan=2,
                                                                              sticky="ew", pady=6)

        # ---- обслуживание
        srv = ttk.LabelFrame(main, text="Обслуживание", padding=6)
        srv.grid(row=0, column=1, sticky="nsew")
        self.window_var = tk.StringVar(value=WINDOWS[0])
        ttk.Label(srv, text="Окно:").grid(row=0, column=0, sticky="w")
        ttk.Combobox(srv, textvariable=self.window_var, values=WINDOWS, state="readonly",
                     width=12).grid(row=0, column=1, sticky="w")
        ttk.Button(srv, text="Вызвать следующего", command=self.call_next).grid(row=1, column=0, sticky="ew", pady=2)
        ttk.Button(srv, text="Начать обслуживание", command=self.start_service).grid(row=1, column=1, sticky="ew", padx=2)
        ttk.Button(srv, text="Завершить обслуживание", command=self.finish_service).grid(row=2, column=0, sticky="ew")
        ttk.Button(srv, text="Отменить талон", command=self.cancel_ticket).grid(row=2, column=1, sticky="ew", padx=2)
        ttk.Button(srv, text="История обслуживания", command=self.show_history).grid(row=3, column=0, sticky="ew", pady=2)
        ttk.Button(srv, text="Удалить завершённые", command=self.clear_done).grid(row=3, column=1, sticky="ew", padx=2)
        self.windows_var = tk.StringVar()
        ttk.Label(srv, textvariable=self.windows_var, justify="left").grid(row=0, column=2, rowspan=4, sticky="nw", padx=12)
        st = ttk.LabelFrame(srv, text="Статистика", padding=4)
        st.grid(row=0, column=3, rowspan=4, sticky="nsew", padx=4)
        self.stats_var = tk.StringVar()
        ttk.Label(st, textvariable=self.stats_var, justify="left").pack(anchor="w")

        # ---- очередь
        qf = ttk.LabelFrame(main, text="Текущая очередь", padding=6)
        qf.grid(row=1, column=0, columnspan=2, sticky="nsew", pady=(6, 0))
        qf.columnconfigure(0, weight=1)
        qf.rowconfigure(1, weight=1)
        bar = ttk.Frame(qf)
        bar.grid(row=0, column=0, sticky="ew")
        self.q = tk.StringVar()
        self.f_service, self.f_priority = tk.StringVar(value="Все"), tk.StringVar(value="Все")
        self.f_status, self.f_window = tk.StringVar(value="Все"), tk.StringVar(value="Все")
        self.sort_var = tk.StringVar(value="Очередь вызова")
        widgets = [("Поиск:", ttk.Entry(bar, textvariable=self.q, width=16)),
                   ("Услуга:", ttk.Combobox(bar, textvariable=self.f_service, values=["Все"] + list(SERVICES), state="readonly", width=18)),
                   ("Приоритет:", ttk.Combobox(bar, textvariable=self.f_priority, values=["Все"] + PRIORITIES, state="readonly", width=12)),
                   ("Статус:", ttk.Combobox(bar, textvariable=self.f_status, values=["Все"] + list(ACTIVE), state="readonly", width=13)),
                   ("Окно:", ttk.Combobox(bar, textvariable=self.f_window, values=["Все"] + WINDOWS, state="readonly", width=9)),
                   ("Сортировка:", ttk.Combobox(bar, textvariable=self.sort_var, state="readonly", width=15,
                                                values=["Очередь вызова", "Талон", "Время регистрации", "Приоритет", "Статус"]))]
        for t, w in widgets:
            ttk.Label(bar, text=t).pack(side="left", padx=(4, 1))
            w.pack(side="left")
        ttk.Button(bar, text="Сброс", command=self.reset_filters).pack(side="left", padx=4)
        for v in (self.q, self.f_service, self.f_priority, self.f_status, self.f_window, self.sort_var):
            v.trace_add("write", lambda *a: self.refresh())
        cols = [("ticket", "Талон"), ("name", "Ф.И.О."), ("phone", "Телефон"), ("service", "Услуга"),
                ("priority", "Приоритет"), ("reg_time", "Время регистрации"), ("status", "Статус"), ("window", "Окно")]
        f, self.tree = make_tree(qf, cols, [70, 200, 120, 160, 150, 150, 110, 80])
        f.grid(row=1, column=0, sticky="nsew", pady=4)
        self.tree.tag_configure("called", background="#fff3b0")
        self.tree.tag_configure("serving", background="#c8f7c5")
        self.tree.tag_configure("priority", foreground="#0050b3")

    def tick(self):
        self.clock_var.set(now())
        self.root.after(1000, self.tick)

    # ============================================================ данные
    def read_csv(self, path):
        rows = []
        if not os.path.exists(path):
            return rows
        try:
            with open(path, encoding="utf-8-sig", newline="") as fh:
                for r in csv.DictReader(fh):
                    if r.get("ticket") and r.get("status") in STATUSES and r.get("reg_time"):
                        try:
                            datetime.strptime(r["reg_time"], TIME_FMT)
                        except ValueError:
                            continue
                        rows.append({k: r.get(k) or "" for k in FIELDS})
        except (OSError, csv.Error, UnicodeDecodeError) as err:
            messagebox.showerror("Ошибка чтения", f"Файл {os.path.basename(path)} повреждён:\n{err}")
        return rows

    def load_data(self):
        self.queue = [r for r in self.read_csv(QUEUE_FILE) if r["status"] in ACTIVE]
        self.history = [r for r in self.read_csv(HISTORY_FILE) if r["status"] not in ACTIVE]

    def save_data(self):
        try:
            for path, rows in ((QUEUE_FILE, self.queue), (HISTORY_FILE, self.history)):
                with open(path, "w", encoding="utf-8-sig", newline="") as fh:
                    w = csv.DictWriter(fh, fieldnames=FIELDS)
                    w.writeheader()
                    w.writerows(rows)
        except OSError as err:
            messagebox.showerror("Ошибка записи", str(err))

    # ============================================================ логика
    def next_number(self, letter):
        nums = [int(r["ticket"][1:]) for r in self.queue + self.history
                if r["ticket"].startswith(letter) and r["ticket"][1:].isdigit()]
        return f"{letter}{max(nums, default=0) + 1:03d}"

    def call_order(self, rows=None):
        """Порядок вызова: льготные раньше, внутри категории — по времени регистрации."""
        rows = [r for r in (self.queue if rows is None else rows) if r["status"] == "Ожидает"]
        return sorted(rows, key=lambda r: (PRIORITY_RANK[r["priority"]],
                                           datetime.strptime(r["reg_time"], TIME_FMT)))

    def avg_service(self):
        vals = [float(r["serve_min"]) for r in self.history if r["status"] == "Завершён" and r["serve_min"]]
        return sum(vals) / len(vals) if vals else DEFAULT_SERVICE_MIN

    def get_ticket(self):
        name = " ".join(self.name_var.get().split())
        phone = norm_phone(self.phone_var.get().strip())
        service, priority = self.service_var.get(), self.priority_var.get()
        if len(name) < 3 or not re.fullmatch(r"[A-Za-zА-Яа-яЁёӘәҒғҚқҢңӨөҰұҮүҺһІі\s\-.]+", name):
            messagebox.showerror("Ошибка", "Введите корректное Ф.И.О. (только буквы, не короче 3 символов).")
            return
        if not re.fullmatch(r"(\+7|8)\d{10}", phone):
            messagebox.showerror("Ошибка", "Телефон должен быть в формате +7XXXXXXXXXX или 8XXXXXXXXXX.")
            return
        if service not in SERVICES:
            messagebox.showerror("Ошибка", "Выберите услугу.")
            return
        if priority not in PRIORITIES:
            messagebox.showerror("Ошибка", "Выберите приоритет.")
            return
        tail = phone[-10:]
        if any(norm_phone(r["phone"])[-10:] == tail or r["name"].lower() == name.lower() for r in self.queue):
            messagebox.showerror("Ошибка", "У этого посетителя уже есть активный талон.")
            return
        t = {k: "" for k in FIELDS}
        t.update(ticket=self.next_number(SERVICES[service]), name=name, phone=phone, service=service,
                 priority=priority, reg_time=now(), status="Ожидает")
        self.queue.append(t)
        self.save_data()
        self.refresh()
        order = self.call_order()
        ahead = order.index(t)
        self.ticket_window(t, ahead)
        self.name_var.set("")
        self.phone_var.set("")
        self.service_var.set("")
        self.priority_var.set("Обычный")

    def ticket_window(self, t, ahead):
        win = tk.Toplevel(self.root)
        win.title("Ваш талон")
        win.geometry("340x300")
        ttk.Label(win, text=t["ticket"], font=("Segoe UI", 36, "bold")).pack(pady=8)
        wait = ahead * self.avg_service()
        ttk.Label(win, justify="left", text=(
            f"Ф.И.О.: {t['name']}\nУслуга: {t['service']}\nПриоритет: {t['priority']}\n"
            f"Время: {t['reg_time']}\nЛюдей впереди: {ahead}\n"
            f"Ожидаемое время: ~{wait:.0f} мин")).pack(padx=12, anchor="w")
        ttk.Button(win, text="OK", command=win.destroy).pack(pady=10)

    def window_ticket(self, window):
        return next((r for r in self.queue if r["window"] == window and r["status"] in ("Вызван", "Обслуживается")), None)

    def call_next(self):
        window = self.window_var.get()
        busy = self.window_ticket(window)
        if busy:
            messagebox.showerror("Окно занято", f"{window} уже работает с талоном {busy['ticket']}.\n"
                                 "Сначала завершите обслуживание.")
            return
        order = self.call_order()
        if not order:
            messagebox.showinfo("Очередь", "Очередь пуста — нет ожидающих посетителей.")
            return
        t = order[0]
        t.update(status="Вызван", window=window, call_time=now())
        self.save_data()
        self.refresh()
        win = tk.Toplevel(self.root)
        win.title("Вызов")
        win.geometry("360x200")
        ttk.Label(win, text=t["ticket"], font=("Segoe UI", 40, "bold")).pack(pady=6)
        ttk.Label(win, text=f"{t['name']}\nпроходите в {window}", font=("Segoe UI", 12),
                  justify="center").pack()
        self.root.bell()
        win.after(8000, lambda: win.winfo_exists() and win.destroy())

    def start_service(self):
        t = self.window_ticket(self.window_var.get())
        if not t:
            messagebox.showerror("Ошибка", f"В {self.window_var.get()} нет вызванного посетителя.")
            return
        if t["status"] == "Обслуживается":
            messagebox.showinfo("Обслуживание", f"Талон {t['ticket']} уже обслуживается.")
            return
        t.update(status="Обслуживается", start_time=now())
        self.save_data()
        self.refresh()

    def finish_service(self):
        t = self.window_ticket(self.window_var.get())
        if not t:
            messagebox.showerror("Ошибка", f"{self.window_var.get()} никого не обслуживает.")
            return
        if t["status"] != "Обслуживается":
            messagebox.showerror("Ошибка", "Сначала начните обслуживание.")
            return
        t.update(status="Завершён", end_time=now())
        try:
            t["wait_min"] = str(minutes(t["reg_time"], t["call_time"]))
            t["serve_min"] = str(minutes(t["start_time"], t["end_time"]))
        except ValueError:  # повреждённое время в файле
            t["wait_min"] = t["serve_min"] = "0"
        self.queue.remove(t)
        self.history.append(t)
        self.save_data()
        self.refresh()
        messagebox.showinfo("Готово", f"Талон {t['ticket']} обслужен.\nОжидание: {t['wait_min']} мин, "
                            f"обслуживание: {t['serve_min']} мин.")

    def cancel_ticket(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите талон в таблице очереди.")
            return
        t = next((r for r in self.queue if r["ticket"] == sel[0]), None)
        if not t:
            return
        if t["status"] == "Обслуживается":
            messagebox.showerror("Ошибка", "Нельзя отменить талон во время обслуживания.")
            return
        if messagebox.askyesno("Отмена талона", f"Отменить талон {t['ticket']} ({t['name']})?"):
            t.update(status="Отменён", end_time=now())
            self.queue.remove(t)
            self.history.append(t)
            self.save_data()
            self.refresh()

    def clear_done(self):
        if not self.history:
            messagebox.showinfo("История", "Нет завершённых записей.")
            return
        if messagebox.askyesno("Удаление", f"Удалить завершённые и отменённые записи ({len(self.history)})?"):
            self.history.clear()
            self.save_data()
            self.refresh()

    def reset_filters(self):
        self.q.set("")
        for v in (self.f_service, self.f_priority, self.f_status, self.f_window):
            v.set("Все")
        self.sort_var.set("Очередь вызова")

    # ======================================================= отображение
    def apply_filters(self, rows):
        q = self.q.get().strip().lower()
        if q:
            rows = [r for r in rows if q in r["name"].lower() or q in r["phone"] or q in r["ticket"].lower()]
        for var, key in ((self.f_service, "service"), (self.f_priority, "priority"),
                         (self.f_status, "status"), (self.f_window, "window")):
            if var.get() != "Все":
                rows = [r for r in rows if r[key] == var.get()]
        return rows

    def sort_rows(self, rows):
        mode = self.sort_var.get()
        if mode == "Очередь вызова":
            active = [r for r in rows if r["status"] != "Ожидает"]
            return active + self.call_order(rows) if any(r["status"] == "Ожидает" for r in rows) else active
        key = {"Талон": lambda r: r["ticket"],
               "Время регистрации": lambda r: datetime.strptime(r["reg_time"], TIME_FMT),
               "Приоритет": lambda r: PRIORITY_RANK.get(r["priority"], 9),
               "Статус": lambda r: STATUSES.index(r["status"])}[mode]
        return sorted(rows, key=key)

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for r in self.sort_rows(self.apply_filters(list(self.queue))):
            tags = {"Вызван": ("called",), "Обслуживается": ("serving",)}.get(r["status"], ())
            if r["priority"] != "Обычный" and r["status"] == "Ожидает":
                tags = ("priority",)
            self.tree.insert("", "end", iid=r["ticket"], tags=tags, values=[r[k] for k in (
                "ticket", "name", "phone", "service", "priority", "reg_time", "status", "window")])
        lines = []
        for w in WINDOWS:
            t = self.window_ticket(w)
            lines.append(f"{w}: {t['ticket'] + ' — ' + t['status'].lower() if t else 'свободно'}")
        self.windows_var.set("\n".join(lines))
        done = [r for r in self.history if r["status"] == "Завершён"]
        waits = [float(r["wait_min"]) for r in done if r["wait_min"]]
        serves = [float(r["serve_min"]) for r in done if r["serve_min"]]
        self.stats_var.set(
            f"Ожидают: {sum(r['status'] == 'Ожидает' for r in self.queue)}\n"
            f"Вызваны: {sum(r['status'] == 'Вызван' for r in self.queue)}\n"
            f"Обслуживаются: {sum(r['status'] == 'Обслуживается' for r in self.queue)}\n"
            f"Завершено: {len(done)}\n"
            f"Отменено: {sum(r['status'] == 'Отменён' for r in self.history)}\n"
            f"Среднее ожидание: {sum(waits) / len(waits) if waits else 0:.1f} мин\n"
            f"Среднее обслуживание: {sum(serves) / len(serves) if serves else 0:.1f} мин")

    def show_history(self):
        win = tk.Toplevel(self.root)
        win.title("История обслуживания")
        win.geometry("1000x450")
        cols = [("ticket", "Талон"), ("name", "Ф.И.О."), ("service", "Услуга"), ("priority", "Приоритет"),
                ("window", "Окно"), ("reg_time", "Регистрация"), ("call_time", "Вызов"),
                ("end_time", "Окончание"), ("wait_min", "Ожидание, мин"), ("serve_min", "Обслуж., мин"),
                ("status", "Статус")]
        f, tree = make_tree(win, cols, [60, 170, 140, 120, 70, 140, 140, 140, 100, 100, 90])
        f.pack(fill="both", expand=True, padx=6, pady=6)
        for r in reversed(self.history):
            tree.insert("", "end", values=[r[k] for k, _ in cols])


if __name__ == "__main__":
    root = tk.Tk()
    QueueApp(root)
    root.mainloop()
