from pathlib import Path
import json
import pdfplumber

ROOT = Path(__file__).parent
SOURCES = [
    ('01_po', 'Практическая работа №1 ПО.pdf'),
    ('02_po', 'Практическая работа №2. Прог.об..pdf'),
    ('03_uml', 'Практическая работа №3. UML.pdf'),
    ('04_uml', 'UML практическая работа.pdf'),
    ('05_sequence', 'Практическая работа. Sequence Diagram.pdf'),
    ('06_responsibility', 'Практическая_работа на тему Зоны ответственности.pdf'),
]

meta = []
for key, name in SOURCES:
    path = Path('C:/Users/baber/Downloads') / name
    with pdfplumber.open(path) as pdf:
        texts = []
        for i, page in enumerate(pdf.pages, 1):
            texts.append(f'\n===== СТРАНИЦА {i} =====\n' + (page.extract_text(layout=False) or ''))
            page.to_image(resolution=115).save(ROOT / f'{key}-{i}.png')
        (ROOT / f'{key}.txt').write_text('\n'.join(texts), encoding='utf-8')
        meta.append({'key': key, 'name': name, 'pages': len(pdf.pages)})
(ROOT / 'sources.json').write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding='utf-8')
print(json.dumps(meta, ensure_ascii=False, indent=2))
