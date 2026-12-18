from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
import json
root=Path(__file__).resolve().parents[2]
path=root/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
edits={
'Dịch vụ Ký số (Sign Service) là thành phần chịu trách nhiệm': 'Dịch vụ Ký số (Sign Service) thực hiện ký và xác minh PDF theo vai trò, đơn vị và giai đoạn công văn. Bản triển khai sử dụng chứng thư do CA nội bộ cấp phục vụ thử nghiệm; chưa tích hợp dịch vụ chứng thực nghiệp vụ bên ngoài. Kết quả xác minh phản ánh tính toàn vẹn và các điều kiện tin cậy đã kiểm tra.',
'Dịch vụ sử dụng các thuật toán băm (Hashing)': 'Dịch vụ ký PDF bằng RSA và SHA-256/CMS. Mỗi chữ ký bảo vệ dữ liệu trong phạm vi đã ký; chế độ ký nối tiếp giữ các chữ ký trước. Xác minh đồng thời kiểm tra tính toàn vẹn và yêu cầu chữ ký cuối bao phủ toàn bộ PDF hiện hành để phát hiện nội dung được thêm hoặc thay đổi sau ký.',
'Ứng dụng thực tế: Khi Document Service hoàn tất việc tải lên': 'Ứng dụng thực tế: tải tệp chỉ lưu nguồn. Khi Văn thư hoặc Admin gửi lệnh OCR trong hồ sơ, Document Service lưu OcrJobs và trả HTTP 202; outbox chuyển JobId qua Kafka. Worker kiểm tra quyền, giai đoạn và phiên bản nguồn trước khi gọi OCR Service. Trong lúc Queued/Running, hồ sơ chưa được trình duyệt.',
'Sự phối hợp tổng thể: Sự kết hợp giữa Kafka': 'Sự phối hợp tổng thể: Kafka phân phối lệnh, PostgreSQL giữ metadata và trạng thái tác vụ, MinIO giữ tệp. Giao dịch cơ sở dữ liệu không bao gồm MinIO; hệ thống cần cơ chế thử lại, đối soát và sao lưu. Xóa hồ sơ kiểm thử vẫn giữ bản ghi chữ ký và PDF bằng chứng; chỉ dọn tệp đủ điều kiện.'
}
with ZipFile(path) as z:
    infos=z.infolist();parts={i.filename:z.read(i.filename) for i in infos}
tree=E.fromstring(parts['word/document.xml'])
log=Path(__file__).parent/'changes.json';changes=json.loads(log.read_text(encoding='utf-8'))
for prefix,new in edits.items():
    matches=[p for p in tree.xpath('//w:body/w:p',namespaces=ns) if ''.join(p.xpath('.//w:t/text()',namespaces=ns)).startswith(prefix)]
    assert len(matches)==1,prefix
    nodes=matches[0].xpath('.//w:t',namespaces=ns);old=''.join(n.text or '' for n in nodes)
    nodes[0].text=new
    for n in nodes[1:]:n.text=''
    changes.append({'location':'body/'+prefix,'before':old,'after':new})
parts['word/document.xml']=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(path,'w') as z:
    for i in infos:z.writestr(i,parts[i.filename])
log.write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
