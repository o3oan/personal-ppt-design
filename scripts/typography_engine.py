#!/usr/bin/env python3
"""Conservative typography gate: local run/paragraph/list defaults; unresolved inheritance blocks PASS."""
from presentation_defaults import ACTIVE
import argparse, json, re, zipfile, posixpath, unicodedata, collections, math
from pathlib import Path
from xml.etree import ElementTree as ET
from PIL import ImageFont
from inspect_pptx import inspect, tag,A,P
BASE=Path(__file__).resolve().parents[1]
TOK=ACTIVE
def measure_wrapped(text,font,pt,width,height,index=0,leading=1.3,after_pt=6,dpi=144):
    if not all(math.isfinite(x) and x>0 for x in (pt,width,height,leading,dpi)) or after_pt<0: raise ValueError('invalid dimensions')
    if pt<TOK['minimum_pt']: raise ValueError('below minimum font size')
    face=ImageFont.truetype(font,round(pt*dpi/72),index=index); limit=width*dpi; lines=[]; too_wide=False; kinsoku=[]
    for para in text.split('\n'):
        line=''
        for word in re.findall(r'[A-Za-z0-9]+(?:[\-’\'][A-Za-z0-9]+)*|[^\S\n]+|.',para):
            if line and face.getlength(line+word)>limit:
                if word[0] in '，。！？；：、）】》」』' or line[-1] in '（【《「『': kinsoku.append(len(lines)+1)
                lines.append(line.rstrip()); line=word.lstrip()
            else: line+=word
            if face.getlength(line)>limit: too_wide=True
        lines.append(line.rstrip())
    asc,desc=face.getmetrics(); h=len(lines)*max((asc+desc)/dpi,pt/72*leading)+(len(text.split('\n'))-1)*after_pt/72
    return dict(lines=lines,height_inches=h,width_overflow_candidate=too_wide,height_overflow_candidate=h>height,kinsoku_review_lines=kinsoku,limitations='Single face; approximate wrap, not Office shaping, mixed-run, chart/table or actual render proof.')
def script(c):
    n=ord(c)
    if 0x2e80<=n<=0x9fff or 0xf900<=n<=0xfaff or 0x20000<=n<=0x323af or 0xff00<=n<=0xffef: return 'ea'
    if unicodedata.bidirectional(c) in ('AL','R','AN'): return 'cs'
    return 'latin'
def resolve_theme_face(token, sc, lang, themes):
    # A unique relationship-derived theme only; no guesses for conflicting themes.
    if len(themes)!=1 or not re.fullmatch(r'\+(mj|mn)-(lt|ea|cs)',token or ''): return None
    kind='majorFont' if token.startswith('+mj') else 'minorFont'; target={'lt':'latin','ea':'ea','cs':'cs'}[token[-2:]]
    font=themes[0].find('.//'+tag(A,'fontScheme')+'/'+tag(A,kind))
    if font is None: return None
    if target=='ea':
        mapping={'zh-TW':'Hant','zh-HK':'Hant','zh-CN':'Hans','ja-JP':'Jpan','ko-KR':'Hang'}
        # Hant does not alone distinguish Taiwan/Hong Kong glyph shapes.
        code=mapping.get(lang)
        matches=[f.get('typeface') for f in font.findall(tag(A,'font')) if f.get('script')==code and f.get('typeface')]
        if len(set(matches))==1: return matches[0]
    child=font.find(tag(A,target)); return child.get('typeface') if child is not None else None

def chart_text_audit(root):
    """inspect a chart part. Returns None if not a chart; else (unresolved_elements, explicit_sizes).
    Every text-bearing element (title, axis titles, tick labels, legend, data labels) must be absent/deleted or have a size
    from its own txPr/rich text or from chartSpace txPr. Declared XML only: PowerPoint/LibreOffice default rendering is not proven."""
    C='http://schemas.openxmlformats.org/drawingml/2006/chart'
    q=lambda t:'{%s}%s'%(C,t)
    if root.tag!=q('chartSpace'):return None
    ch=root.find(q('chart'))
    if ch is None:return None
    def sz(el):
        if el is None:return None
        v=[int(d.get('sz')) for d in el.iter() if d.tag in (tag(A,'defRPr'),tag(A,'rPr')) and d.get('sz')]
        return min(v)/100 if v else None
    default=sz(root.find(q('txPr')));unres=[];allsz=[]
    if default is not None:allsz.append(default)
    def need(name,el):
        v=sz(el) if el is not None else None
        v=v if v is not None else default
        if v is None:unres.append(name)
        elif el is not None:allsz.append(v)
    title=ch.find(q('title'));atd=ch.find(q('autoTitleDeleted'))
    if title is not None:need('title',title)
    elif not(atd is not None and atd.get('val') in ('1','true')):unres.append('auto_title_possible')
    for tg in ('catAx','valAx','dateAx','serAx'):
        for ax in ch.iter(q(tg)):
            dl=ax.find(q('delete'))
            if dl is not None and dl.get('val') in ('1','true'):continue
            tl=ax.find(q('tickLblPos'))
            if tl is None or tl.get('val')!='none':need(tg+'_tick_labels',ax.find(q('txPr')))
            if ax.find(q('title')) is not None:need(tg+'_title',ax.find(q('title')))
    lg=ch.find(q('legend'))
    if lg is not None:need('legend',lg.find(q('txPr')))
    for d in ch.iter(q('dLbls')):
        if any(e.tag in (q('showVal'),q('showCatName'),q('showSerName'),q('showPercent')) and e.get('val') in ('1','true') for e in d):need('data_labels',d.find(q('txPr')))
    return unres,allsz
def audit(deck,check_fonts=False):
    inv=inspect(deck); findings=[]; sizes=set(); by_page=collections.defaultdict(set); families=set(); font_samples=collections.defaultdict(set); records=[]
    def flag(level,rule,**kw): findings.append(dict(level=level,rule=rule,**kw))
    with zipfile.ZipFile(deck) as z:
        for slide in inv['slides']:
            page=slide['page']; themes=[ET.fromstring(z.read(p)) for p in slide['dependencies'] if re.fullmatch(r'ppt/theme/theme\d+\.xml',p)]; parts=[slide['part']]+[p for p in slide['dependencies'] if re.fullmatch(r'ppt/charts/chart\d+\.xml',p)]
            for part in parts:
                root=ET.fromstring(z.read(part)); parents={c:p for p in root.iter() for c in p}
                def anc(el,t):
                    while el in parents:
                        el=parents[el]
                        if el.tag==t: return el
                for i,run in enumerate(e for e in root.iter() if e.tag in (tag(A,'r'),tag(A,'fld'))):
                    text=run.findtext(tag(A,'t')) or ''
                    if not text.strip(): continue
                    para=anc(run,tag(A,'p')); body=parents.get(para); pp=para.find(tag(A,'pPr')) if para is not None else None; lvl=int(pp.get('lvl','0')) if pp is not None else 0
                    ls=body.find(tag(A,'lstStyle')) if body is not None else None
                    props=[run.find(tag(A,'rPr')), pp.find(tag(A,'defRPr')) if pp is not None else None,ls.find(tag(A,f'lvl{lvl+1}pPr')+'/'+tag(A,'defRPr')) if ls is not None else None,ls.find(tag(A,'defPPr')+'/'+tag(A,'defRPr')) if ls is not None else None]
                    props=[p for p in props if p is not None]; size=next((p.get('sz') for p in props if p.get('sz') is not None),None); loc=dict(page=page,part=part,run=i)
                    bp=body.find(tag(A,'bodyPr')) if body is not None else None; af=bp.find(tag(A,'normAutofit')) if bp is not None else None
                    if size is None: flag('UNKNOWN','size_inheritance',**loc)
                    else:
                        nominal=int(size)/100; sizes.add(nominal); by_page[page].add(nominal); effective=nominal*(int(af.get('fontScale','100000'))/100000 if af is not None else 1); records.append(dict(**loc,nominal_pt=nominal,effective_pt=effective))
                        if effective<TOK['minimum_pt']: flag('FAIL','minimum_pt',**loc,pt=effective)
                        if af is not None: flag('UNKNOWN','dynamic_autofit',**loc)
                    for sc in {script(c) for c in text if not c.isspace() and (c.isalnum() or script(c)!='latin')} or {'latin'}:
                        f=next((p.find(tag(A,sc)).get('typeface') for p in props if p.find(tag(A,sc)) is not None and p.find(tag(A,sc)).get('typeface')),None)
                        if f and f.startswith('+'):
                            lang=next((p.get('lang') for p in props if p.get('lang')),None); f=resolve_theme_face(f,sc,lang,themes)
                        if not f: flag('UNKNOWN','font_inheritance_or_theme',**loc,script=sc,declared=f)
                        else: families.add(f); font_samples[f].update(c for c in text if script(c)==sc)
                if part!=slide['part']:
                    for j,tx in enumerate(e for e in root.iter() if e.tag.endswith('}txPr')):
                        for d in tx.iter(tag(A,'defRPr')):
                            if d.get('sz') is not None:
                                v=int(d.get('sz'))/100;sizes.add(v);by_page[page].add(v)
                                if v<TOK['minimum_pt']:flag('FAIL','chart_default_minimum_pt',page=page,part=part,object=j,pt=v)
                    ca=chart_text_audit(root)
                    if ca is None:flag('UNKNOWN','chart_generated_labels_or_defaults',page=page,part=part)
                    else:
                        unres,szs=ca
                        for v in szs:
                            sizes.add(v);by_page[page].add(v)
                            if v<TOK['minimum_pt'] and not any(f['rule']=='chart_default_minimum_pt' and f.get('part')==part and f.get('pt')==v for f in findings):flag('FAIL','chart_default_minimum_pt',page=page,part=part,pt=v)
                        if unres:flag('UNKNOWN','chart_generated_labels_or_defaults',page=page,part=part,unresolved=unres,note='XML does not fix the size/visibility of these generated elements; renderer defaults may apply')
                if any(e.tag.endswith('}relIds') for e in root.iter()): flag('UNKNOWN','diagram_or_external_text',page=page,part=part)
            # Visible inherited master/layout text may exist, cannot assert total coverage.
            for part in slide['dependencies']:
                if re.fullmatch(r'ppt/(slideLayouts/slideLayout|slideMasters/slideMaster)\d+\.xml',part):
                    x=ET.fromstring(z.read(part))
                    for sp in x.iter(tag(P,'sp')):
                        if sp.find('.//'+tag(P,'ph')) is None and any((t.text or '').strip() for t in sp.iter(tag(A,'t'))): flag('UNKNOWN','master_layout_visible_text',page=page,part=part)

    counted=set().union(*(s for pg,s in by_page.items() if pg!=1)) if len(by_page)>1 else set(sizes)
    cover_only=sorted(by_page.get(1,set())-counted) if len(by_page)>1 else []
    if len(counted)>TOK['preferred_size_count']: flag('REVIEW','size_count',values=sorted(counted),cover_only_sizes_excluded=cover_only)
    actual=set(); font_report={}
    if check_fonts:
        from font_manager import inventory,resolve
        try:
            rows=inventory()
            for f,sample in font_samples.items():
                r=resolve(f,''.join(sorted(sample)),rows=rows); font_report[f]=r; canonical={x.get('canonical_family') for x in r['faces'] if 'error' not in x and not x['missing_glyphs']}
                if r['status']!='AVAILABLE' or len(canonical)!=1 or None in canonical: flag('UNKNOWN','font_face_or_glyph',family=f,status=r['status'])
                else: actual.update(canonical)
        except Exception as e: flag('UNKNOWN','font_inventory_unavailable',detail=str(e))
    elif families: flag('UNKNOWN','installed_font_check_not_run')
    if len(actual)>TOK['maximum_family_count']: flag('FAIL','family_count',values=sorted(actual))
    if len(families)>TOK['maximum_family_count'] and len(actual)<=TOK['maximum_family_count']: flag('UNKNOWN','declared_family_count_needs_resolution',values=sorted(families))
    status='FAIL' if any(f['level']=='FAIL' for f in findings) else 'UNKNOWN' if any(f['level']=='UNKNOWN' for f in findings) else 'REVIEW' if findings else 'PASS_LOCAL_CHECKS'
    return dict(status=status,sizes=sorted(sizes),declared_families=sorted(families),resolved_installed_families=sorted(actual),findings=findings,records=records,font_report=font_report,limitations=['Local OOXML subset only. Master/layout inheritance incomplete; unique theme tokens supported, chart generated labels unresolved.','Installed family is not proof of actual rendered face or selected weight.','PASS_LOCAL_CHECKS is not deck acceptance. Full rendering and G1–G4 required.'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('deck');p.add_argument('--check-fonts',action='store_true');a=p.parse_args();r=audit(a.deck,a.check_fonts);print(json.dumps(r,ensure_ascii=False,indent=2));raise SystemExit(1 if r['status']=='FAIL' else 3 if r['status']=='UNKNOWN' else 0)
