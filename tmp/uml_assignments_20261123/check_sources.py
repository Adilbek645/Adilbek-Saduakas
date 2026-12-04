from pathlib import Path
import pdfplumber
from PIL import Image, ImageChops
import json

ROOT=Path(__file__).parent
OLD=ROOT.parent/'uml_assignments'
sources=[
('02_po','Практическая работа №2. Прог.об.pdf'),
('03_uml','Практическая работа №3. UML-1.pdf'),
('04_uml','UML практическая работа.pdf'),
('05_sequence','Практическая работа. Sequence Diagram-1.pdf'),
('06_responsibility','Практическая_работа на тему Зоны ответственности.pdf'),
]
results=[]
for key,name in sources:
    texts=[];images_same=True
    with pdfplumber.open(Path('C:/Users/baber/Downloads')/name) as pdf:
        for i,page in enumerate(pdf.pages,1):
            texts.append(f'\n===== СТРАНИЦА {i} =====\n'+(page.extract_text(layout=False) or ''))
            target=ROOT/f'{key}-{i}.png'
            page.to_image(resolution=115).save(target)
            old_image=OLD/f'{key}-{i}.png'
            a=Image.open(target).convert('RGB')
            b=Image.open(old_image).convert('RGB')
            images_same=images_same and a.size==b.size and ImageChops.difference(a,b).getbbox() is None
        text='\n'.join(texts)
        (ROOT/f'{key}.txt').write_text(text,encoding='utf-8')
        results.append({'file':name,'pages':len(pdf.pages),'same_text':text==(OLD/f'{key}.txt').read_text(encoding='utf-8'),'same_page_images':images_same})
(ROOT/'sources_check.json').write_text(json.dumps(results,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(results,ensure_ascii=False,indent=2))
