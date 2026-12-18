"""Run the packaged renderer with native Word PDF conversion on Windows.
The selected runtime has Poppler/Python but no native LibreOffice executable.
"""
import importlib.util, os, subprocess, sys
from pathlib import Path
sys.stdout.reconfigure(encoding='utf-8')
runtime=Path('C:/Users/Khoa/.cache/codex-runtimes/codex-primary-runtime/dependencies')
os.environ['PATH']=str(runtime/'native/poppler/Library/bin')+os.pathsep+os.environ['PATH']
skill=Path('C:/Users/Khoa/.codex/plugins/cache/openai-primary-runtime/documents/26.1123.11515/skills/documents/render_docx.py')
spec=importlib.util.spec_from_file_location('packaged_render_docx',skill)
renderer=importlib.util.module_from_spec(spec);spec.loader.exec_module(renderer)
pdf_source=None
if '--pdf_source' in sys.argv:
    index=sys.argv.index('--pdf_source');pdf_source=str(Path(sys.argv[index+1]).resolve());del sys.argv[index:index+2]
def convert(doc_path,user_profile,convert_tmp_dir,stem,verbose=False):
    if pdf_source:return pdf_source,'Native Word PDF exported after field refresh'
    output=str(Path(convert_tmp_dir)/(stem+'.pdf'))
    command=['powershell','-NoProfile','-File',str(Path(__file__).with_name('word_export.ps1')),'-InputPath',doc_path,'-PdfPath',output]
    result=subprocess.run(command,capture_output=True,text=True,encoding='utf-8',errors='replace',timeout=240)
    if result.returncode:raise RuntimeError(result.stdout+'\n'+result.stderr)
    return output,result.stdout
renderer.convert_to_pdf=convert
sys.argv=[str(skill),*sys.argv[1:]]
renderer.main()
