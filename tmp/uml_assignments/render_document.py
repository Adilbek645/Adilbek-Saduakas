from pathlib import Path
import sys, json
ROOT = Path(__file__).parent
sys.path.insert(0,str(ROOT/'render_deps'))
import aspose.words as aw
import pdfplumber

source = next((ROOT.parent.parent/'output'/'docx').glob('*.docx'))
out = ROOT/'qa'
out.mkdir(exist_ok=True)
d=aw.Document(str(source))
d.update_page_layout()
print('DOCX layout page count:',d.page_count,flush=True)
d.save(str(out/'rendered.pdf'))
summary=[]
with pdfplumber.open(out/'rendered.pdf') as pdf:
    for i,page in enumerate(pdf.pages,1):
        text=page.extract_text() or ''
        (out/f'page-{i}.txt').write_text(text,encoding='utf-8')
        page.to_image(resolution=130).save(out/f'page-{i}.png')
        summary.append({'page':i,'first_lines':text.splitlines()[:4],'chars':len(text)})
print(json.dumps(summary,ensure_ascii=False,indent=2),flush=True)
(out/'summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
