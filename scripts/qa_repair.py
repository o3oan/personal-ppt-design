"""Bounded new-deck geometry repair. Explicit proposals only, no automatic centering.
Protected page comparisons are conservative: any differing dependency blocks acceptance.
"""
import argparse,copy,json,math
from pathlib import Path
from PIL import Image,ImageChops
from inspect_pptx import inspect
from layout_engine import compile_page
from pptx_compiler import compile_deck
from qa_engine import audit,run_fresh,sha,digest

def protected_compare(before,after,pages,old_render=None,new_render=None):
    a,b=inspect(before),inspect(after);rows=[]
    if len(a['slides'])!=len(b['slides']):return {'status':'FAIL','reason':'slide count changed','pages':[]}
    for i in pages:
        if not isinstance(i,int) or not 1<=i<=len(a['slides']):raise ValueError('invalid protected page')
        x,y=a['slides'][i-1],b['slides'][i-1];row={'page':i,'xml_equal':x['xml_sha256']==y['xml_sha256'],'dependencies_equal':x['dependencies']==y['dependencies'],'text_equal':x['text']==y['text'],'dependency_integrity':not x['missing_dependencies'] and not y['missing_dependencies'],'pixel_status':'NOT RUN'}
        if old_render and new_render:
            from render_deck import pagefiles
            pa={int(p.stem.split('-')[-1]):p for p in pagefiles(old_render)};pb={int(p.stem.split('-')[-1]):p for p in pagefiles(new_render)}
            if i in pa and i in pb:
                with Image.open(pa[i]) as im,Image.open(pb[i]) as jm:
                    row['pixel_status']='PASS' if im.size==jm.size and ImageChops.difference(im.convert('RGB'),jm.convert('RGB')).getbbox() is None else 'FAIL'
        rows.append(row)
    fail=any(not all(x[k] for k in ('xml_equal','dependencies_equal','text_equal','dependency_integrity')) or x['pixel_status']=='FAIL' for x in rows)
    return {'status':'FAIL' if fail else 'PASS_LOCAL_CHECKS' if all(x['pixel_status']=='PASS' for x in rows) else 'NOT RUN','pages':rows,'limitations':'Pixel comparison assumes identical renderer, DPI, fonts and environment. Dependency closure includes notes and shared parts; may conservatively flag unrelated changes. Does not prove authoring application behavior.'}

def propose(spec, proposal, baseline_hash):
    if proposal.get('authorized') is not True or proposal.get('spec_sha256')!=digest(spec) or proposal.get('deck_sha256')!=baseline_hash or not str(proposal.get('reason','')).strip():raise ValueError('explicit scope, reason and exact baseline required')
    allowed=set(proposal['allowed_pages']); ids={p['page_id'] for p in spec['pages']};
    if not allowed or not allowed<=ids:raise ValueError('invalid authorized scope')
    if not proposal.get('moves'):raise ValueError('empty moves')
    s=copy.deepcopy(spec);used=set()
    for move in proposal['moves']:
        if set(move)!={'page_id','object_id','dx','dy'}:raise ValueError('translation only')
        pid,oid=move['page_id'],move['object_id'];key=(pid,oid)
        if pid not in allowed or key in used:raise ValueError('unauthorized or repeated move')
        used.add(key);p=next(p for p in s['pages'] if p['page_id']==pid);o=next((o for o in p['objects'] if o['id']==oid),None)
        if o is None or o['role']!='body':raise ValueError('only authorized body objects')
        dx,dy=move['dx'],move['dy']
        if not all(type(v) in (int,float) and math.isfinite(v) for v in (dx,dy)):raise ValueError('invalid delta')
        if 'rect' in o:o['rect'][0]+=dx;o['rect'][1]+=dy
        else:
            a,b=o.get('offset',[0,0]);o['offset']=[a+dx,b+dy]
    for p in s['pages']:
        plan=compile_page(p)
        if plan['status']=='FAIL' or any(f['rule'] in ('overlap_candidate','estimated_text_overflow') for f in plan['findings']):raise ValueError('repair geometry rejected')
    return s

def repair(spec,proposal,baseline,root,outdir):
    baseline=Path(baseline);outdir=Path(outdir);h=sha(baseline);new=propose(spec,proposal,h);outdir.mkdir(parents=True,exist_ok=False)
    # Recompile the unmodified spec to prove the baseline corresponds to it, not a different deck.
    reference=outdir/'baseline-recompiled.pptx';compile_deck(spec,root,reference)
    ib=inspect(baseline);ir=inspect(reference)
    if len(ib['slides'])!=len(ir['slides']) or any(a['xml_sha256']!=b['xml_sha256'] or a['dependencies']!=b['dependencies'] for a,b in zip(ib['slides'],ir['slides'])):raise ValueError('baseline does not match reproducible spec')
    olddir=outdir/'before';newdir=outdir/'after';bb,bpdf=run_fresh(baseline,olddir);before=audit(baseline,olddir,spec,pdf=bpdf,render_binding=bb)
    target=outdir/'candidate.pptx';cr=compile_deck(new,root,target);nb,npdf=run_fresh(target,newdir);after=audit(target,newdir,new,cr,npdf,nb)
    protected=[i for i,p in enumerate(spec['pages'],1) if p['page_id'] not in set(proposal['allowed_pages'])];pc=protected_compare(baseline,target,protected,olddir,newdir)
    def failkeys(r):return {(f['rule'],f['page'],f['object_id']) for f in r['findings'] if f['status']=='FAIL'}
    added=sorted([list(x) for x in failkeys(after)-failkeys(before)],key=str)
    result={'status':'REJECTED' if added or after['status']=='FAIL' or pc['status'] not in ('PASS_LOCAL_CHECKS',) or sha(baseline)!=h else 'REVIEW_REQUIRED','proposal':proposal,'protected':pc,'new_hard_failure_keys':added,'before_sha256':h,'after_sha256':sha(target),'before':before,'after':after,'limitations':'Candidate only; no automatic promotion, no content edits or changes to protected pages. Explicit authorization is agent contract, not independent consent proof. Visual critique required.'}
    for n,v in [('repaired-spec.json',new),('repair-report.json',result),('compile-report.json',cr)]: (outdir/n).write_text(json.dumps(v,ensure_ascii=False,indent=2))
    return result
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('spec');p.add_argument('proposal');p.add_argument('baseline');p.add_argument('--root',required=True);p.add_argument('--outdir',required=True);a=p.parse_args();r=repair(json.loads(Path(a.spec).read_text()),json.loads(Path(a.proposal).read_text()),a.baseline,a.root,a.outdir);print(r['status']);raise SystemExit(1 if r['status']=='REJECTED' else 3)
