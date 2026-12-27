"""evidence-bound, read-only QA. Local signals never certify aesthetics."""
import argparse, hashlib, itertools, json, re, zipfile
from pathlib import Path
from presentation_defaults import ACTIVE
from collections import defaultdict
from difflib import SequenceMatcher
from PIL import Image, ImageChops
import numpy as np
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from inspect_pptx import inspect
from typography_engine import audit as typography
from layout_engine import compile_page
from render_deck import render, pagefiles
BASE=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(obj):return hashlib.sha256(json.dumps(obj,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def optical(path, body=None, threshold=35):
    with Image.open(path) as im: a=np.asarray(im.convert('RGB'),dtype=np.int16)
    h,w=a.shape[:2]; corners=a[[0,0,h-1,h-1],[0,w-1,0,w-1]];bg=np.median(corners,axis=0)
    if np.max(np.abs(corners-bg))>threshold:return {'status':'UNKNOWN','reason':'nonuniform corner background'}
    if body is not None:
        x,y,bw,bh=body; x0,y0=max(0,round(x*w)),max(0,round(y*h));x1,y1=min(w,round((x+bw)*w)),min(h,round((y+bh)*h)); a=a[y0:y1,x0:x1];
    if not a.size:return {'status':'UNKNOWN','reason':'empty region'}
    mask=np.max(np.abs(a-bg),axis=2)>=threshold; rows=mask.sum(axis=1); h,w=mask.shape; active=np.flatnonzero(rows>=max(2,w*.005)); total=int(rows.sum())
    if not total or not len(active):return {'status':'REVIEW','reason':'no detectable foreground'}
    upper=float(rows[:h//2].sum()/total); bottom=float((h-1-active[-1])/h);top=float(active[0]/h)
    centroid=float(np.dot(rows,np.arange(h))/(total*max(1,h-1)))
    return {'status':'REVIEW' if (upper>.72 and centroid<.35) or (bottom>.25 and bottom-top>.15) else 'LOCAL_SIGNAL_CLEAR','upper_mass':upper,'top_blank':top,'bottom_blank':bottom,'centroid_y':centroid, 'foreground_fraction':total/(h*w),'scope':'body' if body else 'whole_page','limitation':'contrast mask, not optical weight; images and intentional whitespace can confound'}
def side_balance(path, threshold=35):
    """horizontal and two-column vertical balance signals from the render. Contrast mask only; a signal, not a verdict."""
    with Image.open(path) as im: a=np.asarray(im.convert('RGB'),dtype=np.int16)
    h,w=a.shape[:2]; corners=a[[0,0,h-1,h-1],[0,w-1,0,w-1]];bg=np.median(corners,axis=0)
    if np.max(np.abs(corners-bg))>threshold:return {'status':'UNKNOWN','reason':'nonuniform corner background'}
    m=np.max(np.abs(a[int(h*.22):]-bg),axis=2)>=threshold; cols=m.sum(axis=0); act=np.flatnonzero(cols>=2)
    if not len(act):return {'status':'LOCAL_SIGNAL_CLEAR','reason':'no detectable foreground'}
    left=float(act[0]/w);right=float((w-1-act[-1])/w);reasons=[];out={'left_margin':left,'right_margin':right}
    if abs(left-right)>=.15:reasons.append('content_hugs_one_side')
    band=np.max(np.abs(a[int(h*.22):int(h*.80)]-bg),axis=2)>=threshold; bc=band.sum(axis=0); empty=bc<2; best=(0,0);run=0
    for x in range(int(act[0]),int(act[-1])+1):
        if empty[x]:
            run+=1
            if run>best[0]:best=(run,x-run//2)
        else:run=0
    if best[0]>=w*.03:
        L=band[:,:best[1]];R=band[:,best[1]:];H=band.shape[0]
        def stat(M):
            r=M.sum(axis=1);t=int(r.sum());ix=np.flatnonzero(r>=2);return t,(float((ix[0]+ix[-1])/2/H*.58+.22) if len(ix) else 0.)
        (tl,cl),(tr,cr)=stat(L),stat(R)
        if tl and tr and min(tl,tr)/(tl+tr)>=.12:
            out['column_centroid_diff']=abs(cl-cr)
            if abs(cl-cr)>=.05:reasons.append('side_by_side_columns_not_vertically_balanced')
    out['reasons']=reasons;out['status']='REVIEW' if reasons else 'LOCAL_SIGNAL_CLEAR';out['limitation']='contrast mask; covers, intentional asymmetry and sparse pages can trigger it; inspect the render';return out
def text_backgrounds(slide, page_bg):
    """Yield (run, background) for the fill behind each text box, following rectangle, ellipse and freeform outlines.
    background is None over a picture, gradient, pattern or translucent fill, which cannot be judged from the file."""
    ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
    A='{%s}'%ns['a'];filled=[]
    def bounds(xfrm,m):
        if xfrm is None or xfrm.find(A+'off') is None or xfrm.find(A+'ext') is None:return None
        o,e=xfrm.find(A+'off'),xfrm.find(A+'ext');x,y,w,h=int(o.get('x')),int(o.get('y')),int(e.get('cx')),int(e.get('cy'))
        sx,ox,sy,oy=m;return (sx*x+ox,sy*y+oy,sx*(x+w)+ox,sy*(y+h)+oy)
    def solid(element,path):
        node=element.find(('' if path=='.' else path+'/')+'a:solidFill/a:srgbClr',ns) if element is not None else None
        return node.get('val').upper() if node is not None and node.find(A+'alpha') is None else None
    def outline(sppr):
        """Outline as points in 0..1 of the box, 'ellipse', or None for the whole box."""
        preset=sppr.find('a:prstGeom',ns) if sppr is not None else None
        if preset is not None:return 'ellipse' if preset.get('prst')=='ellipse' else None
        path=sppr.find('a:custGeom/a:pathLst/a:path',ns) if sppr is not None else None
        if path is None:return None
        w,h=float(path.get('w') or 0),float(path.get('h') or 0)
        points=[(float(p.get('x'))/w,float(p.get('y'))/h) for p in path.iter(A+'pt')
                if w and h and p.get('x').lstrip('-').isdigit() and p.get('y').lstrip('-').isdigit()]
        return points if len(points)>2 else None
    def covers(box,shape,x,y):
        if not (box[0]<=x<=box[2] and box[1]<=y<=box[3]):return False
        if shape is None:return True
        u,v=(x-box[0])/((box[2]-box[0]) or 1),(y-box[1])/((box[3]-box[1]) or 1)
        if shape=='ellipse':return (u-.5)**2+(v-.5)**2<=.25
        inside=False
        for (x1,y1),(x2,y2) in zip(shape,shape[1:]+shape[:1]):
            if (y1>v)!=(y2>v) and u<(x2-x1)*(v-y1)/(y2-y1)+x1:inside=not inside
        return inside
    def under(box):
        if box is None:return page_bg
        x,y=(box[0]+box[2])/2,(box[1]+box[3])/2
        return next((c for b,c,o in reversed(filled) if covers(b,o,x,y)),page_bg)
    def unjudged(sppr):
        return sppr is not None and (sppr.find('a:gradFill',ns) is not None or sppr.find('a:pattFill',ns) is not None
            or sppr.find('a:blipFill',ns) is not None or sppr.find('a:solidFill//a:alpha',ns) is not None)
    def walk(tree,m):
        for el in tree:
            if not isinstance(el.tag,str):continue
            tag=el.tag.split('}')[-1]
            if tag=='grpSp':
                x=el.find('p:grpSpPr/a:xfrm',ns);child=m
                if x is not None and all(x.find(A+n) is not None for n in ('off','ext','chOff','chExt')):
                    off,ext,cho,che=(x.find(A+n) for n in ('off','ext','chOff','chExt'))
                    kx=int(ext.get('cx'))/(int(che.get('cx')) or 1);ky=int(ext.get('cy'))/(int(che.get('cy')) or 1)
                    child=(m[0]*kx,m[0]*(int(off.get('x'))-kx*int(cho.get('x')))+m[1],m[2]*ky,m[2]*(int(off.get('y'))-ky*int(cho.get('y')))+m[3])
                yield from walk(el,child)
            elif tag=='sp':
                sppr=el.find('p:spPr',ns);box=bounds(el.find('p:spPr/a:xfrm',ns),m);own=solid(sppr,'.')
                bg=own or (None if unjudged(sppr) else under(box))
                for run in el.iter(A+'r'):yield run,bg
                if box and (own or unjudged(sppr)):filled.append((box,own,outline(sppr)))
            elif tag=='pic':
                box=bounds(el.find('p:spPr/a:xfrm',ns),m)
                if box:filled.append((box,None,None))
            elif tag=='graphicFrame':
                below=under(bounds(el.find('p:xfrm',ns),m))
                for cell in el.iter(A+'tc'):
                    bg=solid(cell.find('a:tcPr',ns),'.') or below
                    for run in cell.iter(A+'r'):yield run,bg
    tree=slide.find('p:cSld/p:spTree',ns)
    if tree is not None:yield from walk(tree,(1,0,1,0))
def font_key(name):
    import unicodedata
    value = unicodedata.normalize("NFKC", re.sub(r"^[A-Z]{6}\+", "", name)).casefold()
    return "".join(c for c in value if c.isalnum())


def compare_render_fonts(declared, evidence, font_report=None):
    names = set(evidence.get("font_names", []))
    spans = {s.get("font", "") for page in evidence["pages"] for s in page["spans"]}
    # Prefer full PDF BaseFont names; span names can be truncated by the extractor.
    rendered = names or spans
    library = json.loads((Path(__file__).resolve().parents[1] / "config/font-library.json").read_text())
    groups = [[font_key(a) for a in f["aliases"]] for f in library["fonts"]]
    groups.append(["arial", "arialmt", "arialboldmt", "arialitalicmt", "arialbolditalicmt"])
    styles = {"r", "b", "i", "bi", "regular", "bold", "italic", "medium", "semibold",
              "demibold", "light", "extralight", "ultralight", "thin", "black", "heavy",
              "book", "oblique", "bolditalic", "boldoblique"}

    def matches(family, actual):
        target = font_key(family)
        key = font_key(actual)
        if not key or not target:
            return False
        faces = (font_report or {}).get(family, {}).get('faces', [])
        for face in faces:
            postscript = face.get('postscript_name')
            if postscript and 'error' not in face and key == font_key(postscript):
                return True
        aliases = next((group for group in groups if target in group), [target])
        return any(key == a or (key.startswith(a) and key[len(a):] in styles) for a in aliases)

    missing, unknown = [], []
    for family in sorted(declared):
        if any(matches(family, actual) for actual in rendered):
            continue
        key = font_key(family)
        keys = [font_key(n) for n in rendered]
        # Unmapped names in different scripts may be localized names of the same face.
        if not key or not keys or any(not k or k.isascii() != key.isascii() for k in keys):
            unknown.append(family)
        else:
            missing.append(family)
    additional = sorted(n for n in rendered if not any(matches(f, n) for f in declared))
    return missing, unknown, additional, rendered


def missing_rendered_families(declared, evidence):
    missing, unknown, _, rendered = compare_render_fonts(declared, evidence)
    return sorted(missing + unknown), rendered

def audit(deck, renders=None, spec=None, compile_report=None, pdf=None, render_binding=None):
    deck=Path(deck); h=sha(deck); findings=[]; metrics=[]; objects=[]; render_status='NOT RUN'; binding_ok=False
    def flag(rule,status,severity='Major',page=None,object_id=None,**kw):
        row=dict(rule=rule,status=status,severity=severity,page=page,object_id=object_id,evidence=kw);row['id']='QA-'+digest(row)[:16];findings.append(row)
    try:inv=inspect(deck);r=Presentation(deck)
    except Exception as e:
        flag('package_integrity','FAIL','Critical',detail=str(e));return {'artifact_sha256':h,'status':'FAIL','findings':findings,'gates':{'G1':'NOT RUN','G2':'NOT RUN','G3':'NOT RUN','G4':'FAIL'}}
    if not len(r.slides):flag('empty_deck','FAIL','Critical')
    if compile_report and (compile_report.get('output_sha256')!=h or (spec and compile_report.get('spec_sha256')!=digest(spec))):flag('compile_evidence_mismatch','FAIL','Critical');compile_report=None
    plans={}
    if spec:
        try:
            plans={i:compile_page(p) for i,p in enumerate(spec['pages'],1)}
            if len(plans)!=len(r.slides):flag('spec_page_count','FAIL','Critical')
            for i,plan in plans.items():
                for f in plan['findings']:flag('spec_'+f['rule'],f['level'],page=i,object_id=f.get('id'),detail=f)
        except Exception as e:flag('invalid_spec','FAIL','Critical',detail=str(e))
    try:
        t=typography(deck,check_fonts=True)
        for f in t['findings']:flag('type_'+f['rule'],f['level'],page=f.get('page'),detail=f)
    except Exception as e:flag('typography_unavailable','UNKNOWN',detail=str(e));t=None
    text_rows=[]; layouts=[]; hashes=defaultdict(list)
    for i,slide in enumerate(r.slides,1):
        for missing in inv['slides'][i-1]['missing_dependencies']:flag('missing_dependency','FAIL','Critical',page=i,part=missing)
        for part,hh in inv['slides'][i-1]['dependencies'].items():
            if part.startswith('ppt/media/'):hashes[hh].append(i)
        geom=[]; top_shapes=[]; separator_candidates=[]
        art_ids=set(); backdrops=set(); art_bleed=[]; art_overlaps=0
        def walk(shapes,prefix='',nested=False):
            for s in shapes:
                oid=prefix+str(s.shape_id); name=s.name; q=[s.left/r.slide_width,s.top/r.slide_height,s.width/r.slide_width,s.height/r.slide_height]; text=s.text if s.has_text_frame else ''
                objects.append({'page':i,'object_id':oid,'name':name,'bounds_normalized':q,'nested':nested,'kind':str(s.shape_type)})
                if not nested:
                    geom.append(q);top_shapes.append((s,oid,q))
                    # Thin axis-aligned primitives can be rules, connectors or meaningful encodings.
                    if not s.rotation and s.shape_type in (MSO_SHAPE_TYPE.LINE, MSO_SHAPE_TYPE.AUTO_SHAPE):
                        if (q[2]>=.08 and q[3]<=.008) or (q[3]>=.08 and q[2]<=.008):separator_candidates.append(oid)
                    # Illustration objects bleed and stack on purpose; summarise those, keep every other case.
                    if s.shape_type in (MSO_SHAPE_TYPE.PICTURE,MSO_SHAPE_TYPE.GROUP) and name.startswith('插畫：'):art_ids.add(oid)
                    # Textless connectors and background blocks of the flat style are meant to touch other items.
                    if not text.strip() and name.startswith('連線：'):art_ids.add(oid)
                    if not text.strip() and name.startswith('底板：'):art_ids.add(oid); backdrops.add(oid)
                    if not s.rotation and (q[0]<-1e-5 or q[1]<-1e-5 or q[0]+q[2]>1.00001 or q[1]+q[3]>1.00001):
                        if oid in art_ids:art_bleed.append(oid)
                        else:flag('outside_canvas_candidate','REVIEW',page=i,object_id=oid,bounds=q)
                    if s.rotation:flag('rotated_geometry','UNKNOWN',page=i,object_id=oid)
                for e in s._element.xpath('.//*[local-name()="prstGeom"]'):
                    if e.get('prst','').lower().startswith(('round','snipround')):flag('rounded_container_candidate','REVIEW',page=i,object_id=oid,preset=e.get('prst'),name=name)
                for e in s._element.xpath('.//*[local-name()="outerShdw" or local-name()="innerShdw" or local-name()="prstShdw" or local-name()="effectRef"]'):
                    if e.tag.endswith('effectRef') and e.get('idx','0')=='0':continue
                    flag('shadow_or_effect_candidate','REVIEW',page=i,object_id=oid,element=e.tag.split('}')[-1],index=e.get('idx'))
                if text.strip():
                    text_rows.append((i,oid,text.strip()))
                    if '|' in text or '｜' in text:flag('vertical_separator_text_candidate','REVIEW','Minor',i,oid,text=text)
                if s.shape_type==MSO_SHAPE_TYPE.GROUP:walk(s.shapes,oid+'/',True)
        walk(slide.shapes)
        if len(separator_candidates)>=3:flag('separator_frequency_candidate','REVIEW','Minor',page=i,objects=separator_candidates,count=len(separator_candidates),note='Review semantic role; connectors, chart encodings and intentional rules may be valid.')
        for (s,a,q),(ss,b,z) in itertools.combinations(top_shapes,2):
            if s.rotation or ss.rotation or min(q[2:]+z[2:])<=0 or s.shape_type==MSO_SHAPE_TYPE.LINE or ss.shape_type==MSO_SHAPE_TYPE.LINE:continue
            ix=max(0,min(q[0]+q[2],z[0]+z[2])-max(q[0],z[0]));iy=max(0,min(q[1]+q[3],z[1]+z[3])-max(q[1],z[1]));frac=ix*iy/min(q[2]*q[3],z[2]*z[3])
            if frac>.05:
                if (a in art_ids and b in art_ids) or a in backdrops or b in backdrops:art_overlaps+=1
                else:flag('actual_bbox_overlap_candidate','REVIEW',page=i,object_id=a,other_object=b,smaller_area_fraction=round(frac,4))
        if art_bleed or art_overlaps:flag('illustration_bleed_overlap_candidate','REVIEW','Minor',page=i,outside_canvas=art_bleed,overlapping_pairs=art_overlaps,note='Expected for illustration objects; confirm on the render.')
        # layout signatures use occupancy, not text or artwork similarity
        m=np.zeros((32,32),bool)
        for x,y,w,hh in geom:m[max(0,int(y*32)):min(32,max(0,int(np.ceil((y+hh)*32)))),max(0,int(x*32)):min(32,max(0,int(np.ceil((x+w)*32))))]=True
        layouts.append(m)
    for (i,a,t1),(j,b,t2) in itertools.combinations(text_rows,2):
        if len(t1)>=12 and len(t2)>=12 and SequenceMatcher(None,t1,t2).ratio()>=.9:flag('repeated_text_candidate','REVIEW','Minor',i,a,other_page=j,other_object=b)
    for i,j in itertools.combinations(range(len(layouts)),2):
        a,b=layouts[i],layouts[j];u=(a|b).sum()
        if u and (a&b).sum()/u>=.9:flag('layout_repetition_candidate','REVIEW','Minor',i+1,other_page=j+1)
    for hh,pp in hashes.items():
        if len(set(pp))>1:flag('reused_media_candidate','REVIEW','Minor',pages=sorted(set(pp)),sha256=hh)
    if renders:
        paths=pagefiles(renders); indices=[int(p.stem.split('-')[-1]) for p in paths]
        binding_ok=bool(render_binding and render_binding.get('deck_sha256')==h and render_binding.get('pages')=={p.name:sha(p) for p in paths} and (not pdf or render_binding.get('pdf_sha256')==sha(pdf)))
        if not binding_ok:flag('render_provenance_unverified','UNKNOWN')
        if indices!=list(range(1,len(r.slides)+1)):flag('render_page_mismatch','FAIL',expected=len(r.slides),actual=indices);render_status='FAIL'
        else:render_status='PASS' if binding_ok else 'NOT RUN'
        for p,i in zip(paths,indices):
            if i not in range(1,len(r.slides)+1):continue
            body=None;plan=plans.get(i)
            if plan:
                region=plan['regions'].get('body'); safe=plan['regions']['safe']; canvas=plan['regions']['canvas']
                if region is None:
                    titles=[o['absolute_rect'] for o in plan['objects'] if o['role']=='title']; start=max([safe[1]]+[q[1]+q[3] for q in titles]);region=[safe[0],start,safe[2],safe[1]+safe[3]-start]
                if region[3]>0:body=[region[0]/canvas[2],region[1]/canvas[3],region[2]/canvas[2],region[3]/canvas[3]]
            try:
                signal=optical(p,body);metrics.append(dict(page=i,**signal));
                if signal['status'] in ('REVIEW','UNKNOWN'):flag('body_balance_candidate' if body else 'page_balance_candidate',signal['status'],'Minor',page=i,detail=signal,note='contrast-mask signal only; plain tables/text pages often trigger it. Inspect the render before judging.')
                if i>1:
                    sb=side_balance(p)
                    if sb['status']=='UNKNOWN':flag('side_balance_unknown','UNKNOWN','Minor',page=i,detail=sb,note='side-balance could not be judged on this page (e.g. non-uniform background); not checked, inspect the render.')
                    if sb['status']=='REVIEW':flag('side_balance_candidate','REVIEW','Minor',page=i,detail=sb,note='content hugs one side, or side-by-side text and figure have different vertical centres. Centre the text block against the figure/table or rebalance widths; inspect the render.')
            except Exception as e:flag('render_unreadable','FAIL',page=i,detail=str(e));render_status='FAIL'
    font_checked=False
    if pdf:
        try:
            from render_font_evidence import collect,extraction_mismatches
            ev=collect(pdf)
            # requested families must appear in the render; otherwise the renderer substituted fonts (e.g. tofu/blank CJK).
            declared=declared_text_families(deck)
            missing,unknown,additional,rendered_names=compare_render_fonts(declared,ev,(t or {}).get("font_report"))
            font_checked=bool(declared) and not unknown and not additional
            if unknown or (additional and not missing):
                flag('render_font_identity_unknown','UNKNOWN',unresolved=unknown,additional=additional)
            if missing:flag('render_font_substitution','FAIL','Critical',requested_missing_in_render=missing,rendered_fonts=sorted(rendered_names));render_status='FAIL'
            text_mismatches=extraction_mismatches(deck,ev['pages'])
            if text_mismatches:flag('pdf_text_extraction_mismatch','FAIL','Critical',mismatches=text_mismatches[:20],count=len(text_mismatches),note='Visible PPTX text was not recoverable from the matching PDF page after Unicode NFKC normalization. Do not deliver this PDF as searchable/copyable; use a renderer/font combination with correct ToUnicode mapping.');render_status='FAIL'
            if len(ev['pages'])!=len(r.slides):flag('pdf_page_count','FAIL')
            for p in ev['pages']:
                for s in p['below_minimum_candidates']:flag('render_small_text_candidate','REVIEW',page=p['page'],span=s)
        except Exception as e:flag('render_font_evidence_unavailable','UNKNOWN',detail=str(e))
    if render_status=='PASS' and not font_checked:
        render_status='PASS_FONTS_UNVERIFIED';flag('render_font_check_not_run','UNKNOWN','Major',note='pages rendered and bound, but rendered fonts were not compared with declared fonts (no PDF, pdffonts unavailable, or no declared fonts); do not treat as a full render PASS')

    try:
        import math as _m
        def _u(t):return sum(1.0 if ord(c)>0x2e80 or c in '，。、；：？！（）「」％' else 0.56 for c in t)
        for _i,_sl in enumerate(r.slides,1):
            try:
                for _sh in _sl.shapes:
                    if not (getattr(_sh,'has_table',False) and _sh.has_table):continue
                    _tb=_sh.table;_hits=[]
                    for _ri,_row in enumerate(_tb.rows):
                        for _ci,_cell in enumerate(_row.cells):
                            _pt=ACTIVE['body_pt']
                            for _pp in _cell.text_frame.paragraphs:
                                for _rn in _pp.runs:
                                    if _rn.font.size:_pt=_rn.font.size.pt
                            _avail=(_tb.columns[_ci].width/914400-0.2)/(_pt/72)
                            if _avail<=0:continue
                            for _para in _cell.text_frame.text.split('\n'):
                                _un=_u(_para)*1.06;_ln=max(1,_m.ceil(_un/_avail))
                                if _ln>1 and _un-(_ln-1)*_avail<=2.0:_hits.append((_ri,_ci,_para[:12]));break
                    if _hits:flag('table_cell_orphan_wrap_candidate','REVIEW','Minor',page=_i,object_id=str(_sh.shape_id),detail=dict(cells=_hits[:6],count=len(_hits)),note='Heuristic: the last wrapped line holds only one or two characters. Widen that column or rebalance column widths; confirm in the render.')
            except Exception as _e:flag('table_wrap_scan_page_unavailable','UNKNOWN','Minor',page=_i,detail=str(_e))
    except Exception as e:flag('table_wrap_scan_unavailable','UNKNOWN','Minor',detail=str(e))

    try:
        import re as _re
        for _i,_sl in enumerate(r.slides,1):
            for _pic in _sl._element.xpath('.//p:pic/p:nvPicPr/p:cNvPr'):
                _d=(_pic.get('descr') or '').strip()
                if not _d or _re.fullmatch(r'[\w .-]+\.(png|jpe?g|gif|svg|webp|bmp|tiff?)',_d,_re.I):
                    flag('generic_alt_text','REVIEW','Minor',page=_i,object=_pic.get('name'),note='Picture alt text is empty or a file name; write a short description of what the picture shows (or mark it decorative).')
    except Exception as e:flag('alt_text_scan_unavailable','UNKNOWN','Minor',detail=str(e))

    # Viewers that do not read SVG (older Office, LibreOffice, Keynote, some web viewers) then show nothing.
    try:
        _ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','r':'http://schemas.openxmlformats.org/officeDocument/2006/relationships','asvg':'http://schemas.microsoft.com/office/drawing/2016/SVG/main'}
        for _i,_sl in enumerate(r.slides,1):
            for _b in _sl._element.iter('{%s}blip'%_ns['a']):
                if _b.find('.//{%s}svgBlip'%_ns['asvg']) is not None and _b.get('{%s}embed'%_ns['r']) is None:
                    flag('svg_without_png_fallback','REVIEW','Minor',page=_i,note='SVG picture has no PNG fallback (PowerPoint removes it when it re-saves a deck). Viewers without SVG support will show nothing; deliver the compiler output without re-saving, or re-add the fallback.')
    except Exception as e:flag('svg_fallback_scan_unavailable','UNKNOWN','Minor',detail=str(e))

    # (line-start commas, lone full stops). Check line breaks in the target renderer.
    try:
        for _i,_sl in enumerate(r.slides,1):
            _bad=0
            for _r in _sl._element.xpath('.//a:r'):
                _t=''.join(_r.xpath('./a:t/text()'))
                if not any('\u2e80'<=_c<='\u9fff' or '\uff00'<=_c<='\uffef' or '\u3000'<=_c<='\u303f' for _c in _t):continue
                _rp=_r.find('{http://schemas.openxmlformats.org/drawingml/2006/main}rPr');_lg=_rp.get('lang') if _rp is not None else None
                if not _lg or not _lg.lower().startswith(('zh','ja','ko')):_bad+=1
            if _bad:flag('cjk_run_without_lang','REVIEW','Minor',page=_i,count=_bad,note='Set the appropriate project language on CJK runs; without it PowerPoint may start a line with a comma or leave a full stop alone on the last line.')
    except Exception as e:flag('cjk_lang_scan_unavailable','UNKNOWN','Minor',detail=str(e))

    # Explicit text colours against the slide background (V-26: no light text on a light page, not only light grey).
    try:
        from token_engine import contrast as _contrast
        _ns={'a':'http://schemas.openxmlformats.org/drawingml/2006/main','p':'http://schemas.openxmlformats.org/presentationml/2006/main'}
        for _i,_sl in enumerate(r.slides,1):
            _bg=_sl._element.xpath('./p:cSld/p:bg//a:srgbClr/@val');_bg=(_bg[0] if _bg else 'FFFFFF').upper()
            _fail=[];_weak=[]
            _unjudged=[]
            for _r,_under in text_backgrounds(_sl._element,_bg):
                _t=''.join(_r.xpath('./a:t/text()')).strip()
                if _under is None:
                    if _t:_unjudged.append(_t[:12])
                    continue
                _c=_r.xpath('./a:rPr/a:solidFill/a:srgbClr/@val')
                if not _t or not _c:continue
                _sz=_r.xpath('./a:rPr/@sz');_pt=int(_sz[0])/100 if _sz else 20
                _ratio=_contrast(_c[0].upper(),_under);_need7=4.5 if _pt>=40 else 7.0
                if _ratio<4.5:_fail.append((round(_ratio,2),_c[0].upper(),_t[:24]))
                elif _ratio<_need7:_weak.append((round(_ratio,2),_c[0].upper(),_t[:24]))
            if _fail:flag('low_contrast_text','REVIEW','Major',page=_i,background=_bg,count=len(_fail),worst=min(_fail),note='Text colour is too close to the page background (< 4.5:1) behind it. Avoid light text on a light page and dark text on a dark page.')
            if _unjudged:flag('text_contrast_over_picture','REVIEW','Minor',page=_i,count=len(_unjudged),first=_unjudged[0],note='Text sits on a picture, gradient or translucent fill; check its contrast on the rendered page.')
            if _weak:flag('text_contrast_below_7','REVIEW','Minor',page=_i,background=_bg,count=len(_weak),worst=min(_weak),note='Contrast is between 4.5:1 and 7:1; the default for projected text is 7:1 or more. Explicit colours only; inherited and shape-filled text are not evaluated.')
    except Exception as e:flag('text_contrast_scan_unavailable','UNKNOWN','Minor',detail=str(e))

    try:
        for _i,_sl in enumerate(r.slides,1):
            try:
                _tabs=[x for x in _sl.shapes if getattr(x,'has_table',False) and x.has_table]
                if len(_tabs)!=1:continue
                _t=_tabs[0];_tb=_t.top+_t.height;_others=[x for x in _sl.shapes if x is not _t and (x.has_text_frame and x.text.strip() or getattr(x,'has_chart',False) and x.has_chart or x.shape_type==13)]
                if _others:  # a title-less, table-only page (no other text) is still checked for centring
                    _title=min(_others,key=lambda x:x.top);_rest=[x for x in _others if x is not _title and not (x.top>=_tb-1)]
                    if len(_others)>1 and len([x for x in _others if x is not _title and x.top>=_tb-1])+1!=len(_others):continue
                    if any(getattr(x,'has_chart',False) and x.has_chart or x.shape_type==13 for x in _others):continue

                    if any(x is not _title and x.top>=_tb-1 and x.has_text_frame and (len(x.text.strip())>80 or len([p for p in x.text_frame.paragraphs if p.text.strip()])>2) for x in _others):continue
                    if _rest:continue
                _off=abs((_t.left+_t.width/2)-r.slide_width/2)/r.slide_width
                if _off>0.03:flag('table_only_page_alignment_candidate','REVIEW','Minor',page=_i,object_id=str(_t.shape_id),detail=dict(offset_fraction_of_width=round(_off,3)),note='Editorial default: a table-only page centres the table horizontally. Confirm the page has no other body text.')
            except Exception as _e:flag('table_alignment_scan_page_unavailable','UNKNOWN','Minor',page=_i,detail=str(_e))
    except Exception as e:flag('table_alignment_scan_unavailable','UNKNOWN','Minor',detail=str(e))

    try:
        import re as _re2
        def _units(t):return sum(1.0 if ord(c)>0x2e80 or c in '，。、；：？！（）「」％' else 0.56 for c in t)
        for _i,_sl in enumerate(r.slides,1):
            try:
                for _sh in _sl.shapes:
                    if not getattr(_sh,'has_chart',False) or not _sh.has_chart:continue
                    _cs=_sh.chart._chartSpace;_xml=_cs.xml if hasattr(_cs,'xml') else ''
                    if '<c:barDir val="bar"/>' in _xml:continue
                    _cats=[c.label for c in _sh.chart.plots[0].categories] if len(_sh.chart.plots) else []
                    if len(_cats)<2:continue
                    _m=_re2.search(r'<c:catAx>.*?<a:defRPr[^>]*sz="(\d+)"',_xml,_re2.S);_pt=int(_m.group(1))/100 if _m else ACTIVE['body_pt']
                    _slot=_sh.width/914400*0.80/len(_cats);_need=max(_units(str(c)) for c in _cats)*_pt/72
                    if _need>_slot*0.98:flag('chart_category_label_fit_candidate','REVIEW','Minor',page=i if False else _i,object_id=str(_sh.shape_id),detail=dict(categories=len(_cats),slot_in=round(_slot,2),longest_label_in=round(_need,2),font_pt=_pt),note='Heuristic: category labels may wrap or collide. Widen the chart, shorten labels, or check the render and the Office app.')
            except Exception as _e:flag('chart_label_scan_page_unavailable','UNKNOWN','Minor',page=_i,detail=str(_e))
    except Exception as e:flag('chart_label_scan_unavailable','UNKNOWN','Minor',detail=str(e))

    # even for a plain python-pptx chart, so a render cannot confirm the sign of negative values. Flag them for review in the target Office app.
    try:
        import re as _re
        for _i,_sl in enumerate(r.slides,1):
            for _sh in _sl.shapes:
                try:
                    if not getattr(_sh,'has_chart',False) or not _sh.has_chart:continue
                    _x=_sh.chart._chartSpace.xml
                    if '<c:barChart>' in _x:
                        _neg=[v for v in _re.findall(r'<c:val>.*?</c:val>',_x,_re.S) for v in _re.findall(r'<c:v>(-[0-9.]+(?:[eE][-+]?[0-9]+)?)</c:v>',v)]
                        if _neg:flag('negative_value_render_unverified','REVIEW','Major',page=_i,object_id=str(_sh.shape_id),negative_values=_neg[:8],note='Renderer may draw negative bars as positive; verify sign and direction in the target Office app, do not rely on the LibreOffice render.')
                except Exception as _e:flag('chart_scan_page_unavailable','UNKNOWN','Minor',page=_i,detail=str(_e))
    except Exception as e:flag('chart_scan_unavailable','UNKNOWN','Minor',detail=str(e))
    if sha(deck)!=h:flag('input_changed','FAIL','Critical')
    fail=any(f['status']=='FAIL' for f in findings)
    return {'artifact_sha256':h,'status':'FAIL' if fail else 'REVIEW_REQUIRED','gates':{'G1':'NOT RUN','G2':'NOT RUN','G3':'NOT RUN','G4':'FAIL' if fail else 'NOT RUN'},'render_check':render_status,'objects':objects,'findings':findings,'triage':triage(findings),'metrics':metrics,'typography':t,'limitations':['Gates require independent content, editorial, visual and artifact evidence. No automatic overall PASS.','Bounding rectangles and style references are candidates; nested geometry, inherited effects, actual text overflow and Office playback not verified.','Raster mask is not aesthetic judgement.']}
def triage(findings):
    """What to act on, one by one; the Minor reminders merged by rule. `findings` itself stays complete."""
    action=[dict(id=f['id'],rule=f['rule'],severity=f['severity'],status=f['status'],page=f['page']) for f in findings if f['severity']!='Minor' or f['status']=='FAIL']
    groups={}
    for f in findings:
        if f['severity']=='Minor' and f['status']!='FAIL':
            g=groups.setdefault(f['rule'],dict(rule=f['rule'],count=0,pages=set()));g['count']+=1
            if f['page'] is not None:g['pages'].add(f['page'])
    order={'Critical':0,'Major':1}
    return dict(action=sorted(action,key=lambda f:(order.get(f['severity'],2),f['page'] or 0)),
                minor=[dict(g,pages=sorted(g['pages'])) for g in sorted(groups.values(),key=lambda g:-g['count'])])
def declared_text_families(deck):
    """Families explicitly declared (latin/ea) on runs that carry visible text."""
    A='http://schemas.openxmlformats.org/drawingml/2006/main';fams=set()
    from lxml import etree as E
    with zipfile.ZipFile(deck) as z:
        for n in z.namelist():
            if not re.fullmatch(r'ppt/slides/slide\d+\.xml',n):continue
            for r in E.fromstring(z.read(n)).iter('{%s}r'%A):
                t=r.find('{%s}t'%A);rp=r.find('{%s}rPr'%A)
                if t is None or not (t.text or '').strip() or rp is None:continue
                for tag in ('latin','ea'):
                    e=rp.find('{%s}%s'%(A,tag))
                    if e is not None and e.get('typeface') and not e.get('typeface').startswith('+'):fams.add(e.get('typeface'))
    return fams
def run_fresh(deck,out,dpi=96):
    h=sha(deck);report=render(deck,out,dpi);pdf=Path(out)/(Path(deck).stem+'.pdf');binding={'deck_sha256':h,'pages':{p.name:sha(p) for p in pagefiles(out)},'pdf_sha256':sha(pdf),'renderer':report['renderer'],'dpi':dpi};
    if sha(deck)!=h:raise ValueError('deck changed during render')
    (Path(out)/'binding.json').write_text(json.dumps(binding,indent=2));return binding,pdf
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('deck');p.add_argument('--fresh-render');p.add_argument('--spec');p.add_argument('--compile-report');p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out)
    if out.exists():p.error('refuse overwrite')
    b,pdf=run_fresh(a.deck,a.fresh_render) if a.fresh_render else (None,None);report=audit(a.deck,a.fresh_render,json.loads(Path(a.spec).read_text()) if a.spec else None,json.loads(Path(a.compile_report).read_text()) if a.compile_report else None,pdf,b);out.write_text(json.dumps(report,ensure_ascii=False,indent=2));raise SystemExit(1 if report['status']=='FAIL' else 3)
