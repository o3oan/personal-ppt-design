#!/usr/bin/env python3
"""Compile flexible page geometry. No automatic aesthetic or content decisions."""
from presentation_defaults import ACTIVE
import argparse,json,math,itertools
from pathlib import Path
from jsonschema import Draft202012Validator
BASE=Path(__file__).resolve().parents[1]
SCHEMA=json.loads((BASE/'schemas/page-spec.schema.json').read_text())
def rect(r):
    if len(r)!=4 or not all(type(v) in (int,float) and math.isfinite(v) for v in r) or min(r[2:])<=0:raise ValueError('invalid rectangle')
    return list(r)
def inside(a,b):return a[0]>=b[0]-1e-7 and a[1]>=b[1]-1e-7 and a[0]+a[2]<=b[0]+b[2]+1e-7 and a[1]+a[3]<=b[1]+b[3]+1e-7
def split(r,weights,gap,axis):
    r=rect(r); i=0 if axis=='x' else 1; avail=r[i+2]-gap*(len(weights)-1)
    if avail<=0:raise ValueError('split has no usable area')
    cur=r[i];out=[]
    for w in weights:
        q=r.copy();q[i]=cur;q[i+2]=avail*w/sum(weights);out.append(rect(q));cur+=q[i+2]+gap
    return out
def compile_page(spec):
    Draft202012Validator(SCHEMA).validate(spec)
    W,H=spec['canvas']; l,t,r,b=spec['margins']; canvas=rect([0,0,W,H]); safe=rect([l,t,W-l-r,H-t-b]);regions={'canvas':canvas,'safe':safe};findings=[];objects=[];ids=set();groups=set();
    def issue(level,rule,**kw):findings.append(dict(level=level,rule=rule,**kw))
    def add_region(id,q):
        if id in regions:raise ValueError('duplicate region '+id)
        regions[id]=rect(q)
    for d in spec['regions']:
        parent=regions[d['parent']]
        if 'rect' in d:
            q=d['rect'];add_region(d['id'],[parent[0]+q[0],parent[1]+q[1],q[2],q[3]])
            if not inside(regions[d['id']],parent):issue('FAIL','region_outside_parent',id=d['id'])
        else:
            for id,q in zip(d['ids'],split(parent,d['weights'],d['gap'],d['axis']),strict=True):add_region(id,q)
    for g in spec.get('groups',[]):
        if g['id'] in groups:raise ValueError('duplicate group')
        groups.add(g['id'])
        if g['region'] not in regions:raise ValueError('unknown group region')
    group_map={g['id']:g for g in spec.get('groups',[])}
    for o in spec['objects']:
        id=o['id'];p=regions[o['region']]
        if id in ids:raise ValueError('duplicate object '+id)
        ids.add(id)
        if o.get('group') and o['group'] not in groups:raise ValueError('unknown group')
        if 'rect' in o:
            x,y,w,h=o['rect'];q=rect([p[0]+x,p[1]+y,w,h])
        else:
            w,h=o['size']; ax,ay=o['align']; f={'start':0,'center':.5,'end':1}; dx,dy=o.get('offset',[0,0]);q=rect([p[0]+(p[2]-w)*f[ax]+dx,p[1]+(p[3]-h)*f[ay]+dy,w,h])
        ob=dict(o,absolute_rect=q);objects.append(ob)
        if not inside(q,p):issue('FAIL','outside_region',id=id)
        if not inside(q,canvas):issue('REVIEW' if o.get('bleed_reason') and o['kind']!='text' else 'FAIL','outside_canvas',id=id,reason=o.get('bleed_reason'))
        if not inside(q,safe):issue('REVIEW' if o.get('bleed_reason') and o['kind']!='text' else 'FAIL','outside_safe_area',id=id,reason=o.get('bleed_reason'))
        if o.get('group') and not inside(q,regions[group_map[o['group']]['region']]):issue('FAIL','outside_group_region',id=id,group=o['group'])
        if o['kind']=='text':
            if o['font_pt']<ACTIVE['minimum_pt']:issue('FAIL','minimum_pt',id=id)
            if 'measured_height' in o and o['measured_height']>q[3]+1e-7:issue('REVIEW','estimated_text_overflow',id=id)
    approved={}
    for x in spec.get('intentional_overlaps',[]):
        pair=frozenset(x['ids'])
        if len(pair)!=2 or not pair<=ids or pair in approved:raise ValueError('invalid overlap declaration')
        approved[pair]=x['reason']
    for a,b in itertools.combinations(objects,2):
        x,y,w,h=a['absolute_rect'];X,Y,W2,H2=b['absolute_rect'];iw=min(x+w,X+W2)-max(x,X);ih=min(y+h,Y+H2)-max(y,Y)
        if iw>1e-7 and ih>1e-7:
            pair=frozenset([a['id'],b['id']]);issue('REVIEW','intentional_overlap' if pair in approved else 'overlap_candidate',ids=sorted(pair),area=iw*ih,reason=approved.get(pair))
    body=[o['absolute_rect'] for o in objects if o['role']=='body'];metrics={}
    if body:
        x0=min(q[0] for q in body);y0=min(q[1] for q in body);x1=max(q[0]+q[2] for q in body);y1=max(q[1]+q[3] for q in body);region=regions.get('body',safe)
        metrics={'body_bounds':[x0,y0,x1-x0,y1-y0],'upper_gap':y0-region[1],'lower_gap':region[1]+region[3]-y1,'note':'Box geometry only, not optical mass; compare rendered page before judging.'}
    return {'page_id':spec['page_id'],'status':'FAIL' if any(f['level']=='FAIL' for f in findings) else 'REVIEW' if findings else 'PASS_GEOMETRY_ONLY','regions':regions,'objects':objects,'findings':findings,'balance_signals':metrics,'limitations':['No optical bounds, rotation, stroke extents, renderer clipping or semantic validation.','Intentional overlaps require visual review; no automatic repositioning.']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('spec');a=p.parse_args();r=compile_page(json.loads(Path(a.spec).read_text()));print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(r['status']=='FAIL')
