#!/usr/bin/env python3
"""Exact family inventory via fontconfig; no automatic substitution or installation."""
import argparse, json, subprocess, hashlib, unicodedata, platform, os, shutil
from pathlib import Path
from fontTools.ttLib import TTFont, TTCollection

def norm(s): return unicodedata.normalize('NFKC',s).casefold().strip()
def inventory():
    if not shutil.which('fc-list'):
        system=platform.system()
        roots=([Path('/System/Library/Fonts'),Path('/Library/Fonts'),Path.home()/'Library/Fonts'] if system=='Darwin' else [Path(os.environ['WINDIR'])/'Fonts',Path(os.environ['LOCALAPPDATA'])/'Microsoft/Windows/Fonts'] if system=='Windows' else [])
        if not roots: raise RuntimeError('No supported font inventory backend')
        rows=[]; errors=[]
        for root in roots:
            if not root.exists():continue
            for p in root.rglob('*'):
                if p.suffix.lower() not in ('.ttf','.otf','.ttc','.otc'):continue
                try:
                    coll=TTCollection(p,lazy=True) if p.suffix.lower() in ('.ttc','.otc') else None
                    fs=coll.fonts if coll else [TTFont(p,lazy=True)]
                    for i,f in enumerate(fs):
                        try:
                            n=f['name']; names=list(dict.fromkeys(v for v in (n.getDebugName(1),n.getDebugName(16)) if v));rows.append(dict(families=names,style=n.getDebugName(17) or n.getDebugName(2) or '',file=str(p),index=i))
                        finally:f.close()
                except Exception as e:errors.append(str(p))
        if errors or not rows:raise RuntimeError('Native font inventory incomplete; cannot prove missing fonts')
        return rows
    raw=subprocess.check_output(['fc-list','-f','%{family}\t%{style}\t%{file}\t%{index}\n'],text=True)
    return [dict(families=f.split(','),style=s,file=p,index=int(i or 0)) for f,s,p,i in (line.split('\t') for line in raw.splitlines() if line.count('\t')==3)]
def resolve(family, sample='', style=None, rows=None):
    rows=inventory() if rows is None else rows
    matches=[r for r in rows if norm(family) in map(norm,r['families']) and (style is None or norm(style) in map(norm,r['style'].split(',')))]
    if not matches: return dict(requested=family,status='MISSING',faces=[])
    faces=[]
    for r in matches:
        try:
            with Path(r['file']).open('rb') as stream, TTFont(stream,fontNumber=r['index'],lazy=True) as f:
                cmap=f.getBestCmap() or {}; os2=f.get('OS/2'); names=f['name']; missing=sorted({c for c in sample if not c.isspace() and ord(c) not in cmap})
                faces.append(dict(**r,canonical_family=names.getDebugName(16) or names.getDebugName(1),font_version=names.getDebugName(5),postscript_name=names.getDebugName(6),fsType=os2.fsType if os2 else None,license_description=names.getDebugName(13),missing_glyphs=missing,sha256=hashlib.sha256(Path(r['file']).read_bytes()).hexdigest()))
        except Exception as e: faces.append(dict(**r,error=str(e)))
    return dict(requested=family,status='AVAILABLE' if any('error' not in f and not f['missing_glyphs'] for f in faces) else 'UNKNOWN_OR_GLYPH_MISSING',faces=faces,limitations='Installed metadata and cmap only; no actual renderer face or Taiwan glyph-shape proof.')
def main():
    p=argparse.ArgumentParser(); p.add_argument('--family'); p.add_argument('--style'); p.add_argument('--sample',default='臺灣繁體中文，研究與設計 ABC 123'); a=p.parse_args()
    lib=json.loads((Path(__file__).resolve().parents[1]/'config/font-library.json').read_text()); rows=inventory()
    result=resolve(a.family,a.sample,a.style,rows) if a.family else {f['id']:[resolve(n,a.sample,rows=rows) for n in f['aliases']] for f in lib['fonts']}; print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__': main()
