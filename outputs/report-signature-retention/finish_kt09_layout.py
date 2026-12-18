from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
root=Path(__file__).resolve().parents[2];path=root/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};w='{'+ns['w']+'}'
with ZipFile(path) as z:infos=z.infolist();parts={i.filename:z.read(i.filename) for i in infos}
t=E.fromstring(parts['word/document.xml'])
p=next(p for p in t.xpath('//w:body/w:p',namespaces=ns) if ''.join(p.xpath('.//w:t/text()',namespaces=ns)).startswith('KT09. Bảo toàn bằng chứng'))
pr=p.find(w+'pPr')
style=pr.find(w+'pStyle');style.set(w+'val','Normal')
E.SubElement(pr,w+'pageBreakBefore')
r=p.find(w+'r');rp=r.find(w+'rPr')
if rp is None:rp=E.Element(w+'rPr');r.insert(0,rp)
for tag,attrs in [('rFonts',{'ascii':'Times New Roman','hAnsi':'Times New Roman'}),('color',{'val':'000000'}),('sz',{'val':'28'})]:
    el=rp.find(w+tag)
    if el is None:el=E.SubElement(rp,w+tag)
    el.attrib.clear()
    for key,value in attrs.items():el.set(w+key,value)
parts['word/document.xml']=E.tostring(t,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(path,'w') as z:
    for i in infos:z.writestr(i,parts[i.filename])
