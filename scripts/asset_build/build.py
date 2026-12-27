"""Build all sixty asset pages, hand-drawn and flat. Usage: python build.py OUT_DIR  (needs python-pptx, fontTools, Pillow)"""
import os, sys, pathlib, subprocess, tempfile
from pptx import Presentation
import handline as H
from bodies import BODIES, LIMBS, reshape

here = pathlib.Path(__file__).resolve().parent
out = pathlib.Path(sys.argv[1]).resolve()
out.mkdir(parents=True, exist_ok=True)
work = pathlib.Path(tempfile.mkdtemp(prefix='library-'))    # the drawing scripts refuse to overwrite
env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(here), str(here.parent)]), PYTHONDONTWRITEBYTECODE='1')
subprocess.run([sys.executable, str(here / 'all_assets.py'), str(work / 'base.pptx')], check=True, cwd=work, env=env)
subprocess.run([sys.executable, str(here / 'library.py')], check=True, cwd=work, env=env)

deck = Presentation(work / 'source.pptx')
for slide in deck.slides:
    for shape in slide.shapes:
        for name, profile in BODIES.items():
            if shape.shape_type == 6 and shape.name.endswith(name):
                reshape(shape, profile, LIMBS.get(name)); print('reshaped', shape.name)
shaped = work / '全部.pptx'
deck.save(shaped)

CALM = ('小屋', '商店', '學校', '大樓', '圖書館', '路標', '晚禮服')
finished = work / '手繪全部.pptx'
H.apply(str(shaped), str(finished), level=lambda name: 'steady' if any(k in name for k in CALM) else 'loose')
for style, source, names in (('手繪', finished, out), ('扁平', shaped, out / '扁平版')):
    names.mkdir(exist_ok=True)
    for label, keep in (('01-35', range(0, 35)), ('36-60', range(35, 60))):
        part = Presentation(source)
        ids = part.slides._sldIdLst
        for n, sld in reversed(list(enumerate(ids))):
            if n not in keep:
                part.part.drop_rel(sld.rId); ids.remove(sld)
        part.save(names / f'{style}素材庫-{label}.pptx')
print('done', len(deck.slides._sldIdLst))
