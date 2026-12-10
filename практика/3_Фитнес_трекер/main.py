"""Практическое задание «Фитнес-трекер» (Tkinter)."""
import csv
import os
import tkinter as tk
from collections import Counter
from datetime import date, datetime, timedelta
from tkinter import ttk, messagebox

BASE = os.path.dirname(os.path.abspath(__file__))
USER_FILE = os.path.join(BASE, "user.csv")
WORKOUTS_FILE = os.path.join(BASE, "workouts.csv")
DATE_FMT = "%d.%m.%Y"

GOALS = ["Снижение веса", "Набор мышечной массы", "Повышение выносливости", "Поддержание формы"]
TYPES = ["Бег", "Ходьба", "Плавание", "Велотренировка", "Силовая тренировка", "Растяжка", "Йога",
         "Другое"]
SEXES = ["Мужской", "Женский"]
USER_FIELDS = ["name", "age", "sex", "height", "weight", "goal", "weekly_goal"]
W_FIELDS = ["id", "date", "type", "exercise", "duration", "sets", "reps", "distance", "calories"]


def parse_date(s):
    return datetime.strptime(s.strip(), DATE_FMT).date()


def num(x):
    return str(int(x)) if float(x) == int(float(x)) else f"{float(x):.2f}"


def bmi_category(bmi):
    if bmi < 18.5:
        return "Недостаточная масса"
    if bmi < 25:
        return "Нормальная масса"
    if bmi < 30:
        return "Избыточная масса"
    return "Ожирение"


class FitnessApp:
    def __init__(self, root):
        self.root = root
        root.title("Фитнес-трекер")
        root.geometry("1150x740")
        root.minsize(900, 650)
        self.workouts = []
        self.user = {}
        self.editing_id = None
        self.sort_col, self.sort_desc = None, False
        self.build_ui()
        self.load_data()
        self.refresh()

    # ================================================================ UI
    def build_ui(self):
        main = ttk.Frame(self.root, padding=6)
        main.pack(fill="both", expand=True)
        main.columnconfigure(2, weight=1)
        main.rowconfigure(1, weight=1)

        # ---- пользователь
        uf = ttk.LabelFrame(main, text="Пользователь", padding=6)
        uf.grid(row=0, column=0, sticky="nsew", padx=(0, 6))
        self.uv = {k: tk.StringVar() for k in USER_FIELDS}
        rows = [("Ф.И.О.", "name", None), ("Возраст", "age", None), ("Пол", "sex", SEXES),
                ("Рост, см", "height", None), ("Вес, кг", "weight", None), ("Цель", "goal", GOALS),
                ("Тренировок в неделю", "weekly_goal", None)]
        for i, (t, k, vals) in enumerate(rows):
            ttk.Label(uf, text=t).grid(row=i, column=0, sticky="w", pady=1)
            if vals:
                ttk.Combobox(uf, textvariable=self.uv[k], values=vals, state="readonly", width=22).grid(row=i, column=1)
            else:
                ttk.Entry(uf, textvariable=self.uv[k], width=24).grid(row=i, column=1, pady=1)
        ttk.Button(uf, text="Сохранить пользователя", command=self.save_user).grid(row=7, column=0, columnspan=2, sticky="ew", pady=4)

        # ---- тренировка
        wf = ttk.LabelFrame(main, text="Тренировка", padding=6)
        wf.grid(row=0, column=1, sticky="nsew", padx=(0, 6))
        self.wv = {k: tk.StringVar() for k in W_FIELDS}
        rows = [("Дата (ДД.ММ.ГГГГ)", "date", None), ("Вид", "type", TYPES), ("Упражнение", "exercise", None),
                ("Продолжительность, мин", "duration", None), ("Подходы", "sets", None),
                ("Повторения", "reps", None), ("Расстояние, км", "distance", None), ("Калории", "calories", None)]
        for i, (t, k, vals) in enumerate(rows):
            ttk.Label(wf, text=t).grid(row=i, column=0, sticky="w", pady=1)
            if vals:
                ttk.Combobox(wf, textvariable=self.wv[k], values=vals, state="readonly", width=20).grid(row=i, column=1)
            else:
                ttk.Entry(wf, textvariable=self.wv[k], width=22).grid(row=i, column=1, pady=1)
        bf = ttk.Frame(wf)
        bf.grid(row=8, column=0, columnspan=2, sticky="ew", pady=4)
        self.add_btn = ttk.Button(bf, text="Добавить тренировку", command=self.add_workout)
        self.add_btn.pack(fill="x")
        self.save_btn = ttk.Button(bf, text="Сохранить изменения", command=self.save_edit, state="disabled")
        self.save_btn.pack(fill="x")
        ttk.Button(bf, text="Очистить форму", command=self.clear_form).pack(fill="x")
        self.clear_form()

        # ---- статистика
        sf = ttk.LabelFrame(main, text="Статистика", padding=6)
        sf.grid(row=0, column=2, sticky="nsew")
        self.stats_var = tk.StringVar()
        ttk.Label(sf, textvariable=self.stats_var, justify="left").pack(anchor="w")
        ttk.Label(sf, text="Недельная цель:").pack(anchor="w", pady=(8, 0))
        self.progress = ttk.Progressbar(sf, length=260, maximum=100)
        self.progress.pack(anchor="w", fill="x")
        self.progress_var = tk.StringVar()
        ttk.Label(sf, textvariable=self.progress_var).pack(anchor="w")
        ttk.Button(sf, text="Подробная статистика", command=self.show_stats).pack(fill="x", pady=(8, 2))
        ttk.Button(sf, text="Очистить историю", command=self.clear_history).pack(fill="x")

        # ---- таблица + поиск
        tf = ttk.LabelFrame(main, text="История тренировок", padding=6)
        tf.grid(row=1, column=0, columnspan=3, sticky="nsew", pady=(6, 0))
        tf.columnconfigure(0, weight=1)
        tf.rowconfigure(1, weight=1)
        bar = ttk.Frame(tf)
        bar.grid(row=0, column=0, sticky="ew")
        self.q = tk.StringVar()
        self.f_type = tk.StringVar(value="Все")
        self.f_from, self.f_to = tk.StringVar(), tk.StringVar()
        self.f_dur, self.f_cal = tk.StringVar(), tk.StringVar()
        self.sort_var = tk.StringVar(value="Дата")
        self.desc_var = tk.BooleanVar(value=True)
        items = [("Упражнение:", ttk.Entry(bar, textvariable=self.q, width=14)),
                 ("Вид:", ttk.Combobox(bar, textvariable=self.f_type, values=["Все"] + TYPES, state="readonly", width=16)),
                 ("Дата с:", ttk.Entry(bar, textvariable=self.f_from, width=10)),
                 ("по:", ttk.Entry(bar, textvariable=self.f_to, width=10)),
                 ("Мин. от:", ttk.Entry(bar, textvariable=self.f_dur, width=5)),
                 ("Ккал от:", ttk.Entry(bar, textvariable=self.f_cal, width=6)),
                 ("Сортировка:", ttk.Combobox(bar, textvariable=self.sort_var, state="readonly", width=15,
                                              values=["Дата", "Продолжительность", "Расстояние", "Калории"]))]
        for t, w in items:
            ttk.Label(bar, text=t).pack(side="left", padx=(4, 1))
            w.pack(side="left")
        ttk.Checkbutton(bar, text="убыв.", variable=self.desc_var, command=self.refresh).pack(side="left", padx=3)
        ttk.Button(bar, text="Применить", command=self.refresh).pack(side="left", padx=2)
        ttk.Button(bar, text="Сброс", command=self.reset_filters).pack(side="left")
        self.q.trace_add("write", lambda *a: self.refresh())
        self.f_type.trace_add("write", lambda *a: self.refresh())
        self.sort_var.trace_add("write", lambda *a: self.refresh())

        cols = [("id", "№"), ("date", "Дата"), ("type", "Вид"), ("exercise", "Упражнение"),
                ("duration", "Продолж., мин"), ("sets", "Подходы"), ("reps", "Повторения"),
                ("distance", "Расстояние, км"), ("calories", "Калории")]
        frame = ttk.Frame(tf)
        frame.grid(row=1, column=0, sticky="nsew", pady=4)
        self.tree = ttk.Treeview(frame, columns=[c[0] for c in cols], show="headings")
        for (k, t), w in zip(cols, [50, 95, 140, 200, 110, 80, 90, 120, 90]):
            self.tree.heading(k, text=t)
            self.tree.column(k, width=w, minwidth=40)
        vs = ttk.Scrollbar(frame, orient="vertical", command=self.tree.yview)
        hs = ttk.Scrollbar(frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        frame.rowconfigure(0, weight=1)
        frame.columnconfigure(0, weight=1)
        ab = ttk.Frame(tf)
        ab.grid(row=2, column=0, sticky="w")
        ttk.Button(ab, text="Редактировать", command=self.start_edit).pack(side="left", padx=2)
        ttk.Button(ab, text="Удалить", command=self.delete_workout).pack(side="left", padx=2)
        self.tree.bind("<Double-1>", lambda e: self.start_edit())

    # ============================================================ данные
    def load_data(self):
        try:
            if os.path.exists(USER_FILE):
                with open(USER_FILE, encoding="utf-8-sig", newline="") as fh:
                    rows = list(csv.DictReader(fh))
                if rows:
                    self.user = {k: rows[0].get(k, "") or "" for k in USER_FIELDS}
                    for k in USER_FIELDS:
                        self.uv[k].set(self.user[k])
        except (OSError, csv.Error) as err:
            messagebox.showerror("Ошибка", f"Файл пользователя повреждён:\n{err}")
        bad = 0
        try:
            if os.path.exists(WORKOUTS_FILE):
                with open(WORKOUTS_FILE, encoding="utf-8-sig", newline="") as fh:
                    for r in csv.DictReader(fh):
                        try:
                            parse_date(r["date"])
                            w = {"id": int(r["id"]), "date": r["date"], "type": r["type"],
                                 "exercise": r["exercise"]}
                            for k in ("duration", "sets", "reps", "distance", "calories"):
                                w[k] = float(r[k])
                            self.workouts.append(w)
                        except (ValueError, KeyError, TypeError, AttributeError):
                            bad += 1
        except (OSError, csv.Error) as err:
            messagebox.showerror("Ошибка", f"Файл тренировок повреждён:\n{err}")
        if bad:
            messagebox.showwarning("Повреждённые данные", f"Пропущено повреждённых записей: {bad}")

    def save_data(self):
        try:
            with open(USER_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=USER_FIELDS)
                w.writeheader()
                if self.user:
                    w.writerow(self.user)
            with open(WORKOUTS_FILE, "w", encoding="utf-8-sig", newline="") as fh:
                w = csv.DictWriter(fh, fieldnames=W_FIELDS)
                w.writeheader()
                w.writerows(self.workouts)
        except OSError as err:
            messagebox.showerror("Ошибка записи", str(err))

    # ============================================================= логика
    def save_user(self):
        d = {k: v.get().strip() for k, v in self.uv.items()}
        if not all(d.values()):
            messagebox.showerror("Ошибка", "Заполните все поля пользователя.")
            return
        try:
            age, h, wt, wg = int(d["age"]), float(d["height"].replace(",", ".")), \
                float(d["weight"].replace(",", ".")), int(d["weekly_goal"])
        except ValueError:
            messagebox.showerror("Ошибка", "Возраст, рост, вес и цель в неделю должны быть числами.")
            return
        if age <= 0 or h <= 0 or wt <= 0 or wg <= 0:
            messagebox.showerror("Ошибка", "Возраст, рост, вес и недельная цель должны быть положительными.")
            return
        if age > 120 or not 50 <= h <= 260 or wt > 400:
            messagebox.showerror("Ошибка", "Проверьте реалистичность возраста, роста (см) и веса.")
            return
        self.user = d
        self.save_data()
        self.refresh()
        messagebox.showinfo("Готово", "Данные пользователя сохранены.")

    def read_workout(self):
        d = {k: self.wv[k].get().strip().replace(",", ".") for k in W_FIELDS if k != "id"}
        if not d["date"] or not d["type"] or not d["exercise"] or not d["duration"]:
            raise ValueError("Заполните дату, вид, упражнение и продолжительность.")
        try:
            dt = parse_date(d["date"])
        except ValueError:
            raise ValueError("Неверная дата. Используйте формат ДД.ММ.ГГГГ.")
        if dt > date.today():
            raise ValueError("Дата тренировки не может быть в будущем.")
        try:
            for k in ("duration", "sets", "reps", "distance", "calories"):
                d[k] = float(d[k] or 0)
        except ValueError:
            raise ValueError("Числовые поля должны содержать числа.")
        if d["duration"] <= 0:
            raise ValueError("Продолжительность должна быть положительной.")
        if any(d[k] < 0 for k in ("sets", "reps", "distance", "calories")):
            raise ValueError("Подходы, повторения, расстояние и калории не могут быть отрицательными.")
        return d

    def add_workout(self):
        try:
            d = self.read_workout()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        d["id"] = max([w["id"] for w in self.workouts], default=0) + 1
        self.workouts.append(d)
        self.save_data()
        self.clear_form()
        self.refresh()

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите тренировку в таблице.")
            return None
        return next((w for w in self.workouts if str(w["id"]) == sel[0]), None)

    def start_edit(self):
        w = self.selected()
        if not w:
            return
        for k in W_FIELDS:
            self.wv[k].set(num(w[k]) if isinstance(w[k], float) else w[k])
        self.editing_id = w["id"]
        self.add_btn.configure(state="disabled")
        self.save_btn.configure(state="normal")

    def save_edit(self):
        w = next((x for x in self.workouts if x["id"] == self.editing_id), None)
        if not w:
            return
        try:
            d = self.read_workout()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        w.update(d)
        self.save_data()
        self.clear_form()
        self.refresh()

    def delete_workout(self):
        w = self.selected()
        if w and messagebox.askyesno("Удаление", f"Удалить тренировку «{w['exercise']}» от {w['date']}?"):
            self.workouts.remove(w)
            self.save_data()
            self.refresh()

    def clear_history(self):
        if not self.workouts:
            messagebox.showinfo("История", "История уже пуста.")
            return
        if messagebox.askyesno("Очистка", "Удалить всю историю тренировок? Действие необратимо."):
            self.workouts.clear()
            self.save_data()
            self.refresh()

    def clear_form(self):
        for v in self.wv.values():
            v.set("")
        self.wv["date"].set(date.today().strftime(DATE_FMT))
        self.editing_id = None
        if hasattr(self, "save_btn"):
            self.add_btn.configure(state="normal")
            self.save_btn.configure(state="disabled")

    def reset_filters(self):
        for v in (self.q, self.f_from, self.f_to, self.f_dur, self.f_cal):
            v.set("")
        self.f_type.set("Все")
        self.refresh()

    # ========================================================= показатели
    def bmi(self):
        try:
            h = float(self.user["height"].replace(",", ".")) / 100  # см -> м
            return float(self.user["weight"].replace(",", ".")) / (h * h)
        except (KeyError, ValueError, ZeroDivisionError, AttributeError):
            return None

    def week_count(self):
        today = date.today()
        monday = today - timedelta(days=today.weekday())
        return sum(1 for w in self.workouts if monday <= parse_date(w["date"]) <= today)

    def filtered(self):
        items = list(self.workouts)
        q = self.q.get().strip().lower()
        if q:
            items = [w for w in items if q in w["exercise"].lower()]
        if self.f_type.get() != "Все":
            items = [w for w in items if w["type"] == self.f_type.get()]
        try:
            if self.f_from.get().strip():
                d1 = parse_date(self.f_from.get())
                items = [w for w in items if parse_date(w["date"]) >= d1]
            if self.f_to.get().strip():
                d2 = parse_date(self.f_to.get())
                items = [w for w in items if parse_date(w["date"]) <= d2]
            if self.f_dur.get().strip():
                items = [w for w in items if w["duration"] >= float(self.f_dur.get())]
            if self.f_cal.get().strip():
                items = [w for w in items if w["calories"] >= float(self.f_cal.get())]
        except ValueError:
            messagebox.showerror("Ошибка фильтра", "Проверьте даты (ДД.ММ.ГГГГ) и числа в фильтрах.")
        key = {"Дата": lambda w: parse_date(w["date"]), "Продолжительность": lambda w: w["duration"],
               "Расстояние": lambda w: w["distance"], "Калории": lambda w: w["calories"]}[self.sort_var.get()]
        items.sort(key=key, reverse=self.desc_var.get())
        return items

    def refresh(self):
        self.tree.delete(*self.tree.get_children())
        for w in self.filtered():
            self.tree.insert("", "end", iid=str(w["id"]), values=[num(w[k]) if isinstance(w[k], float) else w[k]
                                                                  for k in W_FIELDS])
        n = len(self.workouts)
        total = sum(w["duration"] for w in self.workouts)
        bmi = self.bmi()
        bmi_text = f"{bmi:.1f} — {bmi_category(bmi)}" if bmi else "—"
        self.stats_var.set(f"Тренировок: {n}\nОбщая продолжительность: {num(total)} мин\n"
                           f"Средняя продолжительность: {num(total / n) if n else 0} мин\n"
                           f"Суммарное расстояние: {num(sum(w['distance'] for w in self.workouts))} км\n"
                           f"Калории: {num(sum(w['calories'] for w in self.workouts))} ккал\nИМТ: {bmi_text}")
        try:
            goal = int(self.user.get("weekly_goal") or 0)
        except ValueError:
            goal = 0
        done = self.week_count()
        if goal > 0:
            self.progress["value"] = min(100, done / goal * 100)
            self.progress_var.set(f"На этой неделе: {done} из {goal}" + ("  ✓ цель выполнена" if done >= goal else ""))
        else:
            self.progress["value"] = 0
            self.progress_var.set("Укажите количество тренировок в неделю")

    def show_stats(self):
        win = tk.Toplevel(self.root)
        win.title("Подробная статистика")
        win.geometry("460x460")
        u = self.user
        bmi = self.bmi()
        popular = Counter(w["type"] for w in self.workouts).most_common(1)
        n = len(self.workouts)
        total = sum(w["duration"] for w in self.workouts)
        lines = ["ПАРАМЕТРЫ ПОЛЬЗОВАТЕЛЯ",
                 f"Ф.И.О.: {u.get('name', '—')}", f"Возраст: {u.get('age', '—')}", f"Пол: {u.get('sex', '—')}",
                 f"Рост: {u.get('height', '—')} см, вес: {u.get('weight', '—')} кг", f"Цель: {u.get('goal', '—')}",
                 f"ИМТ: {bmi:.1f} ({bmi_category(bmi)})" if bmi else "ИМТ: —", "",
                 "ТРЕНИРОВКИ", f"Количество: {n}",
                 f"Популярный вид: {popular[0][0]} ({popular[0][1]} раз)" if popular else "Популярный вид: —",
                 f"Общая продолжительность: {num(total)} мин ({total / 60:.1f} ч)",
                 f"Средняя продолжительность: {num(total / n) if n else 0} мин",
                 f"Расстояние: {num(sum(w['distance'] for w in self.workouts))} км",
                 f"Калории: {num(sum(w['calories'] for w in self.workouts))} ккал",
                 f"На этой неделе: {self.week_count()} из {u.get('weekly_goal', '—')}", "", "ПО ВИДАМ"]
        for t, c in Counter(w["type"] for w in self.workouts).most_common():
            lines.append(f"  {t}: {c}")
        txt = tk.Text(win, wrap="word", font=("Segoe UI", 10))
        txt.insert("1.0", "\n".join(lines))
        txt.configure(state="disabled")
        txt.pack(fill="both", expand=True, padx=8, pady=8)


if __name__ == "__main__":
    root = tk.Tk()
    FitnessApp(root)
    root.mainloop()
