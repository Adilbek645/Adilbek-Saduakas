from pathlib import Path
import sys, json
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree as ET
ROOT=Path(__file__).parent
sys.path.insert(0,str(ROOT.parent/'uml_assignments'/'render_deps'))
import aspose.words as aw
import pdfplumber

source=ROOT.parent.parent/'output'/'docx'/'Практические работы UML - вариант 14 - 5 заданий.docx'
out=ROOT/'qa'
out.mkdir(exist_ok=True)
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(source) as z:
    package={entry.filename:z.read(entry.filename) for entry in z.infolist()}
    print('Package CRC check:',z.testzip(),flush=True)
if package:
    xml=ET.fromstring(package['word/document.xml'])
    body=xml.find('w:body',ns)
    chunks=[[]]
    sect=None
    for el in body:
        if el.tag=='{'+ns['w']+'}sectPr':sect=el;continue
        if el.xpath('.//w:br[@w:type="page"]',namespaces=ns):
            chunks.append([])
            continue
        if el.xpath('./w:pPr/w:pageBreakBefore',namespaces=ns):chunks.append([])
        chunks[-1].append(el)
    # Each logical group is reviewed independently, preserving the original
    # package, document styles, media relationships, and page dimensions.
    for start,end in [(0,4),(4,9),(9,14)]:
        x=ET.fromstring(package['word/document.xml']);b=x.find('w:body',ns)
        for el in list(b):b.remove(el)
        for idx in range(start,end):
            for n,el in enumerate(chunks[idx]):
                copy=ET.fromstring(ET.tostring(el))
                if idx==start and n==0:
                    for br in copy.xpath('./w:pPr/w:pageBreakBefore',namespaces=ns):br.getparent().remove(br)
                b.append(copy)
        b.append(ET.fromstring(ET.tostring(sect)))
        target=out/f'qa-{start+1}-{end}.docx'
        with ZipFile(target,'w',ZIP_DEFLATED) as dest:
            for name,original in package.items():
                data=ET.tostring(x,xml_declaration=True,encoding='UTF-8',standalone=True) if name=='word/document.xml' else original
                dest.writestr(name,data)
        d=aw.Document(str(target));d.update_page_layout()
        print(f'Logical pages {start+1}-{end}: rendered {d.page_count}',flush=True)
        pdfpath=out/f'qa-{start+1}-{end}.pdf';d.save(str(pdfpath))
        with pdfplumber.open(pdfpath) as pdf:
            for i,page in enumerate(pdf.pages,start+1):
                page.to_image(resolution=130).save(out/f'page-{i}.png')
                text=page.extract_text() or ''
                (out/f'page-{i}.txt').write_text(text,encoding='utf-8')
                print(i,' | '.join(text.splitlines()[:3]),'chars',len(text),flush=True)
