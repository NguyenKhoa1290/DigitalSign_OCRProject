import json,re,hashlib
from pathlib import Path
from urllib.parse import unquote
root=Path(__file__).resolve().parents[2]
files=[root/p for p in [
'tai_lieu/README.md','tai_lieu/05_bao_cao/README.md',
'tai_lieu/06_thiet_ke_he_thong/README.md','tai_lieu/06_thiet_ke_he_thong/CO_SO_DU_LIEU.md',
'tai_lieu/06_thiet_ke_he_thong/KY_SO_TU_WORD_OCR_VA_XAC_MINH_PDF.md',
'tai_lieu/06_thiet_ke_he_thong/PHAN_QUYEN_XOA_CONG_VAN.md',
'tiendo/1_kien_truc.md','tiendo/3_nhat_ky.md','tiendo/5_co_so_ha_tang_db.md','tiendo/7_test_cases.md']]
checked=[];missing=[]
for file in files:
    text=file.read_text(encoding='utf-8');assert '\ufffd' not in text
    for raw in re.findall(r'\]\(([^)]+)\)',text):
        target=raw.split('#')[0].strip('<>')
        if not target or re.match(r'^[a-z]+://',target):continue
        path=(file.parent/unquote(target)).resolve()
        checked.append({'source':str(file.relative_to(root)),'target':target,'exists':path.exists()})
        if not path.exists():missing.append(checked[-1])
result={'files':len(files),'links':len(checked),'missing':missing}
(Path(__file__).parent/'documentation-verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps(result,ensure_ascii=False,indent=2))
