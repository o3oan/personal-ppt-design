#!/usr/bin/env python3
"""Raster asset preflight; no acquisition, image generation or aesthetic certification."""
import argparse, hashlib, json, math, itertools
from pathlib import Path
from PIL import Image, ImageOps
import numpy as np
from media_formats import inspect as inspect_media
from jsonschema import Draft202012Validator
SCHEMA=json.loads((Path(__file__).resolve().parents[1]/'schemas/asset-spec.schema.json').read_text())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def box(b):
    if len(b)!=4 or not all(math.isfinite(x) for x in b) or not (0<=b[0]<b[2]<=1 and 0<=b[1]<b[3]<=1): raise ValueError('invalid normalized box')
    return b

def inspect_image(path):
    return inspect_media(path)[0]

def crop_geometry(size, dest, crop=None, mode='cover'):
    w,h=size; dw,dh=dest
    if not all(math.isfinite(x) and x>0 for x in (w,h,dw,dh)): raise ValueError('invalid dimensions')
    if crop is None:
        if mode=='contain': crop=[0,0,1,1]
        elif w/h>dw/dh:
            f=(dw/dh)/(w/h);crop=[(1-f)/2,0,(1+f)/2,1]
        else:
            f=(w/h)/(dw/dh);crop=[0,(1-f)/2,1,(1+f)/2]
    x,y,X,Y=box(crop); cw,ch=w*(X-x),h*(Y-y)
    if mode=='cover' and not math.isclose(cw/ch,dw/dh,rel_tol=.002): raise ValueError('crop aspect ratio mismatch')
    scale=min(dw/cw,dh/ch); actual=[cw*scale,ch*scale]
    return {'crop':crop,'visible_pixels':[cw,ch],'actual_inches':actual,'effective_ppi':min(cw/actual[0],ch/actual[1])}

def signature(im):
    a=np.asarray(im.convert('L').resize((17,16),Image.Resampling.LANCZOS),dtype=float)
    return (a[:,1:]>a[:,:-1]).ravel()

def windows(im):
    w,h=im.size; yield 'full',signature(im)
    for s in (.5,.75,.9):
        for x in (0,(1-s)/2,1-s):
            for y in (0,(1-s)/2,1-s):
                yield f'{s}:{x}:{y}',signature(im.crop((round(x*w),round(y*h),round((x+s)*w),round((y+s)*h))))

def similarity(a,b):
    # Compare full views and sampled crops in either direction; not a semantic matcher.
    A=list(windows(a)); B=list(windows(b)); pairs=[(A[0],q) for q in B]+[(q,B[0]) for q in A[1:]]
    distance,wa,wb=min((float(np.mean(x!=y)),na,nb) for (na,x),(nb,y) in pairs)
    return {'distance':distance,'window_a':wa,'window_b':wb}

def palette(im):
    small=im.copy();small.thumbnail((128,128)); q=small.quantize(colors=6); pal=q.getpalette(); total=small.width*small.height
    return [{'rgb':pal[i*3:i*3+3],'fraction':round(n/total,4)} for n,i in sorted(q.getcolors(),reverse=True)]

def audit(spec,root):
    Draft202012Validator(SCHEMA).validate(spec); root=Path(root).resolve(); findings=[]; records={}; images={}; frames={}; uses=[]
    def issue(level,rule,**kw): findings.append(dict(level=level,rule=rule,**kw))
    for a in spec['assets']:
        id=a['id'];p=(root/a['file']).resolve()
        if id in records: raise ValueError('duplicate asset id')
        if not p.is_relative_to(root) or not p.is_file(): raise ValueError('missing or unsafe asset path')
        digest=sha(p)
        if digest!=a['sha256']:issue('FAIL','hash_mismatch',asset=id)
        if a['rights']['status']!='cleared':issue('UNKNOWN' if a['rights']['status']=='unknown' else 'FAIL','rights_not_cleared',asset=id)
        if a['role']=='evidence' and a['origin']=='generated':issue('FAIL','generated_evidence',asset=id)
        if a['origin']=='generated' and not a.get('generation'):issue('FAIL','missing_generation_provenance',asset=id)
        im,media,sequence=inspect_media(p,a.get('poster_frame'));images[id]=im;frames[id]=sequence;records[id]=dict(a,**media,actual_sha256=digest,palette=palette(im))
        if media['kind']=='animation':
            issue('REVIEW','animation_playback_required',asset=id)
            if not media['poster_explicit']:issue('REVIEW','animation_poster_not_explicit',asset=id)
            if media['duration_ms'] is None or any(d==0 for d in media['durations_ms']):issue('REVIEW','animation_timing_unknown',asset=id)
        if media['kind']=='vector':issue('REVIEW','vector_render_required',asset=id)
    briefs={}
    for b in spec['briefs']:
        if b['id'] in briefs: raise ValueError('duplicate brief')
        briefs[b['id']]=b
        if b['role']=='evidence':issue('FAIL','evidence_generation_brief',brief=b['id'])
    for a in records.values():
        if a.get('generation'):
            b=briefs.get(a['generation']['brief_id'])
            if not b or b['role']!=a['role']:issue('FAIL','generation_brief_mismatch',asset=a['id'])
    seen=set()
    for u in spec['placements']:
        key=(u['page_id'],u['object_id']);id=u['asset_id']
        if key in seen:raise ValueError('duplicate placement')
        seen.add(key);a=records[id];g=crop_geometry(a['geometry_size'],u['inches'],u.get('crop'),u['mode']);c=g['crop']
        if a['kind']=='vector':g.update(visible_pixels=None,effective_ppi=None,ppi_applicable=False)
        if a['kind']=='animation':issue('REVIEW','animation_crop_and_playback_review',page=key[0],object=key[1])
        if g['effective_ppi'] is not None and g['effective_ppi']<spec['review_ppi']:issue('REVIEW','low_effective_ppi',page=key[0],object=key[1],ppi=g['effective_ppi'])
        for r in a.get('protected_regions',[]):
            x,y,X,Y=box(r['box'])
            if x<c[0]-1e-8 or y<c[1]-1e-8 or X>c[2]+1e-8 or Y>c[3]+1e-8:issue('FAIL','protected_region_clipped',page=key[0],object=key[1],region=r['label'])
        if a['role']=='evidence' and c!=[0,0,1,1]:issue('REVIEW','evidence_crop_context',page=key[0],object=key[1])
        uses.append(dict(u,**g))
    for id in records:
        locations=[u for u in uses if u['asset_id']==id]
        if not locations:issue('REVIEW','unused_asset',asset=id)
        if len(locations)>1:issue('REVIEW','asset_reuse',asset=id,locations=[(u['page_id'],u['object_id'],u.get('reuse_reason')) for u in locations])
    for a,b in itertools.combinations(records,2):
        if records[a]['actual_sha256']==records[b]['actual_sha256']:issue('REVIEW','exact_duplicate',assets=[a,b])
        else:
            s=similarity(images[a],images[b]);
            if records[a]['kind']=='animation' or records[b]['kind']=='animation':
                def sample(seq):return [seq[i] for i in sorted({0,len(seq)//2,len(seq)-1})]
                candidates=[similarity(x,y) for x in sample(frames[a]) for y in sample(frames[b])];s=min([s]+candidates,key=lambda q:q['distance']);s['sampled_motion']=True
            if s['distance']<=spec['similarity_review_distance']:issue('REVIEW','perceptual_duplicate_candidate',assets=[a,b],**s)
    return {'status':'FAIL' if any(f['level']=='FAIL' for f in findings) else 'UNKNOWN' if any(f['level']=='UNKNOWN' for f in findings) else 'REVIEW','assets':list(records.values()),'placements':uses,'findings':findings,'required_review':['Verify rights and provenance independently; declared clearance is not legal proof.','Review actual rendering, semantic crop and text, image role, palette, visual language and duplicate candidates; no automatic aesthetic acceptance.','Image generation requires available tool; never generate factual evidence.']}

def bind_page(plan,report):
    """Bind placement geometry to resolved image objects for the future compiler."""
    by={(u['page_id'],u['object_id']):u for u in report['placements']}; out=[]
    for o in plan['objects']:
        if o['kind']!='image':continue
        u=by[(plan['page_id'],o['id'])]
        if o.get('payload_ref')!=u['asset_id'] or not all(math.isclose(a,b,abs_tol=1e-6) for a,b in zip(o['absolute_rect'][2:],u['inches'])):raise ValueError('asset/page binding mismatch')
        out.append(dict(u,absolute_rect=o['absolute_rect']))
    if len(out)!=sum(u['page_id']==plan['page_id'] for u in report['placements']):raise ValueError('orphan placement')
    return out
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('spec');p.add_argument('--root',required=True);a=p.parse_args();r=audit(json.loads(Path(a.spec).read_text()),a.root);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(1 if r['status']=='FAIL' else 3 if r['status']=='UNKNOWN' else 0)
