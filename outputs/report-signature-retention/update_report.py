import copy, hashlib, json, shutil
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E

ROOT=Path(__file__).resolve().parents[2]
OUT=Path(__file__).parent
SOURCE=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_danh_muc_bang_hinh_20261120.docx'
FINAL=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
BACKUP=ROOT/'backup/bao_cao/truoc_bao_toan_chu_ky'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W='{'+NS['w']+'}'
BACKUP.mkdir(parents=True,exist_ok=True)
if not (BACKUP/SOURCE.name).exists():shutil.copy2(SOURCE,BACKUP/SOURCE.name)
with ZipFile(SOURCE) as z:parts={i.filename:z.read(i.filename) for i in z.infolist()}; infos=z.infolist()
tree=E.fromstring(parts['word/document.xml']);body=tree.find('w:body',NS);blocks=list(body)
def text(p):return ''.join(p.xpath('.//w:t/text()',namespaces=NS))
changes=[]
def rewrite(p,new,location):
    old=text(p);nodes=p.xpath('.//w:t',namespaces=NS)
    if not nodes:
        run=E.SubElement(p,W+'r');nodes=[E.SubElement(run,W+'t')]
    nodes[0].text=new;nodes[0].set('{http://www.w3.org/XML/1998/namespace}space','preserve')
    for n in nodes[1:]:n.text=''
    changes.append({'location':location,'before':old,'after':new})
edits={
255:'Đồ án kết hợp nhận diện ký tự quang học và chữ ký số để hỗ trợ số hóa, luân chuyển và kiểm tra tài liệu điện tử. OCR cung cấp nội dung để đối chiếu; chữ ký số hỗ trợ xác minh người ký và phát hiện thay đổi đối với dữ liệu đã ký. Phạm vi triển khai sử dụng CA nội bộ phục vụ thử nghiệm, không mặc định thay thế chứng thư nghiệp vụ hoặc xác lập giá trị pháp lý cho mọi văn bản.',
299:'An toàn tài liệu điện tử: xây dựng cơ chế ký và xác minh PDF theo vai trò, kiểm tra tính toàn vẹn và nhận diện người ký thông qua chứng thư. Phân biệt chữ ký đã nằm trong tài liệu với trạng thái chứng thư dùng để ký; bảo toàn bằng chứng khi hồ sơ kiểm thử bị xóa.',
334:'Ký số pháp nhân: thực hiện bước ký của Ban Giám hiệu đối với công văn đi trước phát hành. Bản thử nghiệm dùng chứng thư gắn danh tính người thực hiện do CA nội bộ cấp; chưa tích hợp dịch vụ chứng thực nghiệp vụ bên ngoài.',
346:'Ban Giám hiệu: phê duyệt cuối cùng chiều đi, ký chỉ đạo chiều đến và ký theo bước pháp nhân trước khi Văn thư phát hành. Hệ thống ghi đúng danh tính thực hiện bằng chứng thư CA nội bộ trong phạm vi thử nghiệm.',
371:'Ký số pháp nhân: xác nhận bước phê duyệt cuối cùng của công văn đi bằng chứng thư gắn với tài khoản Ban Giám hiệu; không tự thay thế con dấu hoặc quy trình chứng thực nghiệp vụ bên ngoài.',
422:'Ký số pháp nhân: Sign Service ký PDF theo tài khoản Ban Giám hiệu và ghi nhận bước phê duyệt công văn đi. Chứng thư do CA nội bộ cấp phục vụ kiểm thử; chưa tích hợp chứng thư nghiệp vụ bên ngoài, vì vậy không mặc định tương đương con dấu vật lý.',
489:'Xóa mềm dự thảo không áp dụng cho hồ sơ đã trình, phân công, ký, phát hành hoặc tiếp nhận chính thức. Trong giai đoạn kiểm thử, Admin được hủy rồi xóa vĩnh viễn hồ sơ theo lý do, tên xác nhận và phiên bản. Bản ghi chữ ký và PDF đã ký vẫn được giữ; không cấp quyền xóa chữ ký cho Admin. Khôi phục chỉ áp dụng với bản nháp còn đủ điều kiện.',
539:'Xóa mềm được thực hiện trong giao dịch có kiểm soát đồng thời với trình duyệt, phân công, tiếp nhận và ký. Thao tác hủy giữ hồ sơ, tệp và lịch sử. Xóa vĩnh viễn hồ sơ kiểm thử vẫn giữ Signatures và các PDF bằng chứng; chỉ dọn tệp không còn tham chiếu và không thuộc danh sách cần bảo toàn.',
588:'Tính bất đồng bộ: tải tệp chỉ lưu nguồn; OCR được yêu cầu trong chi tiết công văn khi Văn thư hoặc Admin chọn model và tối đa 5 trang. API lưu tác vụ, trả HTTP 202; Kafka phân phối JobId và PostgreSQL giữ trạng thái. Khi tác vụ còn Queued hoặc Running, hệ thống chặn trình duyệt cả hai chiều; kết thúc OCR không tự chuyển hồ sơ sang bước ký.',
598:'Xác thực yêu cầu ký: Gateway kiểm tra JWT trước khi chuyển yêu cầu. Sign Service tiếp tục xác thực, kiểm tra vai trò, tài khoản hiện hành, phạm vi đơn vị và điều kiện của bước ký; không nhận danh tính người ký tùy ý từ client.',
600:'- Ký số và bảo toàn bằng chứng',
601:'Sign Service tạo và sử dụng cặp khóa RSA cùng chứng thư X.509 do CA nội bộ cấp. Khóa người dùng có độ dài 2048 bit, sinh bằng bộ sinh ngẫu nhiên mật mã và lưu trong PFX phía máy chủ. Không yêu cầu bảng vẽ chữ ký, ảnh nét ký hoặc khóa được suy ra từ hình chữ ký.',
602:'Quy trình ký số: dùng khóa riêng RSA với SHA-256/CMS, ký nối tiếp trên PDF để giữ các chữ ký trước. Chữ ký không cần có hình hiển thị trên trang. Xác minh kiểm tra tính toàn vẹn, chuỗi tin cậy nội bộ, thời hạn và trạng thái thu hồi chứng thư; chữ ký cuối phải bao phủ toàn bộ PDF hiện hành.',
603:'Thu hồi chứng thư và xóa chữ ký là hai thao tác khác nhau. Admin có thể thu hồi chứng thư để chặn sử dụng tiếp trong hệ thống; chữ ký đã nhúng trong PDF và bản ghi đối soát vẫn được lưu. Cơ chế hiện tại kiểm tra trạng thái chứng thư ở thời điểm xác minh, chưa có dịch vụ dấu thời gian tin cậy để kết luận đầy đủ hiệu lực tại thời điểm ký.',
606:'Lưu vết trên MinIO: mỗi lượt ký giữ một PDF tương ứng tại Signatures.SignedFilePath; bản hiện hành được tham chiếu bởi Documents.SignedPdfPath. Khi xóa hồ sơ kiểm thử, DocumentPurgeRecords.RetainedSignedFilesJson giữ danh sách object phải bảo toàn để tác vụ cleanup không xóa PDF bằng chứng. Chưa có trang tra cứu riêng cho kho bằng chứng của hồ sơ đã xóa.',
614:'Mô hình triển khai gồm 19 bảng nghiệp vụ và vận hành với 156 cột: Identity Service quản lý 9 bảng; Document Service quản lý 7 bảng; Sign Service quản lý Signatures; API Gateway quản lý 2 bảng. Cột mới RetainedSignedFilesJson thuộc DocumentPurgeRecords; không tạo thêm bảng chữ ký hoặc bảng chứng thư. Lịch sử migration là hạ tầng kỹ thuật, không tính vào 19 bảng.',
618:'Chứng thư và khóa riêng được Sign Service quản lý bằng PFX tại volume, không có bảng UserCertificates. PDF đã ký nhúng chứng thư công khai phục vụ xác minh; thu hồi chứng thư không xóa PDF bằng chứng. Dấu vết thu hồi nội bộ được lưu riêng theo fingerprint. Kafka chuyển lệnh, PostgreSQL giữ trạng thái OCR và outbox.',
658:'Dịch vụ quản lý: Sign Service. DocId và SignerId là tham chiếu logic, không có FK tới Documents hoặc AppUsers để bằng chứng tồn tại sau khi hồ sơ làm việc bị xóa. Có index DocId. PostgreSQL cho thêm chữ ký mới nhưng chặn UPDATE, DELETE và TRUNCATE Signatures. PDF tại SignedFilePath chứa chữ ký mật mã và chứng thư công khai; bản ghi lưu người ký, loại ký và thời điểm để đối soát.',
682:'Dịch vụ quản lý: Document Service. DocId duy nhất, không có FK đến Documents. Bảng lưu dấu vết xóa và các object cần kiểm tra dọn; RetainedSignedFilesJson giữ danh sách PDF ký phải bảo toàn. Cleanup chỉ xóa object không còn tham chiếu và không nằm trong danh sách bảo vệ; FilesCleanedAt ghi hoàn tất phần được phép dọn. Đây không phải bản sao đầy đủ để khôi phục công văn.',
709:'Mỗi lượt ký lưu PDF và bản ghi Signatures. Trigger PostgreSQL chặn sửa, xóa và làm rỗng bảng bằng chứng, kể cả thao tác xuất phát từ Admin trong ứng dụng. Xóa hồ sơ không cascade tới Signatures. Khóa sửa nội dung sau ký và kiểm soát phiên bản tiếp tục áp dụng. PostgreSQL và MinIO không cùng transaction nên vẫn cần đối soát lỗi giữa các bước.',
710:'Xóa mềm/hủy giữ hồ sơ và tệp. Xóa vĩnh viễn hồ sơ kiểm thử giữ Signatures, PDF đã ký và nhật ký DocumentPurgeRecords. RetainedSignedFilesJson bảo vệ object qua các lần cleanup và thử lại; nguồn chưa ký hết tham chiếu vẫn được dọn. Khi nâng cấp, các object còn chờ dọn của purge cũ được giữ thận trọng; dữ liệu đã xóa hoàn tất không tự khôi phục.',
725:'OCR chỉ được chạy trong chi tiết công văn, sử dụng tệp đã đính kèm; đường dẫn quét độc lập cũ chuyển về danh sách. Văn thư hoặc Admin chọn model và trang trong phạm vi hồ sơ Nháp hoặc Trả sửa. Thiếu tệp phải tải lên trước; Word hoàn chỉnh không OCR. Chuyên viên xem kết quả theo quyền.',
733:'Giao diện gửi POST /api/documents/{id}/ocr-jobs. Document Service lưu tác vụ và trả HTTP 202; outbox phát JobId qua Kafka. Mỗi công văn chỉ có một tác vụ Queued/Running. Trong thời gian này, yêu cầu trình duyệt hai chiều bị chặn bằng giao dịch giữ khóa hàng; không hủy OCR để trình hồ sơ. Sau khi OCR kết thúc, người dùng chủ động kiểm tra và trình lại.',
784:'Ký số hiện dùng CA nội bộ và khóa PFX tại máy chủ; không cần chữ ký viết tay. Xác minh kiểm tra tính toàn vẹn, độ tin cậy nội bộ, thời hạn và trạng thái thu hồi hiện tại. Bản ghi chữ ký và PDF bằng chứng được giữ khi xóa hồ sơ kiểm thử. Chưa tích hợp dấu thời gian tin cậy, chưa có trang tra cứu kho bằng chứng riêng và không tự phục hồi bằng chứng đã bị xóa trước nâng cấp.'
}
for i,new in edits.items():rewrite(blocks[i],new,f'body[{i}]')
# Extend the existing schema table using its own row/cell formatting.
table=blocks[683]
row=copy.deepcopy(table.findall('w:tr',NS)[-1])
for cell,value in zip(row.findall('w:tc',NS),['13','RetainedSignedFilesJson','jsonb','NOT NULL; mặc định []','Danh sách object PDF đã ký phải giữ, không dọn cùng hồ sơ.']):
    ps=cell.findall('w:p',NS);rewrite(ps[0],value,'DocumentPurgeRecords/new-column')
    for p in ps[1:]:cell.remove(p)
table.append(row)
# Correct cleanup semantics in the same table.
for tr in table.findall('w:tr',NS)[1:]:
    cells=tr.findall('w:tc',NS)
    if text(cells[1])=='FilesCleanedAt':rewrite(cells[4].find('w:p',NS),'Hoàn tất dọn object được phép xóa; PDF ký vẫn được giữ.','DocumentPurgeRecords/FilesCleanedAt')
    if text(cells[1])=='ObjectNamesJson':rewrite(cells[4].find('w:p',NS),'Object được xét dọn sau khi loại trừ tham chiếu và tệp bảo vệ.','DocumentPurgeRecords/ObjectNamesJson')
# Add explicit certificate/signature permissions while preserving the matrix grid.
matrix=blocks[481]
for values in [ ['Thu hồi chứng thư số','X','','','',''], ['Xóa chữ ký đã ký','','','','',''] ]:
    tr=copy.deepcopy(matrix.findall('w:tr',NS)[-1])
    for cell,value in zip(tr.findall('w:tc',NS),values):
        rewrite(cell.find('w:p',NS),value,'permission-matrix/'+values[0])
    matrix.append(tr)
# API descriptions distinguish deleting a record and revoking a certificate.
for ti,route,column,value in [(806,'POST /{id}/purge',1,'Xóa hồ sơ; giữ chữ ký và PDF đã ký'),(819,'DELETE /certificates/{userId}',1,'Thu hồi chứng thư; không xóa chữ ký cũ')]:
    for tr in blocks[ti].findall('w:tr',NS)[1:]:
        cells=tr.findall('w:tc',NS)
        if text(cells[0])==route:rewrite(cells[column].find('w:p',NS),value,'API/'+route)
# Signed-evidence test supplements existing result/acceptance tables.
def add_test_row(index,values):
    tr=copy.deepcopy(blocks[index].findall('w:tr',NS)[-1])
    for cell,value in zip(tr.findall('w:tc',NS),values):
        ps=cell.findall('w:p',NS);rewrite(ps[0],value,f'tests/{index}')
        for p in ps[1:]:cell.remove(p)
    blocks[index].append(tr)
add_test_row(769,['KT09. Xóa hồ sơ kiểm thử đã có chữ ký.','Hồ sơ bị xóa; bản ghi và PDF đã ký còn nguyên. Sửa/xóa/làm rỗng bảng chữ ký bị chặn.','33 ca backend và 2 ca giao diện trong đợt bảo toàn bằng chứng đạt. PostgreSQL cô lập; PDF/chứng thư fixture. Không xóa hồ sơ nghiệp vụ thật.','Đạt tự động'])
add_test_row(832,['KT09','Bảo toàn chữ ký và PDF khi xóa hồ sơ kiểm thử','☐','☐',''])
settings=E.fromstring(parts['word/settings.xml'])
update=settings.find('w:updateFields',NS)
if update is None:update=E.SubElement(settings,W+'updateFields')
update.set(W+'val','true')
parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
parts['word/document.xml']=E.tostring(tree,xml_declaration=True,encoding='UTF-8',standalone=True)
with ZipFile(FINAL,'w') as z:
    for i in infos:z.writestr(i,parts[i.filename])
(OUT/'changes.json').write_text(json.dumps(changes,ensure_ascii=False,indent=2),encoding='utf-8')
(OUT/'artifact.md').write_text(f'''# Contract for the thesis update
Reference: {SOURCE}
Reference SHA256: {hashlib.sha256(SOURCE.read_bytes()).hexdigest()}
Final: {FINAL}
Retain the original two covers, sections, margins, styles, headings, numbering, images, captions and relationships.
Only document text, one schema row, two permission rows, one test result row, one acceptance row and updateFields are edited by the package patch.
The source uses Times New Roman, numbered academic chapters and existing table grids; no new design preset is applied.
Native Word refreshes TOC and page references in the final working file; native Word PDF export feeds the packaged render_docx.py rasterizer.
Use page PNGs for all-page QA and high-resolution crops for the modified schema, permissions and signing sections.
Scope: immutable signed evidence, revocation distinction, test-document purge, current OCR submission lock and matching database design.
''',encoding='utf-8')
print(str(FINAL))
