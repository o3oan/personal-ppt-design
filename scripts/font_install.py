#!/usr/bin/env python3
"""Consent-gated installation from a locally staged, verified upstream release.
No downloads or installation occur during preflight. Never installs to system scope.
"""
import argparse,json,hashlib,os,platform,shutil,subprocess,sys,tempfile
from pathlib import Path
from fontTools.ttLib import TTFont,TTCollection
from font_manager import inventory,resolve,norm
BASE=Path(__file__).resolve().parents[1]
LIB={x['id']:x for x in json.loads((BASE/'config/font-library.json').read_text())['fonts']}
SAMPLE='臺灣繁體中文，研究與設計 ABC 123'
def preflight(rows=None):
    try: rows=inventory() if rows is None else rows
    except Exception as e: return {'status':'UNKNOWN','detail':str(e),'missing':[]}
    items=[]
    for fid,f in LIB.items():
        rs=[resolve(a,SAMPLE,rows=rows) for a in f['aliases']]; st='AVAILABLE' if any(r['status']=='AVAILABLE' for r in rs) else 'MISSING' if all(r['status']=='MISSING' for r in rs) else 'UNKNOWN'
        items.append({'id':fid,'status':st,'source':f['reference_release_url']})
    missing=[x['id'] for x in items if x['status']=='MISSING']
    return {'status':'ASK_CONSENT' if missing else 'UNKNOWN' if any(x['status']=='UNKNOWN' for x in items) else 'AVAILABLE','missing':missing,'fonts':items,'prompt':'偵測到推薦字型尚未安裝，是否要從官方來源安裝到目前裝置的使用者字型目錄？' if missing else None}
def selected_preflight(families):
    try:
        rows = inventory()
        checks = {family: resolve(family, rows=rows)["status"] for family in families}
    except Exception as exc:
        return {"status": "UNKNOWN", "detail": str(exc)}
    status = "AVAILABLE" if checks and all(v == "AVAILABLE" for v in checks.values()) else "FONT_DECISION_REQUIRED"
    return {"status": status, "selected": checks}

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_files(fid,folder):
    f=LIB[fid]; folder=Path(folder); m=json.loads((folder/'manifest.json').read_text())
    if m['font_id']!=fid or m['release_url']!=f['reference_release_url']: raise ValueError('wrong release identity')
    if not m.get('source_asset_url','').startswith(f['reference_release_url'].replace('/tag/','/download/')+'/'):raise ValueError('official release asset URL required')
    if not m.get('license_file'):raise ValueError('license required')
    def local(n):
        if not isinstance(n,str) or Path(n).name!=n or n in ('.','..'):raise ValueError('flat safe filenames required')
        p=folder/n
        if p.is_symlink() or not p.is_file():raise ValueError('missing or unsafe file')
        return p
    lic=local(m['license_file']); lt=lic.read_text(errors='replace').lower()
    if 'sil open font license' not in lt or '1.1' not in lt:raise ValueError('OFL 1.1 text required')
    if sha(lic)!=m['license_sha256']:raise ValueError('license hash mismatch')
    files=[]; seen=set()
    for e in m['files']:
        p=local(e['name']); key=p.name.casefold()
        if key in seen or p.suffix.lower() not in ('.ttf','.otf','.ttc','.otc') or sha(p)!=e['sha256']:raise ValueError('duplicate, unsupported font or hash mismatch')
        seen.add(key)
        coll=TTCollection(p,lazy=True) if p.suffix.lower() in ('.ttc','.otc') else None
        fonts=coll.fonts if coll else [TTFont(p,lazy=True)]
        try:
            for ft in fonts:
                ns=ft['name']; names={norm(ns.getDebugName(i) or '') for i in (1,16)}
                if not names.intersection(map(norm,f['aliases'])):raise ValueError('unexpected family or non-TW face')
                if any(ord(c) not in (ft.getBestCmap() or {}) for c in SAMPLE if not c.isspace()):raise ValueError('missing sample glyph')
        finally:
            for ft in fonts:ft.close()
        files.append(p)
    if not files:raise ValueError('no fonts')
    return files,lic,m

def user_dir(system=None):
    system=system or platform.system()
    if system=='Darwin':return Path.home()/'Library/Fonts'
    if system=='Linux':return Path(os.environ.get('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'fonts'
    if system=='Windows':return Path(os.environ['LOCALAPPDATA'])/'Microsoft/Windows/Fonts'
    raise RuntimeError('unsupported platform')
def install(fid,folder,consent=False):
    if not consent: return {'status':'CONSENT_REQUIRED','id':fid}
    files,lic,m=validate_files(fid,folder); system=platform.system(); root=user_dir(system)
    root.mkdir(parents=True,exist_ok=True); dest=root/('personal-design-'+fid)
    if system=='Windows':
        # Windows per-user registration requires native registry + font broadcast.
        # Refuse incomplete copy-only installs; use supported native installer instead.
        return {'status':'NATIVE_INSTALL_REQUIRED','id':fid,'detail':'Use Windows Settings > Personalization > Fonts to install the verified files, then rerun preflight.'}
    if dest.exists():return {'status':'EXISTS_REVIEW','id':fid,'detail':'No overwrite; review existing installation.'}
    tmp=Path(tempfile.mkdtemp(prefix='.pd-font-',dir=root))
    try:
        for p in files:shutil.copy2(p,tmp/p.name)
        shutil.copy2(lic,tmp/'OFL.txt');(tmp/'manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2));tmp.rename(dest)
    finally:
        if tmp.exists():shutil.rmtree(tmp)
    if system=='Linux':subprocess.run(['fc-cache','-f',str(root)],check=False)
    result=preflight(); status='INSTALLED_DETECTED' if any(x['id']==fid and x['status']=='AVAILABLE' for x in result.get('fonts',[])) else 'COPIED_REDETECT_REQUIRED'
    return {'status':status,'id':fid,'path':str(dest),'preflight':result,'note':'Restart consuming app if needed; render verification still required.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(); s=p.add_subparsers(dest='cmd',required=True);s.add_parser('preflight');i=s.add_parser('install');i.add_argument('font_id',choices=LIB);i.add_argument('staged_release',type=Path);i.add_argument('--consent',action='store_true');a=p.parse_args()
    print(json.dumps(preflight() if a.cmd=='preflight' else install(a.font_id,a.staged_release,a.consent),ensure_ascii=False,indent=2))
