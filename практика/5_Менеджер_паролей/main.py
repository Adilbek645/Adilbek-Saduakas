"""Практическое задание «Менеджер паролей» (Tkinter).

Требуется пакет cryptography:  pip install cryptography
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import string
import time
import tkinter as tk
from datetime import datetime
from tkinter import ttk, messagebox, simpledialog, filedialog

try:
    from cryptography.fernet import Fernet, InvalidToken
except ImportError:  # понятное сообщение вместо трассировки
    tk.Tk().withdraw()
    messagebox.showerror("Нет модуля", "Установите пакет cryptography:\npip install cryptography")
    raise SystemExit(1)

BASE = os.path.dirname(os.path.abspath(__file__))
MASTER_FILE = os.path.join(BASE, "master.json")   # только соль и хеш мастер-пароля
VAULT_FILE = os.path.join(BASE, "vault.enc")      # зашифрованные записи
LOG_FILE = os.path.join(BASE, "actions.log")      # журнал действий без паролей
BACKUP_DIR = os.path.join(BASE, "backups")

ITERATIONS = 200_000
MAX_ATTEMPTS = 3
LOCK_SECONDS = 30
CLIPBOARD_SECONDS = 20
MIN_MASTER_LEN = 8
MIN_PASSWORD_LEN = 6
CATEGORIES = ["Почта", "Социальные сети", "Обучение", "Работа", "Магазины", "Банковские сервисы",
              "Другие сервисы"]
SPECIAL = "!@#$%^&*()-_=+[]{};:,.?/"


# ======================================================== криптография
def pbkdf2(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, ITERATIONS)


def make_master_record(password):
    """Хранится только хеш мастер-пароля и соли, сам пароль — никогда."""
    salt, enc_salt = secrets.token_bytes(16), secrets.token_bytes(16)
    return {"salt": base64.b64encode(salt).decode(), "hash": pbkdf2(password, salt).hex(),
            "enc_salt": base64.b64encode(enc_salt).decode(), "lock_until": 0, "fails": 0}


def check_master(record, password):
    salt = base64.b64decode(record["salt"])
    return hmac.compare_digest(pbkdf2(password, salt).hex(), record["hash"])


def fernet_for(record, password):
    key = pbkdf2(password, base64.b64decode(record["enc_salt"]))
    return Fernet(base64.urlsafe_b64encode(key))


# ============================================================ генератор
def generate_password(length, upper, lower, digits, special):
    """Только модули secrets и string, без random."""
    sets = [s for s, on in ((string.ascii_uppercase, upper), (string.ascii_lowercase, lower),
                            (string.digits, digits), (SPECIAL, special)) if on]
    if not sets:
        raise ValueError("Выберите хотя бы один набор символов.")
    if length < len(sets):
        raise ValueError(f"Длина должна быть не меньше {len(sets)}.")
    chars = [secrets.choice(s) for s in sets]  # по символу из каждого набора
    alphabet = "".join(sets)
    chars += [secrets.choice(alphabet) for _ in range(length - len(chars))]
    for i in range(len(chars) - 1, 0, -1):     # перемешивание Фишера–Йетса через secrets
        j = secrets.randbelow(i + 1)
        chars[i], chars[j] = chars[j], chars[i]
    return "".join(chars)


def strength(pw):
    """Возвращает (уровень, процент) по длине, регистру, цифрам и спецсимволам."""
    if not pw:
        return "—", 0
    score = 0
    score += 1 if len(pw) >= 8 else 0
    score += 1 if len(pw) >= 12 else 0
    score += 1 if any(c.islower() for c in pw) and any(c.isupper() for c in pw) else 0
    score += 1 if any(c.isdigit() for c in pw) else 0
    score += 1 if any(not c.isalnum() for c in pw) else 0
    if score <= 2:
        return "Слабый", max(score, 1) * 20
    if score <= 3:
        return "Средний", 60
    return "Надёжный", score * 20


def log_action(text):
    """В журнал пишутся только действия и названия сервисов, без паролей."""
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as fh:
            fh.write(f"{datetime.now():%d.%m.%Y %H:%M:%S}  {text}\n")
    except OSError:
        pass


class PasswordManager:
    def __init__(self, root):
        self.root = root
        root.title("Менеджер паролей")
        root.geometry("1100x720")
        root.minsize(900, 650)
        self.record = None       # данные master.json
        self.fernet = None       # ключ есть в памяти только после входа
        self.entries = []
        self.editing_id = None
        self.last_activity = time.time()
        self.clip_job = None
        self.container = ttk.Frame(root)
        self.container.pack(fill="both", expand=True)
        for ev in ("<Any-KeyPress>", "<Any-Button>", "<Motion>", "<MouseWheel>"):
            root.bind_all(ev, self.touch, add="+")
        self.load_master()
        self.show_login()
        self.root.after(1000, self.watch_idle)

    # ============================================================ файлы
    def load_master(self):
        self.record = None
        if not os.path.exists(MASTER_FILE):
            return
        try:
            with open(MASTER_FILE, encoding="utf-8") as fh:
                rec = json.load(fh)
            for k in ("salt", "hash", "enc_salt"):
                base64.b64decode(rec[k]) if k != "hash" else bytes.fromhex(rec[k])
            rec.setdefault("lock_until", 0)
            rec.setdefault("fails", 0)
            self.record = rec
        except (OSError, ValueError, KeyError, TypeError) as err:
            messagebox.showerror("Ошибка", f"Файл мастер-пароля повреждён: {err}\n"
                                 "Восстановите его из резервной копии (папка backups).")
            self.root.destroy()
            raise SystemExit(1)

    def save_master(self):
        try:
            tmp = MASTER_FILE + ".tmp"
            with open(tmp, "w", encoding="utf-8") as fh:
                json.dump(self.record, fh)
            os.replace(tmp, MASTER_FILE)
        except OSError as err:
            messagebox.showerror("Ошибка записи", str(err))

    def load_vault(self):
        self.entries = []
        if not os.path.exists(VAULT_FILE):
            return
        try:
            with open(VAULT_FILE, "rb") as fh:
                data = self.fernet.decrypt(fh.read())
            self.entries = json.loads(data.decode("utf-8"))
            if not isinstance(self.entries, list):
                raise ValueError("неверная структура")
        except (InvalidToken, ValueError, OSError, UnicodeDecodeError) as err:
            damaged = VAULT_FILE + f".damaged_{int(time.time())}"
            try:
                os.replace(VAULT_FILE, damaged)
            except OSError:
                pass
            self.entries = []
            messagebox.showerror("Ошибка расшифрования",
                                 f"Файл с записями повреждён или не расшифровывается ({type(err).__name__}).\n"
                                 f"Он сохранён как {os.path.basename(damaged)}.\n"
                                 "Восстановите записи из резервной копии.")
            log_action("Ошибка расшифрования файла записей")

    def save_vault(self):
        try:
            token = self.fernet.encrypt(json.dumps(self.entries, ensure_ascii=False).encode("utf-8"))
            tmp = VAULT_FILE + ".tmp"
            with open(tmp, "wb") as fh:
                fh.write(token)
            os.replace(tmp, VAULT_FILE)
        except (OSError, TypeError) as err:
            messagebox.showerror("Ошибка шифрования/записи", str(err))

    # ====================================================== авторизация
    def clear(self):
        for w in self.container.winfo_children():
            w.destroy()

    def show_login(self):
        self.clear()
        self.fernet = None
        self.entries = []
        box = ttk.LabelFrame(self.container, text="Авторизация", padding=20)
        box.place(relx=0.5, rely=0.42, anchor="center")
        self.pw1, self.pw2 = tk.StringVar(), tk.StringVar()
        first = self.record is None
        ttk.Label(box, text="Создайте мастер-пароль" if first else "Введите мастер-пароль",
                  font=("Segoe UI", 13, "bold")).grid(row=0, column=0, columnspan=2, pady=(0, 10))
        ttk.Label(box, text="Мастер-пароль:").grid(row=1, column=0, sticky="w")
        e = ttk.Entry(box, textvariable=self.pw1, show="*", width=30)
        e.grid(row=1, column=1, pady=3)
        e.focus_set()
        if first:
            ttk.Label(box, text="Подтверждение:").grid(row=2, column=0, sticky="w")
            ttk.Entry(box, textvariable=self.pw2, show="*", width=30).grid(row=2, column=1, pady=3)
            ttk.Label(box, text=f"Не короче {MIN_MASTER_LEN} символов. Восстановить его нельзя!",
                      foreground="gray").grid(row=3, column=0, columnspan=2)
        bf = ttk.Frame(box)
        bf.grid(row=4, column=0, columnspan=2, pady=(10, 0))
        ttk.Button(bf, text="Создать" if first else "Войти",
                   command=self.create_master if first else self.login).pack(side="left", padx=4)
        ttk.Button(bf, text="Выход", command=self.root.destroy).pack(side="left", padx=4)
        self.login_msg = tk.StringVar()
        ttk.Label(box, textvariable=self.login_msg, foreground="red").grid(row=5, column=0, columnspan=2, pady=4)
        self.root.bind("<Return>", lambda e: (self.create_master if first else self.login)())

    def create_master(self):
        p1, p2 = self.pw1.get(), self.pw2.get()
        if len(p1) < MIN_MASTER_LEN:
            messagebox.showerror("Ошибка", f"Мастер-пароль должен быть не короче {MIN_MASTER_LEN} символов.")
            return
        if p1 != p2:
            messagebox.showerror("Ошибка", "Пароли не совпадают.")
            return
        self.record = make_master_record(p1)
        self.save_master()
        log_action("Создан мастер-пароль")
        self.open_vault(p1)

    def login(self):
        left = self.record.get("lock_until", 0) - time.time()
        if left > 0:
            messagebox.showerror("Вход заблокирован", f"Слишком много ошибок. Повторите через {int(left) + 1} с.")
            return
        pw = self.pw1.get()
        if not pw:
            messagebox.showerror("Ошибка", "Введите мастер-пароль.")
            return
        if not check_master(self.record, pw):
            self.record["fails"] = self.record.get("fails", 0) + 1
            if self.record["fails"] >= MAX_ATTEMPTS:
                self.record["fails"] = 0
                self.record["lock_until"] = time.time() + LOCK_SECONDS
                self.save_master()
                log_action("Вход заблокирован после трёх ошибок")
                messagebox.showerror("Вход заблокирован",
                                     f"Три неверные попытки. Вход заблокирован на {LOCK_SECONDS} с.")
            else:
                self.save_master()
                messagebox.showerror("Ошибка входа", f"Неверный мастер-пароль. "
                                     f"Осталось попыток: {MAX_ATTEMPTS - self.record['fails']}")
            self.pw1.set("")
            log_action("Неудачная попытка входа")
            return
        self.record["fails"] = 0
        self.record["lock_until"] = 0
        self.save_master()
        log_action("Успешный вход")
        self.open_vault(pw)

    def open_vault(self, password):
        self.fernet = fernet_for(self.record, password)  # данные расшифровываются только после входа
        self.root.unbind("<Return>")
        self.load_vault()
        self.build_main()
        self.refresh()
        self.touch()

    def lock(self, auto=False):
        if self.fernet is None:
            return
        self.cancel_clipboard(clear=True)
        for w in self.root.winfo_children():
            if isinstance(w, tk.Toplevel):
                w.destroy()
        log_action("Автоблокировка" if auto else "Приложение заблокировано")
        self.show_login()
        if auto:
            self.login_msg.set("Приложение заблокировано из-за бездействия")

    def verify_again(self, parent=None):
        pw = simpledialog.askstring("Подтверждение", "Повторно введите мастер-пароль:", show="*",
                                    parent=parent or self.root)
        if pw is None:
            return False
        if not check_master(self.record, pw):
            messagebox.showerror("Ошибка", "Неверный мастер-пароль.", parent=parent or self.root)
            log_action("Неверный пароль при повторной проверке")
            return False
        return True

    # ===================================================== автоблокировка
    def touch(self, _event=None):
        self.last_activity = time.time()

    def watch_idle(self):
        if self.fernet is not None:
            try:
                limit = int(self.idle_var.get()) * 60
            except (ValueError, AttributeError, tk.TclError):
                limit = 180
            if limit > 0 and time.time() - self.last_activity > limit:
                self.lock(auto=True)
        self.root.after(1000, self.watch_idle)

    # ================================================== главное окно
    def build_main(self):
        self.clear()
        c = self.container
        c.columnconfigure(1, weight=1)
        c.rowconfigure(1, weight=1)

        top = ttk.Frame(c, padding=(6, 6, 6, 0))
        top.grid(row=0, column=0, columnspan=2, sticky="ew")
        ttk.Button(top, text="Заблокировать приложение", command=self.lock).pack(side="right", padx=2)
        ttk.Button(top, text="Сменить мастер-пароль", command=self.change_master).pack(side="right", padx=2)
        ttk.Button(top, text="Восстановить из копии", command=self.restore_backup).pack(side="right", padx=2)
        ttk.Button(top, text="Резервная копия", command=self.make_backup).pack(side="right", padx=2)
        ttk.Button(top, text="Журнал", command=self.show_log).pack(side="right", padx=2)
        ttk.Label(top, text="Автоблокировка через (мин):").pack(side="left")
        self.idle_var = tk.StringVar(value="3")
        ttk.Spinbox(top, from_=1, to=60, textvariable=self.idle_var, width=4).pack(side="left", padx=3)

        left = ttk.Frame(c, padding=6)
        left.grid(row=1, column=0, sticky="ns")

        # ---- форма записи
        form = ttk.LabelFrame(left, text="Добавление записи", padding=6)
        form.pack(fill="x")
        self.fv = {k: tk.StringVar() for k in ("service", "site", "category", "login", "password")}
        rows = [("Сервис", "service"), ("Сайт", "site"), ("Категория", "category"), ("Логин", "login"),
                ("Пароль", "password")]
        for i, (t, k) in enumerate(rows):
            ttk.Label(form, text=t).grid(row=i, column=0, sticky="w", pady=1)
            if k == "category":
                ttk.Combobox(form, textvariable=self.fv[k], values=CATEGORIES, state="readonly",
                             width=25).grid(row=i, column=1)
            elif k == "password":
                self.pw_entry = ttk.Entry(form, textvariable=self.fv[k], show="*", width=27)
                self.pw_entry.grid(row=i, column=1)
            else:
                ttk.Entry(form, textvariable=self.fv[k], width=27).grid(row=i, column=1, pady=1)
        self.show_pw = tk.BooleanVar()
        ttk.Checkbutton(form, text="Показать пароль", variable=self.show_pw,
                        command=lambda: self.pw_entry.configure(show="" if self.show_pw.get() else "*")
                        ).grid(row=5, column=1, sticky="w")
        self.form_strength = tk.StringVar(value="Надёжность: —")
        ttk.Label(form, textvariable=self.form_strength).grid(row=6, column=0, columnspan=2, sticky="w")
        self.form_bar = ttk.Progressbar(form, maximum=100, length=200)
        self.form_bar.grid(row=7, column=0, columnspan=2, sticky="ew")
        self.fv["password"].trace_add("write", lambda *a: self.update_strength(
            self.fv["password"].get(), self.form_strength, self.form_bar))
        ttk.Label(form, text="Примечание").grid(row=8, column=0, sticky="nw", pady=2)
        self.note = tk.Text(form, width=25, height=3)
        self.note.grid(row=8, column=1, pady=2)
        bf = ttk.Frame(form)
        bf.grid(row=9, column=0, columnspan=2, sticky="ew")
        self.add_btn = ttk.Button(bf, text="Добавить запись", command=self.add_entry)
        self.add_btn.pack(fill="x")
        self.save_btn = ttk.Button(bf, text="Сохранить изменения", command=self.save_edit, state="disabled")
        self.save_btn.pack(fill="x")
        ttk.Button(bf, text="Очистить форму", command=self.clear_form).pack(fill="x")

        # ---- генератор
        gen = ttk.LabelFrame(left, text="Генератор паролей", padding=6)
        gen.pack(fill="x", pady=(6, 0))
        self.g_len = tk.StringVar(value="16")
        self.g_upper, self.g_lower = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        self.g_digits, self.g_special = tk.BooleanVar(value=True), tk.BooleanVar(value=True)
        ttk.Label(gen, text="Длина:").grid(row=0, column=0, sticky="w")
        ttk.Spinbox(gen, from_=4, to=64, textvariable=self.g_len, width=5).grid(row=0, column=1, sticky="w")
        for i, (t, v) in enumerate([("Прописные (A-Z)", self.g_upper), ("Строчные (a-z)", self.g_lower),
                                    ("Цифры (0-9)", self.g_digits), ("Спецсимволы (!@#)", self.g_special)]):
            ttk.Checkbutton(gen, text=t, variable=v).grid(row=1 + i // 2, column=i % 2, sticky="w")
        ttk.Button(gen, text="Сгенерировать пароль", command=self.generate).grid(row=3, column=0, columnspan=2, sticky="ew", pady=3)
        self.gen_var = tk.StringVar()
        ttk.Entry(gen, textvariable=self.gen_var, width=34, font=("Consolas", 10)).grid(row=4, column=0, columnspan=2)
        self.gen_strength = tk.StringVar(value="Надёжность: —")
        ttk.Label(gen, textvariable=self.gen_strength).grid(row=5, column=0, columnspan=2, sticky="w")
        self.gen_bar = ttk.Progressbar(gen, maximum=100, length=200)
        self.gen_bar.grid(row=6, column=0, columnspan=2, sticky="ew")
        ttk.Button(gen, text="Подставить в форму", command=lambda: self.fv["password"].set(self.gen_var.get())
                   ).grid(row=7, column=0, columnspan=2, sticky="ew", pady=2)

        # ---- список + поиск
        right = ttk.Frame(c, padding=6)
        right.grid(row=1, column=1, sticky="nsew")
        right.columnconfigure(0, weight=1)
        right.rowconfigure(1, weight=1)
        sf = ttk.LabelFrame(right, text="Поиск", padding=6)
        sf.grid(row=0, column=0, sticky="ew")
        self.q = tk.StringVar()
        self.f_cat = tk.StringVar(value="Все")
        self.sort_var = tk.StringVar(value="Сервис")
        self.desc = tk.BooleanVar()
        ttk.Label(sf, text="Сервис / логин / сайт:").pack(side="left")
        ttk.Entry(sf, textvariable=self.q, width=20).pack(side="left", padx=3)
        ttk.Label(sf, text="Категория:").pack(side="left")
        ttk.Combobox(sf, textvariable=self.f_cat, values=["Все"] + CATEGORIES, state="readonly",
                     width=17).pack(side="left", padx=3)
        ttk.Label(sf, text="Сортировка:").pack(side="left")
        ttk.Combobox(sf, textvariable=self.sort_var, values=["Сервис", "Категория", "Логин", "Дата"],
                     state="readonly", width=10).pack(side="left", padx=3)
        ttk.Checkbutton(sf, text="убыв.", variable=self.desc, command=self.refresh).pack(side="left")
        ttk.Button(sf, text="Сброс", command=lambda: (self.q.set(""), self.f_cat.set("Все"))).pack(side="left", padx=3)
        for v in (self.q, self.f_cat, self.sort_var):
            v.trace_add("write", lambda *a: self.refresh())

        lf = ttk.LabelFrame(right, text="Учётные записи", padding=6)
        lf.grid(row=1, column=0, sticky="nsew", pady=(6, 0))
        lf.columnconfigure(0, weight=1)
        lf.rowconfigure(0, weight=1)
        cols = [("id", "№"), ("service", "Сервис"), ("category", "Категория"), ("login", "Логин"),
                ("password", "Пароль"), ("site", "Сайт"), ("date", "Дата")]
        self.tree = ttk.Treeview(lf, columns=[k for k, _ in cols], show="headings")
        for (k, t), w in zip(cols, [40, 130, 130, 160, 90, 170, 120]):
            self.tree.heading(k, text=t)
            self.tree.column(k, width=w, minwidth=40)
        vs = ttk.Scrollbar(lf, orient="vertical", command=self.tree.yview)
        hs = ttk.Scrollbar(lf, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=vs.set, xscrollcommand=hs.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vs.grid(row=0, column=1, sticky="ns")
        hs.grid(row=1, column=0, sticky="ew")
        self.tree.bind("<Double-1>", lambda e: self.view_entry())
        ab = ttk.Frame(lf)
        ab.grid(row=2, column=0, sticky="w", pady=(4, 0))
        for t, cmd in [("Просмотр", self.view_entry), ("Копировать логин", self.copy_login),
                       ("Копировать пароль", self.copy_password), ("Редактировать", self.start_edit),
                       ("Удалить", self.delete_entry)]:
            ttk.Button(ab, text=t, command=cmd).pack(side="left", padx=2)
        self.status = tk.StringVar()
        ttk.Label(lf, textvariable=self.status, foreground="gray").grid(row=3, column=0, sticky="w")

    # ======================================================== записи
    def read_form(self, exclude_id=None):
        d = {k: v.get().strip() for k, v in self.fv.items()}
        d["password"] = self.fv["password"].get()  # пробелы в пароле не трогаем
        d["note"] = self.note.get("1.0", "end").strip()
        if not d["service"] or not d["login"] or not d["password"]:
            raise ValueError("Заполните сервис, логин и пароль.")
        if not d["category"]:
            raise ValueError("Выберите категорию.")
        if len(d["password"]) < MIN_PASSWORD_LEN:
            raise ValueError(f"Пароль должен быть не короче {MIN_PASSWORD_LEN} символов.")
        for e in self.entries:
            if e["id"] != exclude_id and e["service"].lower() == d["service"].lower() \
                    and e["login"].lower() == d["login"].lower():
                raise ValueError("Запись с таким сервисом и логином уже существует.")
        return d

    def add_entry(self):
        try:
            d = self.read_form()
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        d["id"] = max([e["id"] for e in self.entries], default=0) + 1
        d["date"] = f"{datetime.now():%d.%m.%Y %H:%M}"
        self.entries.append(d)
        self.save_vault()
        log_action(f"Добавлена запись: {d['service']}")
        self.clear_form()
        self.refresh()

    def selected(self):
        sel = self.tree.selection()
        if not sel:
            messagebox.showerror("Ошибка", "Выберите запись в таблице.")
            return None
        return next((e for e in self.entries if str(e["id"]) == sel[0]), None)

    def start_edit(self):
        e = self.selected()
        if not e or not self.verify_again():
            return
        for k in self.fv:
            self.fv[k].set(e.get(k, ""))
        self.note.delete("1.0", "end")
        self.note.insert("1.0", e.get("note", ""))
        self.editing_id = e["id"]
        self.add_btn.configure(state="disabled")
        self.save_btn.configure(state="normal")

    def save_edit(self):
        e = next((x for x in self.entries if x["id"] == self.editing_id), None)
        if not e:
            return
        try:
            d = self.read_form(exclude_id=e["id"])
        except ValueError as err:
            messagebox.showerror("Ошибка", str(err))
            return
        e.update(d)
        e["date"] = f"{datetime.now():%d.%m.%Y %H:%M}"
        self.save_vault()
        log_action(f"Изменена запись: {e['service']}")
        self.clear_form()
        self.refresh()

    def delete_entry(self):
        e = self.selected()
        if e and messagebox.askyesno("Удаление", f"Удалить запись «{e['service']}» ({e['login']})?"):
            self.entries.remove(e)
            self.save_vault()
            log_action(f"Удалена запись: {e['service']}")
            self.refresh()

    def clear_form(self):
        for v in self.fv.values():
            v.set("")
        self.note.delete("1.0", "end")
        self.show_pw.set(False)
        self.pw_entry.configure(show="*")
        self.editing_id = None
        self.add_btn.configure(state="normal")
        self.save_btn.configure(state="disabled")

    def view_entry(self):
        e = self.selected()
        if not e:
            return
        win = tk.Toplevel(self.root)
        win.title(f"Запись: {e['service']}")
        win.geometry("420x330")
        pw_var = tk.StringVar(value="********")
        info = [("Сервис", e["service"]), ("Сайт", e["site"] or "—"), ("Категория", e["category"]),
                ("Логин", e["login"]), ("Дата", e["date"]), ("Примечание", e.get("note") or "—")]
        for i, (t, v) in enumerate(info):
            ttk.Label(win, text=t + ":", font=("Segoe UI", 9, "bold")).grid(row=i, column=0, sticky="nw", padx=10, pady=2)
            ttk.Label(win, text=v, wraplength=270).grid(row=i, column=1, sticky="w")
        ttk.Label(win, text="Пароль:", font=("Segoe UI", 9, "bold")).grid(row=6, column=0, sticky="w", padx=10)
        ttk.Label(win, textvariable=pw_var, font=("Consolas", 10)).grid(row=6, column=1, sticky="w")
        lvl, _ = strength(e["password"])
        ttk.Label(win, text=f"Надёжность: {lvl}").grid(row=7, column=1, sticky="w")

        def reveal():
            if self.verify_again(win):  # полный пароль — только после повторной авторизации
                pw_var.set(e["password"])
                log_action(f"Просмотр пароля: {e['service']}")
        bf = ttk.Frame(win)
        bf.grid(row=8, column=0, columnspan=2, pady=12)
        ttk.Button(bf, text="Показать пароль", command=reveal).pack(side="left", padx=3)
        ttk.Button(bf, text="Копировать логин", command=lambda: self.to_clipboard(e["login"], "Логин")).pack(side="left", padx=3)
        ttk.Button(bf, text="Закрыть", command=win.destroy).pack(side="left", padx=3)

    # ================================================== буфер обмена
    def to_clipboard(self, text, what):
        self.cancel_clipboard()
        self.root.clipboard_clear()
        self.root.clipboard_append(text)
        self.root.update()
        self.clip_value = text
        self.clip_job = self.root.after(CLIPBOARD_SECONDS * 1000, lambda: self.cancel_clipboard(clear=True))
        self.status.set(f"{what} скопирован. Буфер будет очищен через {CLIPBOARD_SECONDS} с.")

    def cancel_clipboard(self, clear=False):
        if self.clip_job:
            self.root.after_cancel(self.clip_job)
            self.clip_job = None
        if clear:
            try:
                if self.root.clipboard_get() == getattr(self, "clip_value", None):
                    self.root.clipboard_clear()
                    self.root.clipboard_append("")
            except tk.TclError:
                pass
            self.clip_value = None
            try:
                self.status.set("Буфер обмена очищен.")
            except (AttributeError, tk.TclError):
                pass

    def copy_login(self):
        e = self.selected()
        if e:
            self.to_clipboard(e["login"], "Логин")
            log_action(f"Скопирован логин: {e['service']}")

    def copy_password(self):
        e = self.selected()
        if e:
            self.to_clipboard(e["password"], "Пароль")
            log_action(f"Скопирован пароль: {e['service']}")

    # ===================================================== генератор
    def generate(self):
        try:
            length = int(self.g_len.get())
            if not 4 <= length <= 64:
                raise ValueError("Длина должна быть от 4 до 64.")
            pw = generate_password(length, self.g_upper.get(), self.g_lower.get(),
                                   self.g_digits.get(), self.g_special.get())
        except ValueError as err:
            msg = str(err) if "Длина" in str(err) or "набор" in str(err) else "Длина должна быть целым числом."
            messagebox.showerror("Ошибка", msg)
            return
        self.gen_var.set(pw)
        self.update_strength(pw, self.gen_strength, self.gen_bar)

    @staticmethod
    def update_strength(pw, var, bar):
        lvl, pct = strength(pw)
        var.set(f"Надёжность: {lvl}")
        bar["value"] = pct

    # ======================================================== таблица
    def refresh(self):
        q = self.q.get().strip().lower()
        rows = [e for e in self.entries
                if not q or q in e["service"].lower() or q in e["login"].lower() or q in e["site"].lower()]
        if self.f_cat.get() != "Все":
            rows = [e for e in rows if e["category"] == self.f_cat.get()]
        key = {"Сервис": lambda e: e["service"].lower(), "Категория": lambda e: e["category"],
               "Логин": lambda e: e["login"].lower(),
               "Дата": lambda e: datetime.strptime(e["date"], "%d.%m.%Y %H:%M")}[self.sort_var.get()]
        rows.sort(key=key, reverse=self.desc.get())
        self.tree.delete(*self.tree.get_children())
        for e in rows:
            self.tree.insert("", "end", iid=str(e["id"]), values=(
                e["id"], e["service"], e["category"], e["login"], "********", e["site"], e["date"]))
        self.status.set(f"Записей: {len(self.entries)}, показано: {len(rows)}")

    # ============================================ мастер-пароль, копии
    def change_master(self):
        win = tk.Toplevel(self.root)
        win.title("Смена мастер-пароля")
        win.geometry("380x200")
        win.transient(self.root)
        vs = [tk.StringVar() for _ in range(3)]
        for i, t in enumerate(["Текущий пароль", "Новый пароль", "Подтверждение"]):
            ttk.Label(win, text=t).grid(row=i, column=0, sticky="w", padx=10, pady=4)
            ttk.Entry(win, textvariable=vs[i], show="*", width=28).grid(row=i, column=1)

        def apply():
            cur, new, conf = (v.get() for v in vs)
            if not check_master(self.record, cur):
                messagebox.showerror("Ошибка", "Текущий пароль неверен.", parent=win)
                return
            if len(new) < MIN_MASTER_LEN:
                messagebox.showerror("Ошибка", f"Новый пароль должен быть не короче {MIN_MASTER_LEN} символов.", parent=win)
                return
            if new != conf:
                messagebox.showerror("Ошибка", "Новый пароль и подтверждение не совпадают.", parent=win)
                return
            self.record = make_master_record(new)
            self.fernet = fernet_for(self.record, new)
            self.save_vault()      # перешифровка записей новым ключом
            self.save_master()
            log_action("Мастер-пароль изменён")
            messagebox.showinfo("Готово", "Мастер-пароль изменён, данные перешифрованы.", parent=win)
            win.destroy()
        ttk.Button(win, text="Сменить", command=apply).grid(row=3, column=0, columnspan=2, pady=12)

    def make_backup(self):
        try:
            os.makedirs(BACKUP_DIR, exist_ok=True)
            token = self.fernet.encrypt(json.dumps(self.entries, ensure_ascii=False).encode("utf-8"))
            path = os.path.join(BACKUP_DIR, f"backup_{datetime.now():%Y%m%d_%H%M%S}.json")
            with open(path, "w", encoding="utf-8") as fh:
                json.dump({"salt": self.record["salt"], "hash": self.record["hash"],
                           "enc_salt": self.record["enc_salt"], "data": token.decode()}, fh)
            log_action("Создана резервная копия")
            messagebox.showinfo("Резервная копия", f"Зашифрованная копия сохранена:\n{path}")
        except OSError as err:
            messagebox.showerror("Ошибка", str(err))

    def restore_backup(self):
        path = filedialog.askopenfilename(initialdir=BACKUP_DIR if os.path.isdir(BACKUP_DIR) else BASE,
                                          filetypes=[("Резервные копии", "*.json")])
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as fh:
                b = json.load(fh)
            pw = simpledialog.askstring("Восстановление", "Мастер-пароль, действовавший при создании копии:",
                                        show="*", parent=self.root)
            if pw is None:
                return
            if not check_master(b, pw):
                messagebox.showerror("Ошибка", "Неверный пароль для этой копии.")
                return
            restored = json.loads(fernet_for(b, pw).decrypt(b["data"].encode()).decode("utf-8"))
        except (OSError, ValueError, KeyError, TypeError, InvalidToken) as err:
            messagebox.showerror("Ошибка", f"Копия повреждена или не расшифровывается: {type(err).__name__}")
            return
        added = 0
        existing = {(e["service"].lower(), e["login"].lower()) for e in self.entries}
        next_id = max([e["id"] for e in self.entries], default=0) + 1
        for e in restored:
            if (e["service"].lower(), e["login"].lower()) not in existing:
                e["id"] = next_id
                next_id += 1
                self.entries.append(e)
                added += 1
        self.save_vault()
        self.refresh()
        log_action(f"Восстановление из копии: добавлено записей {added}")
        messagebox.showinfo("Восстановление", f"Восстановлено записей: {added} (дубликаты пропущены).")

    def show_log(self):
        win = tk.Toplevel(self.root)
        win.title("Журнал действий")
        win.geometry("560x380")
        txt = tk.Text(win, font=("Consolas", 9))
        txt.pack(fill="both", expand=True)
        try:
            with open(LOG_FILE, encoding="utf-8") as fh:
                txt.insert("1.0", fh.read())
        except OSError:
            txt.insert("1.0", "Журнал пуст.")
        txt.configure(state="disabled")
        txt.see("end")


if __name__ == "__main__":
    root = tk.Tk()
    PasswordManager(root)
    root.mainloop()
