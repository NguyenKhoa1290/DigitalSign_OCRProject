from pathlib import Path
from PIL import Image
root=Path(__file__).resolve().parent
source=root.parent/'Frontend/wwwroot/images/hau-logo.png'
logo=Image.open(source).convert('RGBA')
square=Image.new('RGBA',(1024,1024),'white')
logo.thumbnail((800,800),Image.Resampling.LANCZOS)
square.alpha_composite(logo,((1024-logo.width)//2,(1024-logo.height)//2))
for target,size in [('Android/res/drawable/hau.png',192),('Windows/Assets/hau.png',256),('iOS/HAUDocs/Assets.xcassets/AppIcon.appiconset/AppIcon.png',1024)]:
    path=root/target;path.parent.mkdir(parents=True,exist_ok=True)
    square.convert('RGB').resize((size,size),Image.Resampling.LANCZOS).save(path)
square.save(root/'Windows/Assets/hau.ico',sizes=[(16,16),(32,32),(48,48),(64,64),(128,128),(256,256)])
print('Generated app icons from existing HAU logo')
