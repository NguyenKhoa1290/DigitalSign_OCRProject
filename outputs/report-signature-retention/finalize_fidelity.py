import copy,json
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from PIL import Image,ImageDraw,ImageFont
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
source=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_danh_muc_bang_hinh_20261120.docx'
final=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main';R='http://schemas.openxmlformats.org/officeDocument/2006/relationships';NS={'w':W}
with ZipFile(source) as a,ZipFile(final) as b:
    infos=b.infolist();parts={i.filename:b.read(i.filename) for i in infos}
    at=E.fromstring(a.read('word/document.xml'));bt=E.fromstring(parts['word/document.xml'])
    ar={n.get('Id'):(n.get('Type'),n.get('Target')) for n in E.fromstring(a.read('word/_rels/document.xml.rels'))}
    br={(n.get('Type'),n.get('Target')):n.get('Id') for n in E.fromstring(parts['word/_rels/document.xml.rels'])}
    ab=at.find('w:body',NS);bb=bt.find('w:body',NS)
    for i in range(56):
        p=copy.deepcopy(ab[i])
        for n in p.iter():
            for key,value in list(n.attrib.items()):
                if key.startswith('{'+R+'}') and value in ar:n.set(key,br[ar[value]])
        bb.replace(bb[i],p)
    settings=E.fromstring(a.read('word/settings.xml'));u=settings.find('w:updateFields',NS)
    if u is None:u=E.SubElement(settings,'{'+W+'}updateFields')
    u.set('{'+W+'}val','true')
    parts['word/settings.xml']=E.tostring(settings,xml_declaration=True,encoding='UTF-8',standalone=True)
    parts['word/document.xml']=E.tostring(bt,xml_declaration=True,encoding='UTF-8',standalone=True)
    for n in a.namelist():
        if n.startswith(('word/media/','word/embeddings/')):parts[n]=a.read(n)
# Rebuild the affected ERD in the same dimensions and table positions.
im=Image.new('RGB',(1650,1400),'white');d=ImageDraw.Draw(im)
regular=ImageFont.truetype('C:/Windows/Fonts/arial.ttf',23);bold=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',27)
title='Nhóm hồ sơ và xử lý tài liệu';d.text((825,20),title,font=bold,fill='black',anchor='mt')
def dashed(points):
    for (x1,y1),(x2,y2) in zip(points,points[1:]):
        length=((x2-x1)**2+(y2-y1)**2)**.5
        for a in range(0,int(length),28):
            b=min(a+15,length);d.line((x1+(x2-x1)*a/length,y1+(y2-y1)*a/length,x1+(x2-x1)*b/length,y1+(y2-y1)*b/length),fill='#707070',width=2)
d.line((515,208,585,208),fill='#596579',width=3);d.line((1065,208,1135,208),fill='#596579',width=3)
d.line((825,305,1375,481),fill='#596579',width=2)
dashed([(825,305),(275,481)]);dashed([(825,305),(825,481)])
dashed([(825,305),(825,350),(560,350),(560,816),(275,816),(275,866)])
dashed([(825,305),(825,350),(1110,350),(1110,946),(1065,946)])
def box(x,y,name,lines):
    d.rectangle((x,y,x+480,y+195),outline='#64748b',width=2);d.rectangle((x+1,y+1,x+479,y+46),fill='#edf0f3')
    d.line((x,y+47,x+480,y+47),fill='#64748b',width=2);d.text((x+13,y+10),name,font=bold,fill='black')
    for i,line in enumerate(lines):d.text((x+13,y+61+i*31),line,font=regular,fill='black')
box(35,110,'DocumentTypes',['PK Id','UNIQUE TypeName'])
box(585,110,'Documents',['PK Id; FK DocTypeId','MinioPath, SignedPdfPath','CreatedById (logic)'])
box(1135,110,'DocumentProcesses',['PK Id; FK DocId','FromUserId (logic)'])
box(35,481,'Signatures',['PK Id; DocId, SignerId (logic)','SignedFilePath','Giữ bản ghi và PDF đã ký','Chặn UPDATE, DELETE, TRUNCATE'])
box(585,481,'OcrJobs',['PK Id; DocumentId (logic)','SourceVersion, PublishedAt'])
box(1135,481,'PublicDocumentLinks',['PK + FK DocumentId','UNIQUE TokenHash'])
box(35,866,'DocumentPurgeRecords',['PK Id; UNIQUE DocId','DocId không FK','ObjectNamesJson','RetainedSignedFilesJson'])
box(585,866,'OcrEditedFileCleanup',['PK ObjectName','DocumentId không FK'])
d.text((45,1310),'Nét liền: FK vật lý. Nét đứt: tham chiếu logic, kiểm tra bởi ứng dụng.',font=regular,fill='black')
d.text((45,1348),'PDF ký được giữ khi xóa hồ sơ; không thêm bảng chứng thư hoặc bảng nét ký.',font=regular,fill='black')
erd=OUT/'erd-ho-so-cap-nhat.png';im.save(erd);parts['word/media/image14.png']=erd.read_bytes()
with ZipFile(final,'w') as z:
    for i in infos:z.writestr(i,parts[i.filename])
print('Preserved cover XML and original settings; updated only the affected ERD image')
