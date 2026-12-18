import json, hashlib
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E

root=Path(__file__).resolve().parents[2]
out=Path(__file__).parent
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
source=root/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_danh_muc_bang_hinh_20261120.docx'
with ZipFile(source) as z:
    tree=E.fromstring(z.read('word/document.xml'))
    body=tree.find('w:body',ns)
    blocks=[]
    for i,n in enumerate(body):
        text=''.join(n.xpath('.//w:t/text()',namespaces=ns))
        if E.QName(n).localname=='tbl':
            rows=[[''.join(c.xpath('.//w:t/text()',namespaces=ns)) for c in r.findall('w:tc',ns)] for r in n.findall('w:tr',ns)]
            blocks.append({'i':i,'type':'table','rows':rows})
        else:
            blocks.append({'i':i,'type':E.QName(n).localname,'style':n.xpath('./w:pPr/w:pStyle/@w:val',namespaces=ns),'text':text})
    (out/'source_blocks.json').write_text(json.dumps(blocks,ensure_ascii=False,indent=2),encoding='utf-8')
    (out/'source_text.txt').write_text('\n'.join(f"[{b['i']}] "+(json.dumps(b['rows'],ensure_ascii=False) if b['type']=='table' else b.get('text','')) for b in blocks),encoding='utf-8')
    manifest={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
    (out/'source_package.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({'source':str(source),'sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'blocks':len(blocks),'tables':sum(b['type']=='table' for b in blocks),'images':len([n for n in z.namelist() if n.startswith('word/media/')]),'fields':tree.xpath('//w:instrText/text()',namespaces=ns)},ensure_ascii=False))
