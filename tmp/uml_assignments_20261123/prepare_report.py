from pathlib import Path
import json

ROOT=Path(__file__).parent
OLD=ROOT.parent/'uml_assignments'
checks=json.loads((ROOT/'sources_check.json').read_text(encoding='utf-8'))
assert len(checks)==5 and all(x['same_text'] and x['same_page_images'] for x in checks)

text=(OLD/'build_document.py').read_text(encoding='utf-8')
start=text.index('# Page 2\n')
end=text.index('# Page 4\n')
text=text[:start]+text[end:]

def change(old,new):
    global text
    assert old in text,old
    text=text.replace(old,new)

change("FIG = ROOT / 'figures'","FIG = ROOT.parent / 'uml_assignments' / 'figures'")
change("DEST = OUT / 'Практические работы по ПО и UML - вариант 14.docx'","DEST = OUT / 'Практические работы UML - вариант 14 - 5 заданий.docx'")
change('В сборник включены шесть практических работ: разработка концепции приложения, две модели вариантов использования, диаграмма деятельности, диаграмма последовательности и диаграмма с зонами ответственности. Для заданий с индивидуальными вариантами выполнен вариант 14.','В сборник включены пять практических работ: две модели вариантов использования, диаграмма деятельности, диаграмма последовательности и диаграмма с зонами ответственности. Все задания выполнены по варианту 14.')
old="""table(['Работа','Тема','Стр'],[
('1','Концепция приложения «Учебный план»','2'),
('2','Система сельскохозяйственной фермы','4'),
('3','Подготовка к экзамену','7'),
('4','Система онлайн-обучения','9'),
('5','Sequence Diagram по мультфильму «Головоломка»','12'),
('6','Приём автомобиля на мойку со Swimlanes','14'),
],[.7,5.5,.8],12)"""
new="""table(['№','Практическая работа','Стр'],[
('1','Система сельскохозяйственной фермы','2'),
('2','Подготовка к экзамену','5'),
('3','Система онлайн-обучения','7'),
('4','Sequence Diagram по мультфильму «Головоломка»','10'),
('5','Приём автомобиля на мойку со Swimlanes','12'),
],[.4,5.8,.8],12)"""
change(old,new)
change('Работы 1, 2 и 3 сохраняют нумерацию исходных заданий. Следующие три работы представлены в порядке изучения: Use Case, Sequence Diagram, Activity Diagram со Swimlanes.','Работы расположены по порядку: практическая работа №2, практическая работа №3, дополнительная работа Use Case, Sequence Diagram и Activity Diagram с зонами ответственности. Заголовки работ №2 и №3 сохраняют исходную нумерацию.')
for before,after in [(2,1),(3,2),(4,3),(5,4),(6,5)]:
    # Replace simultaneously through a temporary token to preserve numbering.
    change(f'Рисунок {before}.',f'Рисунок FIGURE_{after}.')
text=text.replace('FIGURE_','')
change("'Практическая работа №1 ПО.pdf',\n",'')
change('Практическая работа №2. Прог.об..pdf','Практическая работа №2. Прог.об.pdf')
change('Практическая работа №3. UML.pdf','Практическая работа №3. UML-1.pdf')
change('Практическая работа. Sequence Diagram.pdf','Практическая работа. Sequence Diagram-1.pdf')
(ROOT/'build_document.py').write_text(text,encoding='utf-8')

render=(OLD/'render_remaining.py').read_text(encoding='utf-8')
render=render.replace("str(ROOT/'render_deps')","str(ROOT.parent/'uml_assignments'/'render_deps')")
render=render.replace("source=next((ROOT.parent.parent/'output'/'docx').glob('*.docx'))","source=ROOT.parent.parent/'output'/'docx'/'Практические работы UML - вариант 14 - 5 заданий.docx'")
render=render.replace('[(0,6),(6,12),(12,16)]','[(0,4),(4,9),(9,14)]')
render=render.replace("out=ROOT/'qa'","out=ROOT/'qa'\nout.mkdir(exist_ok=True)")
(ROOT/'render_report.py').write_text(render,encoding='utf-8')
print('Prepared updated report and rendering scripts')
