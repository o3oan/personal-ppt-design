#!/usr/bin/env python3
"""Read-only policy audit. Candidate flags are not design verdicts."""
import argparse, json, pathlib, zipfile, hashlib, collections, sys
import xml.etree.ElementTree as ET
from presentation_defaults import ACTIVE
from inspect_pptx import inspect, tag, A, P
BASE=pathlib.Path(__file__).resolve().parent.parent

def audit(deck, policy, renders=None):
    inv=inspect(deck); findings=[]; images=collections.defaultdict(list)
    def flag(rule,level,**kw): findings.append(dict(rule=rule,level=level,**kw))
    families=inv['explicit_families']; sizes=inv['explicit_sizes_pt']
    if len(families)>policy['maximum_family_count']: flag('font_families','review',values=list(families))
    # Exclude sizes used only on the first page from the review signal.
    other={float(k) for s in inv['slides'] if s['page']!=1 for k in s['explicit_sizes_pt']}
    counted=other if len(inv['slides'])>1 else {float(k) for k in sizes}
    if len(counted)>policy['preferred_size_count']: flag('type_scale','review',values=sorted(counted),cover_only_sizes_excluded=sorted({float(k) for k in sizes}-counted))
    with zipfile.ZipFile(deck) as z:
        for s in inv['slides']:
            page=s['page']; root=ET.fromstring(z.read(s['part']))
            for shape in root.iter(tag(P,'sp')):
                for geom in shape.iter(tag(A,'prstGeom')):
                    if geom.get('prst','').lower().startswith(('round','snipround')): flag('rounded_shape','review',page=page,preset=geom.get('prst'))
            small=[float(x) for x in s['explicit_sizes_pt'] if float(x)<policy['minimum_pt']]
            if small: flag('small_text','error',page=page,sizes=small)
            if s['unresolved_runs']: flag('unresolved_typography','unknown',page=page,counts=s['unresolved_runs'])
            for name,h in s['dependencies'].items():
                if name.startswith('ppt/media/'): images[h].append(page)
            if s['missing_dependencies']: flag('missing_dependencies','error',page=page,parts=s['missing_dependencies'])
    for h,pages in images.items():
        if len(set(pages))>1: flag('reused_media_dependency','review',pages=sorted(set(pages)),sha256=h)
    metrics=[]
    if renders:
        from PIL import Image, ImageChops
        for i,s in enumerate(inv['slides'],1):
            paths=[p for p in pathlib.Path(renders).glob('page-*.png') if p.stem.split('-')[-1].isdigit() and int(p.stem.split('-')[-1])==i]
            if len(paths)!=1: flag('render_missing_or_ambiguous','unknown',page=i); continue
            im=Image.open(paths[0]).convert('RGB'); im.thumbnail((480,480)); w,h=im.size
            corners=[im.getpixel((x,y)) for x,y in [(0,0),(w-1,0),(0,h-1),(w-1,h-1)]]
            bg=tuple(sorted(c[k] for c in corners)[2] for k in range(3)); t=policy['composition']['foreground_threshold_rgb']
            if max(max(abs(c[k]-bg[k]) for k in range(3)) for c in corners)>t: flag('nonuniform_background','unknown',page=i); continue
            counts=[0]*h
            for j,p in enumerate(im.getdata()):
                if max(abs(p[k]-bg[k]) for k in range(3))>=t: counts[j//w]+=1
            total=sum(counts)
            if not total: flag('empty_render','review',page=i); continue
            upper=sum(counts[:h//2])/total; last=max(j for j,n in enumerate(counts) if n>=max(2,w*.005)) if max(counts)>=max(2,w*.005) else h-1
            blank=(h-1-last)/h; metrics.append(dict(page=i,upper_mass=round(upper,3),bottom_blank=round(blank,3)))
            if upper>policy['composition']['upper_mass_review_ratio'] or blank>policy['composition']['bottom_blank_review_fraction']: flag('vertical_balance','review',page=i,upper_mass=round(upper,3),bottom_blank=round(blank,3))
    from typography_engine import audit as type_audit
    typography=type_audit(deck,check_fonts=True)
    return dict(typography=typography,deck=str(deck),preset_scope=policy['scope'],findings=findings,metrics=metrics,limitations=['Explicit sizes/families only; no complete theme or fallback resolution.','Shape presets and dependency hashes are candidates; not semantic container or image-use detection.','Pixel mass is not optical balance; backgrounds, photos and intentional whitespace can confound it.','Manual G1–G4 review remains required. No automatic design PASS.'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('deck');p.add_argument('--renders');a=p.parse_args()
    try: print(json.dumps(audit(a.deck,ACTIVE,a.renders),ensure_ascii=False,indent=2))
    except Exception as e: p.exit(2,str(e)+'\n')
