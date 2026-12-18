from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import copy,json
root=Path(__file__).resolve().parents[2]
path=root/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
with ZipFile(path) as z:
    infos=z.infolist();parts={i.filename:z.read(i.filename) for i in infos}
tree=E.fromstring(parts['word/document.xml']);body=tree.find('w:body',ns)
def txt(e):return ''.join(e.xpath('.//w:t/text()',namespaces=ns))
log=Path(__file__).parent/'changes.json';changes=json.loads(log.read_text(encoding='utf-8'))
def rewrite(p,new,location):
    nodes=p.xpath('.//w:t',namespaces=ns);old=txt(p)
    assert nodes,location
    nodes[0].text=new
    for n in nodes[1:]:n.text=''
    changes.append({'location':location,'before':old,'after':new})
for p in body.findall('w:p',ns):
    value=txt(p)
    if 'KT01 đến KT08' in value:rewrite(p,value.replace('KT01 đến KT08','KT01 đến KT09'),'test-reference')
    if value.startswith('Gateway áp dụng quyền vận hành OCR'):
        rewrite(p,'Qua Gateway, Admin và Văn thư chỉ được lấy model và đếm trang tệp thuộc hồ sơ. Các tuyến xử lý độc lập, nhận diện đồng bộ, xuất Word trực tiếp và health của OCR Service bị chặn. Chạy OCR bằng POST /api/documents/{id}/ocr-jobs; tải Word qua hồ sơ.','appendix-A5')
table=next(t for t in body.findall('w:tbl',ns) if 'POST /llm/recognize-upload' in txt(t))
for row in table.findall('w:tr',ns)[1:]:
    cells=row.findall('w:tc',ns);route=txt(cells[0])
    permission='Admin/Văn thư' if route=='GET /llm/models' else ('Admin/Văn thư; quyền hồ sơ' if route=='POST /llm/documents/{id}/input-info' else 'Chặn qua Gateway')
    rewrite(cells[2].find('w:p',ns),permission,'appendix-A5/'+route)
paragraphs=[
'KT09. Bảo toàn bằng chứng khi xóa hồ sơ kiểm thử',
'Điều kiện và dữ liệu. Dùng môi trường cô lập, tài khoản Admin, PDF và chứng thư thử. Ghi mã hồ sơ, bản ghi Signatures và các đường dẫn PDF của từng lượt ký trước khi xóa.',
'1. Hủy rồi xóa vĩnh viễn hồ sơ với lý do và tên xác nhận. Kiểm tra hồ sơ không còn trong danh sách; đối chiếu bản ghi chữ ký, PDF và RetainedSignedFilesJson sau cleanup và thử lại.',
'2. Trong cơ sở dữ liệu thử, kiểm tra UPDATE, DELETE và TRUNCATE Signatures bị từ chối; thêm chữ ký mới vẫn được. Thu hồi chứng thư thử rồi xác minh: báo trạng thái thu hồi và vẫn giữ bản ghi cùng PDF cũ.',
'Kết quả mong đợi. Hồ sơ bị xóa, chữ ký và PDF bằng chứng còn nguyên; nguồn chưa ký chỉ được dọn khi hết tham chiếu. Thu hồi chứng thư không xóa chữ ký. Không thực hiện ca phá hủy này trên hồ sơ nghiệp vụ.',
'Kết quả ghi nhận. Đợt tự động đã đạt 33 ca backend và 2 ca giao diện trong phạm vi fixture; bằng chứng tại outputs/signature-retention/verification.json. Nghiệm thu thủ công chưa thực hiện, để trống phiếu kết quả đến khi có minh chứng.'
]
style_source=[p for p in body.findall('w:p',ns) if txt(p).startswith('KT08. Nghiệm thu tải PDF')][-1]
normal_source=next(p for p in body.findall('w:p',ns) if txt(p).startswith('Điều kiện và dữ liệu. Có hồ sơ đã phát hành'))
for i,value in enumerate(paragraphs):
    p=copy.deepcopy(style_source if i==0 else normal_source)
    rewrite(p,value,'appendix-B/KT09')
    body.insert(len(body)-1,p)
parts['word/document.xml']=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(path,'w') as z:
    for i in infos:z.writestr(i,parts[i.filename])
log.write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
