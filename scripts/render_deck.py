#!/usr/bin/env python3
"""Local PPTX rendering and pixel comparison. Optional Pillow, LibreOffice, Poppler."""
import argparse, json, os, pathlib, subprocess, tempfile, shutil, re
from PIL import Image, ImageChops, ImageOps, ImageDraw

def office_bin():
    """LibreOffice command is `libreoffice` on Linux but `soffice` on macOS/Windows installs."""
    for name in ('libreoffice','soffice'):
        found=shutil.which(name)
        if found: return found
    mac='/Applications/LibreOffice.app/Contents/MacOS/soffice'
    return mac if pathlib.Path(mac).is_file() else None
def render_env():
    """headless LibreOffice may ignore user-installed fonts unless fontconfig is pointed at the system config."""
    env=dict(os.environ)
    if 'FONTCONFIG_FILE' not in env:
        for c in ('/opt/homebrew/etc/fonts/fonts.conf','/usr/local/etc/fonts/fonts.conf'):
            if pathlib.Path(c).is_file(): env['FONTCONFIG_FILE']=c;break
    return env
def run(cmd):
    subprocess.run(cmd, check=True, capture_output=True, text=True, timeout=180, env=render_env())
def render(src,out,dpi):
    src=pathlib.Path(src).resolve(); out=pathlib.Path(out).resolve()
    if not src.is_file() or src.suffix.lower()!='.pptx': raise ValueError('Expected existing PPTX')
    if out.exists(): raise ValueError('Output directory must not exist')
    office=office_bin()
    if not office: raise RuntimeError('Missing LibreOffice (looked for libreoffice, soffice)')
    if not shutil.which('pdftoppm'): raise RuntimeError('Missing pdftoppm')
    out.mkdir(parents=True)
    with tempfile.TemporaryDirectory() as tmp:
        run([office,'-env:UserInstallation='+pathlib.Path(tmp).as_uri(),'--headless','--convert-to','pdf','--outdir',str(out),str(src)])
    pdf=out/(src.stem+'.pdf')
    if not pdf.is_file(): raise RuntimeError('PDF conversion produced no file')
    run(['pdftoppm','-r',str(dpi),'-png',str(pdf),str(out/'page')])
    pages=pagefiles(out)
    if not pages: raise RuntimeError('No page renders')
    # contact sheets in batches to avoid huge images
    for start in range(0,len(pages),24):
        batch=pages[start:start+24]; sheet=Image.new('RGB',(960,200*((len(batch)+2)//3)), 'white'); draw=ImageDraw.Draw(sheet)
        for i,p in enumerate(batch):
            with Image.open(p) as im: tile=ImageOps.contain(im.convert('RGB'),(310,175))
            x=i%3*320;y=i//3*200;sheet.paste(tile,(x,y));draw.text((x+4,y+177),str(start+i+1),fill='black')
        sheet.save(out/f'contact-{start//24+1}.png')
    report={'pages':len(pages),'dpi':dpi,'renderer':'LibreOffice + Poppler','visual_review':'NOT RUN','files':[p.name for p in pages]}
    (out/'render.json').write_text(json.dumps(report,indent=2));return report

def pagefiles(folder):
    return sorted((p for p in pathlib.Path(folder).glob('page-*.png') if re.fullmatch(r'page-\d+\.png',p.name)),key=lambda p:int(p.stem.split('-')[-1]))
def compare(before,after,out):
    a,b=pagefiles(before),pagefiles(after);out=pathlib.Path(out)
    if not a or not b: raise ValueError('Missing page images')
    out.mkdir(parents=True,exist_ok=False); rows=[]
    for i in range(max(len(a),len(b))):
        if i>=min(len(a),len(b)): rows.append({'page':i+1,'status':'missing_page'});continue
        with Image.open(a[i]) as x,Image.open(b[i]) as y:
            x=x.convert('RGB');y=y.convert('RGB')
            if x.size!=y.size: rows.append({'page':i+1,'status':'size_mismatch'});continue
            d=ImageChops.difference(x,y); r,g,bl=d.split(); mask=ImageChops.lighter(ImageChops.lighter(r,g),bl); hist=mask.histogram(); changed=mask.width*mask.height-hist[0]; bbox=mask.getbbox()
            if changed: ImageOps.autocontrast(mask).save(out/f'diff-{i+1}.png')
            rows.append({'page':i+1,'status':'different' if changed else 'identical_pixels','changed_pixels':changed,'fraction':changed/(mask.width*mask.height),'bbox':bbox})
    report={'before_pages':len(a),'after_pages':len(b),'comparison':rows,'note':'Compare same renderer, DPI, fonts and environment; pixel differences are review signals.'};(out/'diff.json').write_text(json.dumps(report,indent=2));return report
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True);r=s.add_parser('render');r.add_argument('pptx');r.add_argument('out');r.add_argument('--dpi',type=int,default=144);d=s.add_parser('compare');d.add_argument('before');d.add_argument('after');d.add_argument('out');a=p.parse_args()
    if a.cmd=='render' and not 36<=a.dpi<=300: p.error('dpi must be 36–300')
    print(json.dumps(render(a.pptx,a.out,a.dpi) if a.cmd=='render' else compare(a.before,a.after,a.out),indent=2))
