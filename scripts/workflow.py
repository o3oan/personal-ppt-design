"""Presentation CLI: explicit environment diagnosis, compilation and evidence-bound QA."""
import subprocess
import argparse, importlib.metadata as md, json, os, platform, shutil, sys, hashlib
from pathlib import Path
from jsonschema import ValidationError
BASE=Path(__file__).resolve().parents[1]
PACKAGES=('python-pptx','Pillow','numpy','fonttools','jsonschema','lxml','PyMuPDF','CairoSVG','defusedxml')
def doctor():
    packages={}
    for n in PACKAGES:
        try: packages[n]=md.version(n)
        except md.PackageNotFoundError: packages[n]=None
    from render_deck import office_bin,render_env
    tools={n:shutil.which(n) for n in ('libreoffice','pdftoppm','pdffonts','fc-list','fc-cache','node')}
    tools['libreoffice']=office_bin()  # also finds `soffice` (macOS/Windows)
    tools['fontconfig_file_for_render']=render_env().get('FONTCONFIG_FILE')
    fonts={'status':'UNKNOWN'}
    try:
        from font_install import preflight
        inventory=preflight()
        fonts={key: value for key, value in inventory.items() if key != 'prompt'}
        if fonts['status']=='ASK_CONSENT': fonts['status']='INCOMPLETE'
    except Exception as e: fonts={'status':'UNKNOWN','detail':str(e)}
    return {'platform':platform.platform(),'python':sys.version,'packages':packages,'tools':tools,'optional_font_inventory':fonts,'status':'READY_FOR_LOCAL_CHECKS' if all(packages.values()) and tools['libreoffice'] and tools['pdftoppm'] and tools['pdffonts'] else 'DEPENDENCY_REVIEW','limitations':['Without pdffonts the rendered-font comparison cannot run (render_check becomes PASS_FONTS_UNVERIFIED).','No automatic install; actual imports and execution may still fail.','This is the executing environment, not necessarily the user device.','Office playback and platform activation are not certified.']}
def verify_package(root=BASE):
    root=Path(root); expected=json.loads((root/'package-manifest.json').read_text()); actual={p.relative_to(root).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in root.rglob('*') if p.is_file() and p.name not in ('package-manifest.json','.DS_Store') and not {'__pycache__','.git','.venv'} & set(p.relative_to(root).parts) and p.suffix!='.pyc'}
    return {'status':'PASS' if expected==actual else 'FAIL','missing':sorted(set(expected)-set(actual)),'extra':sorted(set(actual)-set(expected)),'changed':sorted(k for k in expected.keys() & actual.keys() if expected[k]!=actual[k]),'files':len(actual)}
def build(specfile,root,outdir,font_decision=None):
    from font_install import selected_preflight
    from pptx_compiler import compile_deck
    from qa_engine import run_fresh,audit
    spec=json.loads(Path(specfile).read_text())
    families={spec["font"], *(item["font"] for item in spec.get("information", []))}
    families.update(style["font"] for style in spec.get("appearance", {}).get("text_styles", {}).values() if "font" in style)
    f=selected_preflight(sorted(families))
    if f['status']!='AVAILABLE' and font_decision!='continue-with-approved-font':return {'status':'FONT_DECISION_REQUIRED','font_preflight':f}
    outdir=Path(outdir);outdir.mkdir(parents=True,exist_ok=False)
    deck=outdir/'deck.pptx'
    def write(n,v): (outdir/n).write_text(json.dumps(v,ensure_ascii=False,indent=2))
    write('font-preflight.json',{'preflight':f,'decision':font_decision})
    report=compile_deck(spec,Path(root),deck);write('compile-report.json',report)
    try:
        binding, pdf = run_fresh(deck, outdir / 'renders')
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        qa = audit(deck, spec=spec, compile_report=report)
        qa['render_error'] = str(exc)
    else:
        qa = audit(deck, outdir / 'renders', spec, report, pdf, binding)
    write('qa.json', qa)
    result={'status':qa['status'],'artifact':str(deck),'gates':qa['gates'],'render_check':qa['render_check'],'findings':len(qa['findings']),'note':'Local checks only; independent G1–G4 review required.'};write('result.json',result);return result
def _accent_label(p):
    from spec_builder import accent_is_focus
    return '強調色' if accent_is_focus(p) else '輔助色（淺，不作文字）'
def list_palettes():
    """Readable list of the preset palettes (config/design-palettes.json) for a user who wants to change the colours."""
    data=json.loads((Path(__file__).resolve().parents[1]/'config'/'design-palettes.json').read_text(encoding='utf-8'));out=[]
    for p in data['palettes']:
        t=f"{p['id']}　{p['name']}"+(f"（{p['variant_of']} 的另一版本）" if p.get('variant_of') else '')
        t+=f"\n  適用：{p['use']}\n  背景 {p['background']}　文字 {p['ink']}　主色 {p['primary']}　{_accent_label(p)} {p['accent']}"
        if 'title' in p:t+=f"　大標 {p['title']}"
        if 'dark_background' in p:t+=f"\n  深色頁：背景 {p['dark_background']}　文字 {p['dark_ink']}　主色 {p['dark_primary']}　強調色 {p['dark_accent']}"
        for k,v in p.get('color_roles',{}).items():t+=f"\n  {k}：{v}"
        out.append(t)
    return '\n\n'.join(out)
def _cjk_font():
    """First installed Traditional Chinese sans font (cairosvg does not fall back on its own); plain sans-serif if none is found."""
    import subprocess
    try:listing=subprocess.run(['fc-list',':lang=zh-tw','family'],capture_output=True,text=True).stdout
    except OSError:return 'sans-serif'
    for name in ('GenSenRounded2 TC','Noto Sans TC','Source Han Sans TC','PingFang TC','Microsoft JhengHei','Heiti TC'):
        if name in listing:return name
    return 'sans-serif'
def _draw_svg_subset(elements,W,H,out):
    """Draw the preview's rect and text elements with Pillow, for machines without the cairo library."""
    from PIL import Image,ImageDraw,ImageFont
    from xml.etree import ElementTree as ET
    from font_manager import resolve
    face=next((f for name in ('Source Han Sans TC','GenSenRounded2 TW','PingFang TC','Microsoft JhengHei')
               for f in resolve(name)['faces'] if 'error' not in f),None)
    im=Image.new('RGB',(W,H),'#FFFFFF');d=ImageDraw.Draw(im);colour=lambda v:None if v in (None,'none') else v
    for e in ET.fromstring('<svg>'+''.join(elements)+'</svg>'):
        a=e.attrib;x,y=float(a.get('x',0)),float(a.get('y',0))
        if e.tag=='rect':
            d.rectangle([x,y,x+float(a['width']),y+float(a['height'])],fill=colour(a.get('fill')),outline=colour(a.get('stroke')),width=max(1,round(float(a.get('stroke-width',1)))))
        else:
            size=int(a['font-size'])
            font=ImageFont.truetype(face['file'],size,index=face['index']) if face else ImageFont.load_default(size)
            d.text((x,y),e.text or '',fill=a['fill'],font=font,anchor='ls')
    im.save(out,'PNG')
def palette_preview(out):
    """One PNG with a mini slide per palette: page background, ink title, primary structure, accent focus bar, and the dark page when the palette has one."""
    try:import cairosvg
    except (ImportError,OSError):cairosvg=None
    from xml.sax.saxutils import escape
    from spec_builder import palettes,_contrast,accent_is_focus
    out=Path(out)
    if out.exists():raise FileExistsError(f'{out} already exists; choose a new file name')
    data=json.loads((Path(__file__).resolve().parents[1]/'config'/'design-palettes.json').read_text(encoding='utf-8'));P=data['palettes']
    W,H,cw,ch=1400,260+len(P)*0,320,180;rows=(len(P)+1)//2;H=40+rows*(ch+110);F=f'font-family="{_cjk_font()}"'
    g=[f'<rect width="{W}" height="{H}" fill="#FFFFFF"/>']
    def card(x,y,bg,ink,pri,acc,label,head=None):
        return (f'<rect x="{x}" y="{y}" width="{cw}" height="{ch}" fill="#{bg}" stroke="#C9D0D6"/>'
          f'<text x="{x+16}" y="{y+34}" font-size="18" font-weight="700" fill="#{head or ink}" {F}>{escape(label)}</text>'
          f'<rect x="{x+16}" y="{y+48}" width="40" height="4" fill="#{pri}"/>'
          f'<text x="{x+16}" y="{y+82}" font-size="12" fill="#{ink}" {F}>內文與註記使用文字色</text>'
          +''.join(f'<rect x="{x+16}" y="{y+100+i*16}" width="{w}" height="10" fill="#{acc if i==3 else "B9C0C7"}"/>' for i,w in enumerate((120,160,90,200)))
          +f'<rect x="{x+240}" y="{y+100}" width="60" height="58" fill="none" stroke="#{pri}" stroke-width="2.5"/>')
    for i,p in enumerate(P):
        x=30+(i%2)*690;y=30+(i//2)*(ch+110)
        g.append(f'<text x="{x}" y="{y+8}" font-size="20" font-weight="700" fill="#202832" {F}>{escape(p["name"])}　{p["id"]}</text>')
        g.append(card(x,y+22,p['background'],p['ink'],p['primary'],p['accent'] if accent_is_focus(p) else p['primary'],'內容頁標題',p.get('title')))
        dbg=p.get('dark_background',p['ink']);vis=lambda *c:next((k for k in c if k and _contrast(k,dbg)>=3),'FFFFFF')
        g.append(card(x+cw+20,y+22,dbg,p.get('dark_ink','FFFFFF'),vis(p.get('dark_primary'),p['primary'],p['accent'],p['line']),vis(p.get('dark_accent'),p['accent'],p['primary'],p['line']),'封面與章節頁'))
        g.append(f'<text x="{x}" y="{y+ch+50}" font-size="13" fill="#4A5560" {F}>{escape(p["use"])}</text>')
        g.append(f'<text x="{x}" y="{y+ch+70}" font-size="13" fill="#4A5560" {F}>背景 {p["background"]}　文字 {p["ink"]}　主色 {p["primary"]}　{_accent_label(p)} {p["accent"]}</text>')
    if cairosvg is None:
        _draw_svg_subset(g,W,H,out);return str(out)
    cairosvg.svg2png(bytestring=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">{"".join(g)}</svg>'.encode(),write_to=str(out))
    return str(out)
if __name__=='__main__':
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True);s.add_parser('doctor');s.add_parser('verify-package');pl=s.add_parser('palettes');pl.add_argument('--preview',metavar='OUT.png',help='also write a swatch preview image (new file)');b=s.add_parser('build');b.add_argument('spec');b.add_argument('--root',required=True);b.add_argument('--outdir',required=True);b.add_argument('--font-decision',choices=['continue-with-approved-font']);a=p.parse_args()
    if a.cmd=='palettes':
        print(list_palettes())
        if a.preview:
            try:print('preview:',palette_preview(a.preview))
            except FileExistsError as exc:print(str(exc),file=sys.stderr);sys.exit(1)
        sys.exit(0)
    try:
        r=doctor() if a.cmd=='doctor' else verify_package() if a.cmd=='verify-package' else build(a.spec,a.root,a.outdir,a.font_decision)
    except (ValueError,KeyError,FileExistsError,ValidationError) as exc:
        if os.environ.get('PERSONAL_DESIGN_DEBUG'):raise
        if isinstance(exc,ValidationError):exc=ValueError('spec validation: '+exc.message+' at '+'/'.join(map(str,exc.absolute_path)))
        print(json.dumps({'status':'FAIL','error':type(exc).__name__,'detail':str(exc),'hint':'Set PERSONAL_DESIGN_DEBUG=1 for the full traceback. Output and project folders must be new.'},ensure_ascii=False,indent=2));sys.exit(1)
    print(json.dumps(r,ensure_ascii=False,indent=2));sys.exit(1 if r['status']=='FAIL' else 0 if r['status'] in ('PASS','READY_FOR_LOCAL_CHECKS') else 3)
