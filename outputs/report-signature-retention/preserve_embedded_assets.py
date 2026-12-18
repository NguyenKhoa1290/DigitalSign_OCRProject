from pathlib import Path
from zipfile import ZipFile
ROOT=Path(__file__).resolve().parents[2]
source=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_danh_muc_bang_hinh_20261120.docx'
final=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
with ZipFile(source) as s,ZipFile(final) as f:
    infos=f.infolist();parts={i.filename:f.read(i.filename) for i in infos}
    for name in s.namelist():
        if name.startswith(('word/media/','word/embeddings/')):parts[name]=s.read(name)
with ZipFile(final,'w') as f:
    for i in infos:f.writestr(i,parts[i.filename])
print('Original media and embedded Visio packages restored after Word field refresh')
