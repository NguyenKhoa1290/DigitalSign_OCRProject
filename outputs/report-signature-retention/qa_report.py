import json,hashlib,math,re
from pathlib import Path
from zipfile import ZipFile
from lxml import etree as E
from PIL import Image, ImageDraw, ImageChops
from pdf2image import convert_from_path
import os,subprocess
ROOT=Path(__file__).resolve().parents[2];OUT=Path(__file__).parent
os.environ['PATH']='C:/Users/Khoa/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'+os.pathsep+os.environ['PATH']
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
source=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_danh_muc_bang_hinh_20261120.docx'
final=ROOT/'tai_lieu/05_bao_cao/Do_an_tot_nghiep_bao_toan_chu_ky_va_CSDL.docx'
with ZipFile(source) as a,ZipFile(final) as b:
    at=E.fromstring(a.read('word/document.xml'));bt=E.fromstring(b.read('word/document.xml'))
    source_text=''.join(at.xpath('//w:t/text()',namespaces=NS));final_text=''.join(bt.xpath('//w:t/text()',namespaces=NS))
    media={n:hashlib.sha256(a.read(n)).hexdigest() for n in a.namelist() if n.startswith('word/media/')}
    finalmedia={n:hashlib.sha256(b.read(n)).hexdigest() for n in b.namelist() if n.startswith('word/media/')}
    def geometry(t):return [[E.tostring(x).decode() for x in s if E.QName(x).localname in ['pgSz','pgMar','cols']] for s in t.xpath('//w:sectPr',namespaces=NS)]
    def geometry_values(t):return [[(E.QName(x).localname,sorted((E.QName(k).localname,v) for k,v in x.attrib.items())) for x in s if E.QName(x).localname in ['pgSz','pgMar','cols']] for s in t.xpath('//w:sectPr',namespaces=NS)]
    changed_media=[n for n,h in media.items() if finalmedia.get(n)!=h]
    check={'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'source_unchanged':hashlib.sha256(source.read_bytes()).hexdigest()=='a4aad312edbf5c19f019f5b286b64d7517dad9b9c8b2e98525bbdd74cebffd09','source_tables':len(at.xpath('//w:body/w:tbl',namespaces=NS)),'final_tables':len(bt.xpath('//w:body/w:tbl',namespaces=NS)),'only_intended_erd_changed':changed_media==['word/media/image14.png'],'section_geometry_preserved':geometry_values(at)==geometry_values(bt),'new_schema_column_present':'RetainedSignedFilesJson' in final_text,'new_test_present':'KT09' in final_text,'replacement_characters':final_text.count('\ufffd'),'source_paragraphs':len(at.xpath('//w:body/w:p',namespaces=NS)),'final_paragraphs':len(bt.xpath('//w:body/w:p',namespaces=NS))}
    check['source_numbering_present']='word/numbering.xml' in a.namelist();check['final_numbering_present']='word/numbering.xml' in b.namelist()
    check['package_parts_changed_by_native_field_refresh']=[n for n in a.namelist() if n in b.namelist() and a.read(n)!=b.read(n)]
    print(json.dumps(check,ensure_ascii=False,indent=2))
    assert check['source_unchanged'] and check['only_intended_erd_changed'] and check['section_geometry_preserved'] and check['source_tables']==check['final_tables'] and not check['replacement_characters']
for name in ['source-render','final']:
    pages=sorted((OUT/name).glob('page-*.png'),key=lambda p:int(p.stem.split('-')[1]));check[name+'_pages']=len(pages)
    for start in range(0,len(pages),4):
        opened=[Image.open(p).convert('RGB') for p in pages[start:start+4]]
        width=max(im.width for im in opened);height=max(im.height for im in opened)
        canvas=Image.new('RGB',(width*2,height*2+48),'#b9c0c8');draw=ImageDraw.Draw(canvas)
        for i,(p,im) in enumerate(zip(pages[start:start+4],opened)):
            x=(i%2)*width;y=(i//2)*height+24;canvas.paste(im,(x,y));draw.text((x+10,y-20),p.stem,fill='black')
        folder=OUT/(name+'-contacts');folder.mkdir(exist_ok=True)
        canvas.save(folder/f'pages-{start+1:03d}-{min(start+4,len(pages)):03d}.png')
check['covers_pixel_identical']=all(ImageChops.difference(Image.open(OUT/'source-render'/f'page-{p}.png').convert('RGB'),Image.open(OUT/'final'/f'page-{p}.png').convert('RGB')).getbbox() is None for p in [1,2])
pdf=OUT/'final'/(final.stem+'.pdf')
subprocess.run(['docker','run','--rm','-v',str(ROOT)+':/work','hau/report-tools:20261105','pdftotext','-layout','/work/outputs/report-signature-retention/final/'+pdf.name,'/work/outputs/report-signature-retention/final_pdf_text.txt'],check=True)
texts=(OUT/'final_pdf_text.txt').read_text(encoding='utf-8').split('\f')
check['field_errors']=sum(t.count('Error!') for t in texts)
check['final_sha256']=hashlib.sha256(final.read_bytes()).hexdigest()
assert check['field_errors']==0 and check['covers_pixel_identical']
terms=['RetainedSignedFilesJson','Xóa chữ ký đã ký','Thu hồi chứng thư và xóa chữ ký','Bảng 2.6.3.14','KT09','không yêu cầu bảng vẽ']
check['changed_pages']={term:[i+1 for i,t in enumerate(texts) if term in t] for term in terms}
(OUT/'qa.json').write_text(json.dumps(check,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in check.items() if k!='package_parts_changed_by_native_field_refresh'},ensure_ascii=False,indent=2))
