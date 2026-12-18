from pathlib import Path
from PIL import Image,ImageChops
from pdf2image import convert_from_path
import json,os
out=Path(__file__).parent
os.environ['PATH']='C:/Users/Khoa/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'+os.pathsep+os.environ['PATH']
changed=[]
for p in (out/'final-v4').glob('page-*.png'):
    old=out/'final-v2'/p.name
    if not old.exists() or ImageChops.difference(Image.open(old).convert('RGB'),Image.open(p).convert('RGB')).getbbox() is not None:changed.append(int(p.stem.split('-')[1]))
changed.sort()
(out/'changed_rendered_pages.json').write_text(json.dumps(changed),encoding='utf-8')
print('Changed compared to fully inspected v2:',changed)
pdf=next((out/'final-v4').glob('*.pdf'))
folder=out/'detail-pages';folder.mkdir(exist_ok=True)
for p in [65,69,79,85,112,113,121,122]:
    im=convert_from_path(str(pdf),dpi=150,first_page=p,last_page=p)[0]
    im.save(folder/f'page-{p}.png')
