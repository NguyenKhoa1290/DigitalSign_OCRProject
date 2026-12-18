from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import copy
root=Path(__file__).resolve().parents[2]
path=root/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};w='{'+ns['w']+'}'
with ZipFile(path) as z:
    infos=z.infolist();parts={i.filename:z.read(i.filename) for i in infos}
tree=E.fromstring(parts['word/document.xml']);body=tree.find('w:body',ns)
def txt(p):return ''.join(p.xpath('.//w:t/text()',namespaces=ns))
actual=[p for p in body.findall('w:p',ns) if txt(p).startswith('KT08. Nghiệm thu tải PDF')][-1]
targets=[p for p in body.findall('w:p',ns) if 'KT09. Bảo toàn bằng chứng khi xóa hồ sơ kiểm thử' in txt(p)]
assert len(targets)==1
p=targets[0];p.clear()
props=actual.find('w:pPr',ns)
if props is not None:p.append(copy.deepcopy(props))
run=E.SubElement(p,w+'r')
E.SubElement(run,w+'t').text='KT09. Bảo toàn bằng chứng khi xóa hồ sơ kiểm thử'
parts['word/document.xml']=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(path,'w') as z:
    for i in infos:z.writestr(i,parts[i.filename])
