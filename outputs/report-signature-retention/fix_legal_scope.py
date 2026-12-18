from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import json
root=Path(__file__).resolve().parents[2]
path=root/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(path) as z:
    infos=z.infolist();parts={i.filename:z.read(i.filename) for i in infos}
tree=E.fromstring(parts['word/document.xml'])
matches=[p for p in tree.xpath('//w:body/w:p',namespaces=ns) if 'tương đương con dấu đỏ vật lý' in ''.join(p.xpath('.//w:t/text()',namespaces=ns))]
assert len(matches)==1
nodes=matches[0].xpath('.//w:t',namespaces=ns)
old=''.join(n.text or '' for n in nodes)
new='Ký số pháp nhân: Sign Service ký PDF theo tài khoản Ban Giám hiệu và ghi nhận bước phê duyệt công văn đi. Chứng thư do CA nội bộ cấp phục vụ kiểm thử; chưa tích hợp chứng thư nghiệp vụ bên ngoài, vì vậy không mặc định tương đương con dấu vật lý.'
nodes[0].text=new
for n in nodes[1:]:n.text=''
parts['word/document.xml']=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(path,'w') as z:
    for i in infos:z.writestr(i,parts[i.filename])
log=Path(__file__).parent/'changes.json'
changes=json.loads(log.read_text(encoding='utf-8'))
changes.append({'location':'body[422]','before':old,'after':new})
log.write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
