from pathlib import Path
from datetime import date
import ctypes
import json
import sys
import time
import types
import tkinter as tk
from tkinter import font as tkfont
from PIL import ImageGrab

sys.dont_write_bytecode = True
ctypes.windll.user32.SetProcessDPIAware()
ROOT = Path(__file__).parent
SOURCE = ROOT.parent.parent / 'output' / 'python' / 'library_system.py'
code = compile(SOURCE.read_text(encoding='utf-8'), str(SOURCE), 'exec')
module = types.ModuleType('library_under_test')
exec(code, module.__dict__)
events = []
answers = []
module.messagebox.showinfo = lambda title, text, **kw: events.append(('info', title, text))
module.messagebox.showwarning = lambda title, text, **kw: events.append(('warning', title, text))
def confirm(title, text, **kw):
    events.append(('confirm', title, text))
    return answers.pop(0)
module.messagebox.askyesno = confirm
checks = []

def check(name, condition):
    assert condition, name
    checks.append(name)

def exists(app):
    try:
        return bool(app.winfo_exists())
    except tk.TclError:
        return False

def children(widget):
    for child in widget.winfo_children():
        yield child
        yield from children(child)

def check_visible(app, name):
    app.update()
    widgets = [w for w in children(app) if isinstance(w, (tk.Label, tk.Button, tk.Entry)) and w.winfo_ismapped()]
    for w in widgets:
        x, y = w.winfo_rootx(), w.winfo_rooty()
        parent = w.master
        while parent is not None:
            px, py = parent.winfo_rootx(), parent.winfo_rooty()
            assert x >= px-1 and y >= py-1, (name, w, 'before parent')
            assert x+w.winfo_width() <= px+parent.winfo_width()+1, (name, w, 'right clipped')
            assert y+w.winfo_height() <= py+parent.winfo_height()+1, (name, w, 'bottom clipped')
            parent = parent.master
        if isinstance(w, tk.Button):
            text_width = tkfont.Font(font=w.cget('font')).measure(w.cget('text'))
            assert text_width <= w.winfo_width()-4, (name, w.cget('text'), 'text clipped')
    checks.append(name + ': all visible controls fit')

def capture(app, filename):
    app.update()
    app.lift()
    app.attributes('-topmost', True)
    app.update()
    time.sleep(.2)
    x, y = app.winfo_rootx(), app.winfo_rooty()
    ImageGrab.grab(bbox=(x,y,x+app.winfo_width(),y+app.winfo_height())).save(ROOT/filename)

def fill(app, values):
    for key, entry in app.entries.items():
        entry.delete(0, tk.END)
        entry.insert(0, values.get(key, ''))

app = module.LibraryApp()
try:
    app.update()
    check('Russian window title', app.title() == 'Библиотечная система')
    check('Initial size 800x600', (app.winfo_width(),app.winfo_height()) == (800,600))
    check('Minimum size 600x400', app.minsize() == (600,400))
    check('Window centered', abs(app.winfo_x()-(app.winfo_screenwidth()-800)//2) <= 2 and abs(app.winfo_y()-(app.winfo_screenheight()-600)//2) <= 2)
    check('Main menu displayed first', app.main_menu.winfo_ismapped() and not app.book_form.winfo_ismapped())
    check('Exact welcome text', app.welcome.cget('text') == 'Добро пожаловать в библиотечную систему')
    check('Initial status', app.status.get() == 'Система готова к работе')
    check('Same menu button widths', len({button.winfo_width() for button in app.menu_buttons.values()}) == 1)
    check_visible(app, 'Main menu at 800x600')
    capture(app, 'menu-800.png')
    button = app.menu_buttons['Каталог книг']
    button.event_generate('<Enter>'); app.update()
    check('Hover changes button color', button.cget('bg') == app.HOVER_COLOR)
    button.event_generate('<Leave>'); app.update()
    check('Leaving restores button color', button.cget('bg') == app.BUTTON_COLOR)
    for title in ['Читатели','Выдача и возврат']:
        app.menu_buttons[title].invoke()
        check(title + ' opens information dialog', events[-1][0] == 'info' and events[-1][1] == title)
    app.geometry('200x150'); app.update()
    check('Cannot shrink below minimum', (app.winfo_width(),app.winfo_height()) == (600,400))
    check_visible(app, 'Main menu at 600x400')
    capture(app, 'menu-600.png')
    app.menu_buttons['Каталог книг'].invoke(); app.update()
    check('Catalog opens book form', app.book_form.winfo_ismapped() and not app.main_menu.winfo_ismapped())
    check('Same entry widths', len({entry.winfo_width() for entry in app.entries.values()}) == 1)
    check('Fields arranged with grid', all(entry.winfo_manager() == 'grid' for entry in app.entries.values()))
    check_visible(app, 'Book form at 600x400')
    capture(app, 'form-600.png')

    valid = dict(title='  Изучаем Python  ', author='  Эрик Мэтиз  ', year='2024', genre='  Учебная литература  ', quantity='3')
    for key in valid:
        for missing in ['', '   ']:
            data = dict(valid); data[key] = missing; fill(app, data)
            count=len(events); app.form_buttons['Добавить книгу'].invoke()
            check(f'Reject empty/space {key}: {repr(missing)}', len(events)==count+1 and events[-1][0]=='warning' and not app.catalog)
    invalid = [
        ('year','24'),('year','abcd'),('year','20245'),('year',str(date.today().year+1)),('year','0000'),
        ('quantity','0'),('quantity','-2'),('quantity','1.5'),('quantity','abc'),
    ]
    for key, value in invalid:
        data=dict(valid);data[key]=value;fill(app,data)
        count=len(events);app.form_buttons['Добавить книгу'].invoke()
        check(f'Reject invalid {key}: {value}', len(events)==count+1 and events[-1][0]=='warning' and not app.catalog)

    app.geometry('800x600');app.update();fill(app,valid)
    check_visible(app, 'Book form at 800x600')
    capture(app,'form-800.png')
    app.form_buttons['Показать данные'].invoke()
    check('Show data without saving', events[-1][0]=='info' and 'Эрик Мэтиз' in events[-1][2] and '2024' in events[-1][2] and not app.catalog)
    app.form_buttons['Добавить книгу'].invoke()
    check('Valid book added and trimmed', len(app.catalog)==1 and app.catalog[0]['title']=='Изучаем Python' and app.catalog[0]['quantity']==3)
    check('Fields cleared after add', all(not entry.get() for entry in app.entries.values()))
    check('Success notification', events[-1][0]=='info' and events[-1][1]=='Книга добавлена')
    second=dict(title='Python. Практикум',author='Иван Петров',year=str(date.today().year),genre='Практикум',quantity='1')
    fill(app,second);app.form_buttons['Добавить книгу'].invoke()
    check('Multiple books retained', len(app.catalog)==2)
    app.search_entry.insert(0,'pYtHoN');app.search_button.invoke()
    check('Case insensitive substring search returns all matches', 'Эрик Мэтиз' in events[-1][2] and 'Иван Петров' in events[-1][2])
    app.search_entry.delete(0,tk.END);app.search_entry.insert(0,'несуществующая книга');app.search_button.invoke()
    check('No-match search message', 'не найдены' in events[-1][2])
    app.search_entry.delete(0,tk.END);app.search_entry.insert(0,'  ');app.search_button.invoke()
    check('Blank search warns', events[-1][0]=='warning')
    fill(app,valid);app.search_entry.insert(0,'текст');app.form_buttons['Очистить поля'].invoke()
    check('Clear removes every entry value', all(not entry.get() for entry in app.entries.values()) and not app.search_entry.get())
    app.form_buttons['Вернуться в главное меню'].invoke();app.update()
    check('Return to menu hides form', app.main_menu.winfo_ismapped() and not app.book_form.winfo_ismapped())
    app.menu_buttons['Каталог книг'].invoke();app.update()
    check('Reopening form preserves catalog', app.book_form.winfo_ismapped() and len(app.catalog)==2)
    answers.append(False);app.form_buttons['Выход'].invoke()
    check('Cancel exit keeps app running', exists(app))
    answers.append(False);app.tk.call(app.protocol('WM_DELETE_WINDOW'))
    check('Window close also asks confirmation', exists(app) and events[-1][0]=='confirm')
    answers.append(True);app.form_buttons['Выход'].invoke()
    check('Confirmed exit closes app', not exists(app))
finally:
    if exists(app):app.destroy()

(ROOT/'checks.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'PASS: {len(checks)} checks')
print('\n'.join(checks))
