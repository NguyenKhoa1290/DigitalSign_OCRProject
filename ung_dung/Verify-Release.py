from pathlib import Path
from zipfile import ZipFile
import hashlib,json,plistlib,re
from lxml import etree

suite=Path(__file__).resolve().parent
root=suite.parent
out=root/'outputs/native-apps'
manifest=etree.parse(str(suite/'Android/AndroidManifest.xml'))
version=manifest.getroot().get('{http://schemas.android.com/apk/res/android}versionName')
apk=suite/f'PhatHanh/Android/HAUDocs-{version}.apk'
windows=suite/'PhatHanh/Windows/HAUDocs-Windows-x64.zip'
ios=suite/'PhatHanh/iOS/HAUDocs-iOS-source.zip'
with ZipFile(apk) as z:
    assert z.read('assets/native.js')==(suite/'Shared/native.js').read_bytes()
    assert z.read('assets/viewport.js')==(suite/'Shared/viewport.js').read_bytes()
    assert 'assets/input-focus.js' not in z.namelist()
    assert 'assets/keyboard.js' not in z.namelist()
    assert z.read('assets/pdf/viewer.mjs')==(suite/'Shared/pdf/viewer.mjs').read_bytes()
    assert 'classes.dex' in z.namelist() and 'AndroidManifest.xml' in z.namelist()
    assert all(not any(x in n.lower() for x in ['keystore','.password','.jks']) for n in z.namelist())
with ZipFile(windows) as z:
    names=z.namelist()
    assert any(n.endswith('HAUDocs.exe') for n in names)
    assert any(n.endswith('Cai-dat.ps1') for n in names)
    assert any(n.endswith('HUONG_DAN.md') for n in names)
    assert any(n.endswith('coreclr.dll') for n in names)
    assert any(n.endswith('WebView2Loader.dll') for n in names)
    assert z.read(next(n for n in names if n.endswith('HAUDocs.dll')))==(suite/'PhatHanh/Windows/HAUDocs/HAUDocs.dll').read_bytes()
    assert not any(n.endswith('.pdb') for n in names)
with ZipFile(ios) as z:
    assert any(n.endswith('project.pbxproj') for n in z.namelist())
    assert any(n.endswith('HAUDocs.xcscheme') for n in z.namelist())
plist=plistlib.loads((suite/'iOS/HAUDocs/Info.plist').read_bytes())
assert plist['CFBundleDisplayName']=='HAU Docs'
etree.parse(str(suite/'iOS/HAUDocs.xcodeproj/xcshareddata/xcschemes/HAUDocs.xcscheme'))
project=(suite/'iOS/HAUDocs.xcodeproj/project.pbxproj').read_text(encoding='utf-8')
declared=set(re.findall(r'\b([A-F0-9]{24})\s*=\s*\{',project))
references=set(re.findall(r'\b[A-F0-9]{24}\b',project))
assert references<=declared,sorted(references-declared)
files=[{'file':str(p.relative_to(suite/'PhatHanh')),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in [apk,windows,ios]]
(suite/'PhatHanh/SHA256.json').write_text(json.dumps(files,ensure_ascii=False,indent=2),encoding='utf-8')
windows_test=json.loads((out/'windows-verification.json').read_text(encoding='utf-8'))
android_test=json.loads((out/'android-browser-verification.json').read_text(encoding='utf-8'))
keyboard=json.loads((out/'chrome-viewport/verification.json').read_text(encoding='utf-8-sig'))
assert keyboard['version']==version and keyboard['physical_device_tested'] and keyboard['legacy_emulator_test']=='PASS'
result={'release_files':files,'release_matches_sources':True,'windows_runtime_bundled':True,'windows_real_domain_smoke':windows_test,'android_chromium_fixture':android_test,'android_keyboard':keyboard,'android_physical_device_tested':True,'ios_build_tested':False,'ios_project_structure_checked':True,'production_writes':0,'backend_or_database_changes':False}
(out/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps({'release_files':files,'package_checks':'PASS','ios':'source only, no build'},ensure_ascii=False,indent=2))
