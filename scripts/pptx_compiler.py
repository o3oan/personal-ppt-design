"""compile new decks from frozen, explicitly authorized specs.
No modification of existing decks. Native SVG with PNG fallback; GIF bytes preserved.
"""
from presentation_defaults import ACTIVE
import argparse,copy,hashlib,io,json,math,os,tempfile,zipfile
from pathlib import Path
from lxml import etree as E
from pptx import Presentation
from pptx.util import Inches
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.xmlchemy import OxmlElement
from layout_engine import compile_page
from information_engine import box,render,verify,no_effect,color
from asset_engine import audit,bind_page,sha
from media_formats import inspect
from typography_engine import audit as type_audit
from token_engine import contrast
from jsonschema import Draft202012Validator
BASE=Path(__file__).resolve().parents[1]
A='http://schemas.openxmlformats.org/drawingml/2006/main'; R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'; PR='http://schemas.openxmlformats.org/package/2006/relationships'; CT='http://schemas.openxmlformats.org/package/2006/content-types'; SVG='http://schemas.microsoft.com/office/drawing/2016/SVG/main'
def describe_findings(plans,pick):
    """List page, rule and object ids of selected layout findings so a failed build says what to move."""
    hint={'outside_safe_area':'object extends past the safe area (canvas minus margins; 12.333 x 6.5 in for a 13.333 x 7.5 canvas with 0.5 in margins; rects are relative to the safe area)','outside_region':'object extends past its region','overlap_candidate':'two objects overlap; move one or declare intentional_overlaps','estimated_text_overflow':'text taller than its box; enlarge the box or shorten the text'}
    out=[]
    for p in plans:
        for f in p['findings']:
            if pick(f):
                who=f.get('id') or ' & '.join(f.get('ids',[])) or '?'
                out.append(f"page {p['page_id']}: {f['rule']} [{who}] - {hint.get(f['rule'],'see layout_engine')}")
    return '; '.join(out) or 'no detail available'
def need(test,msg):
    if not test:raise ValueError(msg)
def safe(root,name):
    p=(root/name).resolve();need(p.is_relative_to(root) and p.is_file(),'missing/unsafe input '+name);return p
def indexed(items):
    d={x['id']:x for x in items};need(len(d)==len(items),'duplicate identifier');return d
def patch_svg(raw, entries):
    if not entries:return raw
    with zipfile.ZipFile(io.BytesIO(raw)) as z: parts={n:z.read(n) for n in z.namelist()}
    ct=E.fromstring(parts['[Content_Types].xml']);
    if not any(x.get('Extension')=='svg' for x in ct):E.SubElement(ct,'{'+CT+'}Default',Extension='svg',ContentType='image/svg+xml')
    parts['[Content_Types].xml']=E.tostring(ct,encoding='UTF-8',xml_declaration=True,standalone=True)
    for i,(page,shape_id,data) in enumerate(entries,1):
        sp=f'ppt/slides/slide{page}.xml';rp=f'ppt/slides/_rels/slide{page}.xml.rels';root=E.fromstring(parts[sp]);rels=E.fromstring(parts[rp]); ids={x.get('Id') for x in rels};rid=next('rId'+str(j) for j in range(1,len(ids)+2) if 'rId'+str(j) not in ids); name=f'pd-vector-{i}.svg';parts['ppt/media/'+name]=data
        E.SubElement(rels,'{'+PR+'}Relationship',Id=rid,Type=R+'/image',Target='../media/'+name)
        pic=root.xpath('//*[local-name()="pic"][.//*[local-name()="cNvPr"][@id=$id]]',id=str(shape_id));need(len(pic)==1,'SVG picture binding failed');blip=pic[0].find('.//{'+A+'}blip');ext=E.SubElement(blip,'{'+A+'}extLst');e=E.SubElement(ext,'{'+A+'}ext',uri='{96DAC541-7B7A-43D3-8B79-37D633B846F1}');E.SubElement(e,'{'+SVG+'}svgBlip',{'{'+R+'}embed':rid},nsmap={'asvg':SVG})
        for p,x in [(sp,root),(rp,rels)]:parts[p]=E.tostring(x,encoding='UTF-8',xml_declaration=True,standalone=True)
    out=io.BytesIO()
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for n,d in parts.items():z.writestr(n,d)
    return out.getvalue()
def stable_generated_workbooks(raw):
    """Normalize timestamps only in newly generated chart workbooks, never in user sources."""
    def archive(parts):
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
            for name,data in parts.items():
                info=zipfile.ZipInfo(name,(1980,1,1,0,0,0));info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,data)
        return out.getvalue()
    with zipfile.ZipFile(io.BytesIO(raw)) as z:parts={n:z.read(n) for n in z.namelist()}
    for n in parts:
        if not (n.startswith('ppt/embeddings/') and n.endswith('.xlsx')):continue
        with zipfile.ZipFile(io.BytesIO(parts[n])) as z:book={k:z.read(k) for k in z.namelist()}
        key='docProps/core.xml'
        if key in book:
            tree=E.fromstring(book[key]);ns='http://purl.org/dc/terms/'
            for tag in ('created','modified'):
                node=tree.find('{'+ns+'}'+tag)
                if node is not None:node.text='2000-01-01T00:00:00Z'
            book[key]=E.tostring(tree,encoding='UTF-8',xml_declaration=True,standalone=True)
        parts[n]=archive(book)
    return archive(parts)
def verify_readback(reopened,plans,records,info,notes):
    """Verify text and native data in the reopened deck; not a renderer or proof of full OOXML equivalence."""
    checks=[];by={(r['page_id'],r['object_id']):r for r in records}
    for i,plan in enumerate(plans):
        slide=reopened.slides[i];shapes={sh.shape_id:sh for sh in slide.shapes}
        for o in plan['objects']:
            rec=by[(plan['page_id'],o['id'])];sh=[shapes[id] for id in rec['shape_ids']];kind=o['kind'];ok=True
            if kind=='text':ok=len(sh)==1 and sh[0].text_frame.text==o['text']
            elif kind=='table':
                d=info[o['payload_ref']]['data'];t=sh[0].table;rows=[[t.cell(x,y).text for y in range(len(t.columns))] for x in range(len(t.rows))];ok=rows==[d['columns']]+d['rows']
            elif kind=='chart':
                s=info[o['payload_ref']];d=s['data'];c=sh[0].chart;ok=[x.name for x in c.series]==[x['name'] for x in d['series']]
                if s['chart_type']!='scatter':
                    ok=ok and [x.label for x in c.plots[0].categories]==d['categories'] and [list(x.values) for x in c.series]==[x['values'] for x in d['series']]
                else:
                    ns={'c':'http://schemas.openxmlformats.org/drawingml/2006/chart'};chart_xml=E.fromstring(E.tostring(c._chartSpace));pairs=[]
                    for series in chart_xml.xpath('//c:scatterChart/c:ser',namespaces=ns):
                        xs=[float(v) for v in series.xpath('c:xVal/c:numRef/c:numCache/c:pt/c:v/text()',namespaces=ns)];ys=[float(v) for v in series.xpath('c:yVal/c:numRef/c:numCache/c:pt/c:v/text()',namespaces=ns)];pairs.append([list(p) for p in zip(xs,ys,strict=True)])
                    ok=ok and pairs==[x['points'] for x in d['series']]
                ok=ok and c.value_axis.minimum_scale==s['axis'][0] and c.value_axis.maximum_scale==s['axis'][1]
            elif kind=='diagram':
                d=info[o['payload_ref']]['data'];actual=[x.text_frame.text for x in sh if x.has_text_frame];lab=[e['label'] for e in d['edges'] if str(e.get('label','')).strip()];ok=actual==lab+[n['label'] for n in d['nodes']] and len(sh)==len(d['edges'])+len(lab)+len(d['nodes'])
            elif kind=='image':
                pic=sh[0];l,t,r,b=rec['media']['crop'];ok=all(math.isclose(x,y,abs_tol=2e-5) for x,y in zip([pic.crop_left,pic.crop_top,pic.crop_right,pic.crop_bottom],[l,t,1-r,1-b]))
            need(ok,'native output readback mismatch '+plan['page_id']+'/'+o['id']);checks.append({'page':plan['page_id'],'object':o['id'],'kind':kind,'status':'PASS_LOCAL_READBACK'})
        if plan['page_id'] in notes:need(slide.notes_slide.notes_text_frame.text==notes[plan['page_id']],'notes readback mismatch')
    return checks
def compile_deck(spec,root,out):
    """Compile with the spec's own language tag, so it does not depend on the caller's environment."""
    previous=os.environ.get('PERSONAL_DESIGN_LOCALE')
    if spec.get('locale'):os.environ['PERSONAL_DESIGN_LOCALE']=spec['locale']
    try:return _compile_deck(spec,root,out)
    finally:
        if previous is None:os.environ.pop('PERSONAL_DESIGN_LOCALE',None)
        else:os.environ['PERSONAL_DESIGN_LOCALE']=previous
def _compile_deck(spec,root,out):
    root=Path(root).resolve();out=Path(out);need(not out.exists(),'refuse overwrite');need(out.suffix.lower()=='.pptx','PPTX output required');Draft202012Validator(json.loads((BASE/'schemas/deck-spec.schema.json').read_text())).validate(spec)
    need(spec['contract']['mode']=='new_deck','existing deck edits unsupported');need(spec['contract']['content_authority']=='approved_spec','approved content specification required')
    manifest=spec['manifest']; need(len({x['file'] for x in manifest})==len(manifest),'duplicate manifest path'); hashes={x['file']:x['sha256'] for x in manifest}
    for f,d in hashes.items():need(sha(safe(root,f))==d,'manifest mismatch '+f)
    src=indexed(spec['sources']);
    for source in src.values():
        f=source['file'];need(f in hashes,'source snapshot absent from manifest');need(json.loads(safe(root,f).read_text())=={k:v for k,v in source.items() if k!='file'},'source snapshot differs from spec')
    inf=indexed(spec['information']); custom=indexed(spec['custom']); pages=spec['pages'];need(len({p['page_id'] for p in pages})==len(pages),'duplicate page');need(all(p['canvas']==pages[0]['canvas'] for p in pages),'mixed canvas')
    asset_spec=spec['assets'];ar=audit(asset_spec,root);need(ar['status'] not in ('FAIL','UNKNOWN'),'asset audit blocked');assets=indexed(ar['assets']);need(all(hashes.get(a['file'])==a['sha256'] for a in assets.values()),'asset absent from manifest')
    plans=[compile_page(p) for p in pages]
    need(all(p['status']!='FAIL' for p in plans),'geometry gate failed: '+describe_findings(plans,lambda f:f['level']=='FAIL'))
    need(all(not any(f['rule'] in ('overlap_candidate','estimated_text_overflow') for f in p['findings']) for p in plans),'unresolved overlap/overflow: '+describe_findings(plans,lambda f:f['rule'] in ('overlap_candidate','estimated_text_overflow')))
    need(all(u['page_id'] in {p['page_id'] for p in pages} for u in ar['placements']),'orphan placement page')
    r=Presentation();r.slide_width,r.slide_height=map(Inches,pages[0]['canvas']);svg=[];records=[];info_review=[];font=spec['font'];fonts=set();sizes=set(); used_info=set();used_custom=set();style_signals=[];appearance=spec.get('appearance',{});bgs=appearance.get('page_backgrounds',{});styles=appearance.get('text_styles',{});used_styles=set();need(set(bgs)<={p['page_id'] for p in pages},'orphan page background')
    for idx,plan in enumerate(plans,1):
        slide=r.slides.add_slide(r.slide_layouts[6]); slide.background.fill.solid();bg=bgs.get(plan['page_id'],'FFFFFF');slide.background.fill.fore_color.rgb=color(bg);uses={u['object_id']:u for u in bind_page(plan,ar)}
        for o in plan['objects']:
            q=o['absolute_rect'];kind=o['kind'];ref=o.get('payload_ref');before=len(slide.shapes);media=None
            if kind=='text':
                style_id=plan['page_id']+'/'+o['id'];style=styles.get(style_id,{});used_styles.add(style_id);actual_font=style.get('font',font);fonts.add(actual_font);sizes.add(o['font_pt']);box(slide,q,o['text'],{'font':actual_font,'font_pt':o['font_pt'],'style':{k:v for k,v in style.items() if k!='font'}});ratio=contrast(style.get('text_color','171717'),bg);
                if ratio<4.5:style_signals.append({'page':idx,'object_id':o['id'],'rule':'contrast_review','ratio':ratio})
            elif kind in ('chart','diagram','table'):
                s={k:v for k,v in inf[ref].items() if k!='id'};need(s['kind']==kind,'information kind mismatch');source=src[s['source_id']];verify(s,source);fonts.add(s['font']);sizes.add(s['font_pt']);info_rep=render(slide,q,s,source);info_review.extend((idx,ref,n) for n in (info_rep or {}).get('review',[]) if isinstance(n,str) and 'collide' in n);used_info.add(ref)
            elif kind=='image':
                u=uses[o['id']];a=assets[ref];p=safe(root,a['file']);need(sha(p)==a['sha256'],'asset changed');preview,m,_=inspect(p,a.get('poster_frame'));need(m['embedding'] in ('native_svg_candidate','native_gif_candidate','native_raster'),'conversion required; supply separately approved and registered compatible derivative; no silent flattening')
                need(m['format'] in ('PNG','JPEG','GIF','SVG'),'unsupported native format; explicit derivative required')
                if m['format']=='JPEG':
                    from PIL import Image
                    with Image.open(p) as im:need(im.getexif().get(274,1)==1,'EXIF rotation requires normalized derivative')
                x,y,w,h=q;aw,ah=u['actual_inches'];x+=(w-aw)/2;y+=(h-ah)/2;data=p.read_bytes();stream=io.BytesIO(data)
                if m['kind']=='vector':
                    import cairosvg
                    stream=io.BytesIO(cairosvg.svg2png(bytestring=data,output_width=preview.width,output_height=preview.height,unsafe=False))
                sh=slide.shapes.add_picture(stream,*(Inches(v) for v in (x,y,aw,ah)));sh._element.nvPicPr.cNvPr.set('descr',(u.get('purpose') or a.get('source') or '').strip());l,t,rr,b=u['crop'];sh.crop_left=l;sh.crop_top=t;sh.crop_right=1-rr;sh.crop_bottom=1-b
                if m['kind']=='vector':svg.append((idx,sh.shape_id,data))
                media={'format':m['format'],'sha256':a['sha256'],'crop':u['crop'],'frame_count':m.get('frame_count'),'durations_ms':m.get('durations_ms'),'review':'actual playback/Office vector fidelity not certified'}
            elif kind in ('shape','custom'):
                s=custom[ref];need(s['type'] in ('rect','ellipse'),'unsupported custom primitive');need(s['type']!='ellipse' or bool(s.get('semantic_reason')),'ellipse requires a declared purpose');sh=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE if s['type']=='rect' else MSO_SHAPE.OVAL,*(Inches(v) for v in q));no_effect(sh);sh.fill.solid();sh.fill.fore_color.rgb=color(s['fill']);sh.line.fill.background();used_custom.add(ref)
            else:raise ValueError('unsupported object '+kind)
            new=list(slide.shapes)[before:];need(new,'empty output');
            for j,sh in enumerate(new):sh.name=f'{plan["page_id"]}/{o["id"]}/{j+1}'
            records.append({'page':idx,'page_id':plan['page_id'],'object_id':o['id'],'shape_ids':[sh.shape_id for sh in new],'kind':kind,'media':media})
        if plan['page_id'] in spec.get('notes',{}):slide.notes_slide.notes_text_frame.text=spec['notes'][plan['page_id']]
    need(set(styles)<=used_styles,'orphan text style');need(set(spec.get('notes',{}))<={p['page_id'] for p in pages},'orphan notes');need(used_info==set(inf) and used_custom==set(custom),'unused payload');need(len(fonts)<=ACTIVE['maximum_family_count'],'family count exceeds the active preset')
    raw=io.BytesIO();r.save(raw);data=stable_generated_workbooks(patch_svg(raw.getvalue(),svg))
    # Audit before publishing; unresolved inheritance remains explicit, never full acceptance.
    out.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        temp=Path(td)/'compiled.pptx';temp.write_bytes(data);reopened=Presentation(temp);need(len(reopened.slides)==len(pages),'slide count mismatch');readback=verify_readback(reopened,plans,records,inf,spec.get('notes',{}));ta=type_audit(temp);need(not any(f['level']=='FAIL' for f in ta['findings']),'output typography failed');
        with zipfile.ZipFile(temp) as z:need(z.testzip() is None,'corrupt output');
        for f,d in hashes.items():need(sha(safe(root,f))==d,'input changed during compile '+f)
        with out.open('xb') as f:f.write(data)
    return {'status':'REVIEW_REQUIRED','output_sha256':sha(out),'spec_sha256':hashlib.sha256(json.dumps(spec,sort_keys=True,ensure_ascii=False).encode()).hexdigest(),'records':records,'information_review':[{'page':i,'object':o,'note':n} for i,o,n in info_review],'readback':readback,'plans':plans,'asset_audit':ar,'typography':ta,'font_size_review':len(sizes)>ACTIVE["preferred_size_count"],'style_signals':style_signals,'limitations':['New decks only; no protected existing-slide modification.','No automatic PDF/APNG/WebP conversion or animation flattening.','SVG extension and GIF byte preservation are structural evidence, not Office playback or vector fidelity.','Review actual fonts, content, semantics, render and claims before delivery.']}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('spec',type=Path);p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();print(json.dumps(compile_deck(json.loads(a.spec.read_text()),a.root,a.out),ensure_ascii=False,indent=2))
