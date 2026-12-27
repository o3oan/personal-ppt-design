"""Original synthetic geometric assets, not generated or factual evidence."""
import sys,json,copy
from pathlib import Path
from PIL import Image,ImageDraw,ImageOps
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from asset_engine import audit,sha

def fixture(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=True)
    im=Image.new('RGB',(800,600),'white');d=ImageDraw.Draw(im);d.rectangle((100,100,300,450),fill='#244E78');d.ellipse((360,140,650,420),fill='#B5C7D8');d.polygon([(400,40),(520,80),(700,20)],fill='#333333');im.save(root/'original.png')
    im.crop((100,75,700,525)).save(root/'crop.png');ImageOps.colorize(im.convert('L'),'#532020','#fff4cc').save(root/'recolor.png');im.save(root/'exact.png');im.resize((80,60)).save(root/'small.png')
    other=Image.new('RGB',(800,600),'white');d=ImageDraw.Draw(other);d.polygon([(40,550),(400,40),(760,550)],fill='#244E78');d.rectangle((350,230,450,470),fill='white');other.save(root/'different.png')
    assets=[];placements=[]
    for i,n in enumerate(['original','crop','recolor','exact','small','different']):
        assets.append({'id':n,'file':n+'.png','sha256':sha(root/(n+'.png')),'origin':'original','source':'synthetic geometric fixture, not evidence','rights':{'status':'cleared','basis':'original fixture','reference':'asset_fixture.py'},'role':'explanation'})
        placements.append({'page_id':f'p{i+1}','object_id':'visual','asset_id':n,'inches':[4,3],'mode':'contain','purpose':'exercise asset checks'})
    return {'assets':assets,'placements':placements,'briefs':[],'review_ppi':150,'similarity_review_distance':.12}
if __name__=='__main__':
    root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=False);spec=fixture(root);(root/'spec.json').write_text(json.dumps(spec,indent=2));(root/'audit.json').write_text(json.dumps(audit(spec,root),indent=2))
