"""Native information objects. Explicit source snapshots; no inferred data."""
import os
from presentation_defaults import ACTIVE
import math, json, argparse
from pathlib import Path
from pptx.chart.data import CategoryChartData, XyChartData
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE, MSO_CONNECTOR
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR, MSO_AUTO_SIZE
from pptx.dml.color import RGBColor
from pptx.util import Inches, Pt
from pptx.oxml.xmlchemy import OxmlElement
from jsonschema import Draft202012Validator
SCHEMA=Path(__file__).resolve().parents[1]/'schemas'/'information-spec.schema.json'
TYPES={'bar':'comparison','line':'trend','stacked':'part-to-whole','scatter':'association'}
def require(ok,msg):
    if not ok: raise ValueError(msg)
def finite(v): return isinstance(v,(float,int)) and not isinstance(v,bool) and math.isfinite(v)
def unique(seq):return len(set(seq))==len(seq)
def verify(spec,source):
    Draft202012Validator(json.loads(SCHEMA.read_text())).validate(spec)
    require(spec['source_id']==source.get('id'),'source identity mismatch')
    require(spec['data']==source.get('data'),'source data mismatch (including order and labels)')
    require(spec['context']==source.get('context'),'source context mismatch')
    require(spec['font_pt']>=ACTIVE['minimum_pt'],'below active minimum')
    d=spec['data'];kind=spec['kind'];notes=[]
    if kind=='chart':
        chart=spec['chart_type'];require(spec['relationship']==TYPES[chart],f"chart relationship mismatch: a {chart} chart uses relationship {TYPES[chart]!r}")
        require(all(spec['context'].get(k) for k in ('unit','population','period','denominator')),'missing chart context')
        require(d.get('series') and unique([s['name'] for s in d['series']]),'duplicate or missing series')
        vals=[]
        if chart=='scatter':
            require(spec['context'].get('x_unit'),'missing x unit')
            for s in d['series']:
                require(s.get('points') and all(len(p)==2 and all(finite(v) for v in p) for p in s['points']),'invalid scatter points');vals.extend(p[1] for p in s['points'])
        else:
            cats=d.get('categories',[]);require(cats and unique(cats),'duplicate or missing categories')
            for s in d['series']:
                require(len(s.get('values',[]))==len(cats),'series length mismatch')
                require(all(finite(v) for v in s['values']),'missing/nonfinite values unsupported; never replace with zero');vals.extend(s['values'])
            if chart=='line':
                times=d.get('time_positions',[]);require(len(times)==len(cats) and all(finite(t) for t in times),'explicit time positions required');steps=[b-a for a,b in zip(times,times[1:])];require(all(t>0 for t in steps) and all(math.isclose(t,steps[0]) for t in steps),'unequal time spacing requires different encoding')
            if chart=='stacked':
                require(spec['context'].get('exclusive') is True and spec['context'].get('common_denominator') is True,'stacked chart: context must declare exclusive: true and common_denominator: true (parts are mutually exclusive and share one whole)')
                total=spec['context'].get('total');require(all(v>=0 for v in vals),'stacked values must be non-negative')
                sums=[sum(s['values'][i] for s in d['series']) for i in range(len(cats))]
                if total is None:require(all(v>0 for v in sums),'each stacked category needs a positive total')  # absolute stacks (totals may differ by category); axis must reach the largest total
                else:require(finite(total) and total>0 and all(math.isclose(v,total) for v in sums),'parts do not match declared total (omit context.total for absolute stacks whose category totals differ)')
                vals+=sums
        lo,hi=spec['axis'];require(finite(lo) and finite(hi) and lo<hi and lo<=min(vals) and hi>=max(vals),'axis clips data or invalid')
        if chart in ('bar','stacked'):require(lo==0 if min(vals)>=0 else hi==0 if max(vals)<=0 else hi>=0 and lo<=0,'bar must include zero baseline')
        if chart=='line' and lo!=0:require(spec.get('axis_reason'),'nonzero line baseline requires rationale')
        require(not d.get('uncertainty') and not spec['context'].get('uncertainty_required'),'uncertainty encoding unsupported; use alternative')
        notes.append('Source snapshot equality is not independent source verification; review denominators and chart semantics.')
    elif kind=='diagram':
        nodes=d.get('nodes',[]);edges=d.get('edges',[]);ids=[n['id'] for n in nodes];require(nodes and unique(ids),'duplicate/missing nodes')
        require(unique([e['id'] for e in edges]),'duplicate edge id')
        for e in edges:
            if 'to_edge' in e:
                tgt=next((x for x in edges if x['id']==e['to_edge']),None)
                require('to' not in e and e['from'] in ids and tgt is not None and 'to' in tgt and e['to_edge']!=e['id'],'to_edge must name a node-to-node edge and replaces `to`')
            else:require(e['from'] in ids and e['to'] in ids and e['from']!=e['to'],'invalid edge endpoint/self-loop unsupported')
            require(e['relation'] in ('flow','optional','association','hypothesis','hierarchy','dependency'),f"unsupported edge relation {e['relation']!r}; allowed: flow, optional, association, hypothesis, hierarchy, dependency")
            require(isinstance(e['directed'],bool) and (str(e.get('label','')).strip() or (e['relation']=='flow' and e['directed'])),'explicit direction and edge label required (a directed `flow` edge may omit its label)')
            if e['relation']=='hypothesis':require(e['directed'] and e.get('label','').startswith('H'),'hypothesis label/direction required')
        require(spec['relationship'] in ('process','hierarchy','network','research-model'),f"unsupported diagram relationship {spec['relationship']!r}; allowed: process, hierarchy, network, research-model")
        require(set(spec['positions'])==set(ids),'positions must cover exact node set')
        require(set(spec['edge_labels'])=={e['id'] for e in edges if str(e.get('label','')).strip()},'edge_labels must cover exactly the edges that have a label (unlabeled flow edges need no entry)')
        for x,y,w,h in spec['edge_labels'].values():require(all(finite(v) for v in (x,y,w,h)) and min(x,y)>=0 and min(w,h)>0 and x+w<=1.000001 and y+h<=1.000001,'edge label outside diagram')
        boxes=list(spec['positions'].values())
        for x,y,w,h in boxes:require(all(finite(v) for v in (x,y,w,h)) and min(x,y)>=0 and min(w,h)>0 and x+w<=1.000001 and y+h<=1.000001,'node outside diagram')
        for i,(x,y,w,h) in enumerate(boxes):
            for X,Y,W,H in boxes[i+1:]:require(min(x+w,X+W)-max(x,X)<=1e-8 or min(y+h,Y+H)-max(y,Y)<=1e-8,'node overlap')
        notes.append('Straight edge routing; crossing, label collision, moderation on edges and complex topology require review or custom renderer.')
    else:
        cols=d.get('columns',[]);rows=d.get('rows',[]);require(cols and rows and unique(cols),'missing/duplicate columns')
        require(all(len(r)==len(cols) and all(isinstance(v,str) for v in r) for r in rows),'table requires exact rectangular display strings')
        require(len(spec['weights'])==len(cols) and all(finite(v) and v>0 for v in spec['weights']),'invalid column weights')
        require(len(spec['alignments'])==len(cols),'invalid alignments')
    return {'status':'PASS_LOCAL_CHECKS','review':notes}
def color(hexstr):return RGBColor.from_string(hexstr)
def font(f,spec, bold=False):
    f.name=spec['font'];f.size=Pt(spec['font_pt']);f.color.rgb=color(spec.get('style',{}).get('text_color','171717'));f.bold=bold
    # Author explicit East Asian/complex-script declarations instead of inheriting theme defaults.
    for sc in ('ea','cs'):
        rp=f._rPr; e=rp.find('{http://schemas.openxmlformats.org/drawingml/2006/main}'+sc)
        if e is None:
            e=OxmlElement('a:'+sc);rp.insert_element_before(e,*(['a:cs','a:sym','a:hlinkClick','a:hlinkMouseOver','a:rtl','a:extLst'] if sc=='ea' else ['a:sym','a:hlinkClick','a:hlinkMouseOver','a:rtl','a:extLst']))
        e.set('typeface',spec['font'])

def set_lang(run,line):

    locale = os.environ.get("PERSONAL_DESIGN_LOCALE")
    if locale:
        run.font._rPr.set("lang", locale)

def text(tf,txt,spec,align=PP_ALIGN.LEFT,bold=False):
    tf.clear();tf.word_wrap=True;tf.auto_size=MSO_AUTO_SIZE.NONE;tf.margin_left=tf.margin_right=Inches(.08);tf.margin_top=tf.margin_bottom=Inches(.03);tf.vertical_anchor={'top':MSO_ANCHOR.TOP,'bottom':MSO_ANCHOR.BOTTOM}.get(spec.get('style',{}).get('valign'),MSO_ANCHOR.MIDDLE)
    for i,line in enumerate(txt.split('\n')):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph();p.alignment=align;r=p.add_run();r.text=line;font(r.font,spec,bold);set_lang(r,line)

DIAGRAM_LINE_PT=ACTIVE["diagram_line_pt"]
def no_effect(sh):
    for child in list(sh._element):
        if child.tag.endswith('}style'):sh._element.remove(child)
    sh._element.spPr.append(OxmlElement('a:effectLst'))
def box(slide,rect,txt,spec,outline=False):
    sh=slide.shapes.add_shape(MSO_SHAPE.RECTANGLE,*(Inches(v) for v in rect)) if outline else slide.shapes.add_textbox(*(Inches(v) for v in rect))
    if outline:
        sh.fill.solid();sh.fill.fore_color.rgb=color(spec.get('style',{}).get('node_fill','FFFFFF'));sh.line.color.rgb=color(spec.get('style',{}).get('accent','244E78'));sh.line.width=Pt(DIAGRAM_LINE_PT);no_effect(sh)
    style=spec.get('style',{});align={'left':PP_ALIGN.LEFT,'center':PP_ALIGN.CENTER,'right':PP_ALIGN.RIGHT}.get(style.get('align'),PP_ALIGN.CENTER if outline else PP_ALIGN.LEFT);text(sh.text_frame,txt,spec,align,style.get('bold',False));return sh

def render(slide,rect,spec,source):
    report=verify(spec,source); x,y,w,h=rect;d=spec['data'];kind=spec['kind']
    require(w>0 and h>0,'invalid region')
    if kind=='chart':
        ct=spec['chart_type'];typ={'bar':XL_CHART_TYPE.BAR_CLUSTERED,'line':XL_CHART_TYPE.LINE_MARKERS,'stacked':XL_CHART_TYPE.COLUMN_STACKED,'scatter':XL_CHART_TYPE.XY_SCATTER}[ct]
        if ct=='scatter':
            data=XyChartData()
            for s in d['series']:
                ser=data.add_series(s['name'])
                for a,b in s['points']:ser.add_data_point(a,b)
        else:
            data=CategoryChartData();data.categories=d['categories']
            for s in d['series']:data.add_series(s['name'],s['values'])
        ch=slide.shapes.add_chart(typ,*(Inches(v) for v in rect),data).chart;ch.has_title=False;font(ch.font,spec)
        ch.has_legend=len(d['series'])>1
        if ch.has_legend:ch.legend.position=XL_LEGEND_POSITION.BOTTOM;ch.legend.include_in_layout=False;font(ch.legend.font,spec)
        for ax in (ch.category_axis,ch.value_axis):font(ax.tick_labels.font,spec)
        ch.value_axis.minimum_scale=spec['axis'][0];ch.value_axis.maximum_scale=spec['axis'][1];ch.value_axis.has_title=spec.get('style',{}).get('axis_title',True) is not False
        if ch.value_axis.has_title:text(ch.value_axis.axis_title.text_frame,spec['context']['unit'],spec)
        if ct=='scatter':ch.category_axis.has_title=True;text(ch.category_axis.axis_title.text_frame,spec['context']['x_unit'],spec)
        if ct=='bar':
            from pptx.enum.chart import XL_AXIS_CROSSES
            ch.category_axis.reverse_order=True;ch.category_axis.crosses=XL_AXIS_CROSSES.MAXIMUM  # keep the value axis at the bottom when categories read top to bottom
        # Use neutral values for categories; reserve accent colours for declared focal items.
        palette=spec.get('style',{}).get('palette',['525252','898989','ABABAB','707070'])
        for i,s in enumerate(ch.series):
            if ct in ('bar','stacked'):s.format.fill.solid();s.format.fill.fore_color.rgb=color(palette[i%len(palette)])
            elif ct=='line':s.format.line.color.rgb=color(palette[i%len(palette)])
        if spec.get('data_labels'):
            from pptx.enum.chart import XL_LABEL_POSITION
            require(ct!='scatter','data labels are not supported for scatter')
            pl=ch.plots[0];pl.has_data_labels=True;dl=pl.data_labels;dl.show_value=True;dl.number_format=spec.get('label_number_format','General');dl.number_format_is_linked=False;font(dl.font,spec)
            dl.position={'bar':XL_LABEL_POSITION.OUTSIDE_END,'line':XL_LABEL_POSITION.ABOVE,'stacked':XL_LABEL_POSITION.CENTER}[ct]
            if ct=='line' and len(ch.series)>1:

                # middle series to the right; and report when two series come closer than 8% of the axis span at any category.
                means=[sum(sr['values'])/len(sr['values']) for sr in d['series']];order=sorted(range(len(means)),key=lambda i:means[i])
                pos={order[-1]:XL_LABEL_POSITION.ABOVE,order[0]:XL_LABEL_POSITION.BELOW}
                for i in order[1:-1]:pos[i]=XL_LABEL_POSITION.RIGHT
                for i,sr in enumerate(ch.series):
                    sdl=sr.data_labels;sdl.show_value=True;sdl.number_format=spec.get('label_number_format','General');sdl.number_format_is_linked=False;font(sdl.font,spec);sdl.position=pos[i]
                span=(spec['axis'][1]-spec['axis'][0]) or 1;close=[]
                for k in range(len(d['categories'])):
                    vs=sorted(sr['values'][k] for sr in d['series'])
                    if any((b-a_)/span<.08 for a_,b in zip(vs,vs[1:])):close.append(d['categories'][k])
                if close:report.setdefault('review',[]).append('data labels may collide where series are within 8% of the axis span (categories: '+', '.join(map(str,close))+'); label only the focal series or use a table')
        if spec.get('style',{}).get('hide_value_axis') and spec.get('data_labels'):
            ch.value_axis.visible=False;ch.value_axis.has_major_gridlines=False  # values are printed on the bars, so the axis and grid are redundant
        hs=spec.get('style',{}).get('highlight_series')
        if hs:
            # emphasise named series in a stacked/multi-series chart; all other series stay neutral (one focus -> one accent)
            require(ct in ('stacked','line','bar') and len(ch.series)>1,'highlight_series needs a multi-series bar, line or stacked chart')
            names=[x['name'] for x in d['series']];sel=hs['names'];acc=hs.get('accents',['146D68','995400']);neu=hs.get('neutrals',['9AA3AD','C3C9D0','D9DDE1'])
            require(sel and len(sel)==len(set(sel)) and all(n in names for n in sel),'highlight_series names must be unique series names');require(len(sel)<=len(acc),'more highlighted series than accent colours')
            k=0
            for i,sr in enumerate(ch.series):
                c=acc[sel.index(names[i])] if names[i] in sel else neu[k%len(neu)]
                k+=0 if names[i] in sel else 1
                if ct=='line':sr.format.line.color.rgb=color(c)
                else:sr.format.fill.solid();sr.format.fill.fore_color.rgb=color(c)
        if ct in ('bar','stacked'):

            # leaves category labels on the zero axis, on top of negative bars. Keep the fill and move labels to the low side.
            for s_ in ch.series:s_.invert_if_negative=False
            if any(v<0 for sr in d['series'] for v in sr['values']):
                from pptx.enum.chart import XL_TICK_LABEL_POSITION
                ch.category_axis.tick_label_position=XL_TICK_LABEL_POSITION.LOW
        hl=spec.get('style',{}).get('highlight')
        if hl:

            require(ct=='bar' and len(ch.series)==1,'highlight needs a single-series bar chart')
            pts=hl['points'];acc=hl.get('accents',['146D68','995400']);require(len(pts)==len(set(pts)) and all(0<=p<len(d['categories']) for p in pts),'highlight points must be unique category indices');require(len(pts)<=len(acc),'more highlighted points than accent colours')
            for k in range(len(d['categories'])):
                f=ch.series[0].points[k].format.fill;f.solid();f.fore_color.rgb=color(acc[pts.index(k)] if k in pts else hl.get('neutral','9AA3AD'))
            for dpt in ch.series[0]._element.xpath('./c:dPt'):
                if not dpt.xpath('./c:invertIfNegative'):
                    e=OxmlElement('c:invertIfNegative');e.set('val','0');dpt.xpath('./c:idx')[0].addnext(e)

        # Apply the project language to untagged chart labels.
        for _el in ch._chartSpace.iter('{http://schemas.openxmlformats.org/drawingml/2006/main}defRPr','{http://schemas.openxmlformats.org/drawingml/2006/main}rPr'):
            if _el.get('lang') is None and os.environ.get('PERSONAL_DESIGN_LOCALE'):
                _el.set('lang', os.environ['PERSONAL_DESIGN_LOCALE'])
        return report
    if kind=='table':
        cols=d['columns'];rows=d['rows'];require(h/(len(rows)+1)*72>=spec['font_pt']*1.25,'row too short; expand or split')
        t=slide.shapes.add_table(len(rows)+1,len(cols),*(Inches(v) for v in rect)).table

        plain=spec.get('style',{}).get('table_variant','plain')=='plain';t.horz_banding=False
        def rule(cell,rgb,w):
            from lxml import etree as E
            A='http://schemas.openxmlformats.org/drawingml/2006/main';tcPr=cell._tc.get_or_add_tcPr()
            for tag in ('lnL','lnR','lnT','lnB'):
                for old in tcPr.findall('{%s}%s'%(A,tag)):tcPr.remove(old)
            ins=0
            for tag,has in (('lnL',False),('lnR',False),('lnT',False),('lnB',True)):
                ln=E.Element('{%s}%s'%(A,tag),w=str(w if has else 0));
                if has:sf=E.SubElement(ln,'{%s}solidFill'%A);E.SubElement(sf,'{%s}srgbClr'%A,val=rgb)
                else:E.SubElement(ln,'{%s}noFill'%A)
                tcPr.insert(ins,ln);ins+=1
        weights=spec['weights'];
        for c,weight in zip(t.columns,weights):c.width=Inches(w*weight/sum(weights))
        for i,row in enumerate([cols]+rows):
            for j,v in enumerate(row):
                cell=t.cell(i,j);cell.vertical_anchor=MSO_ANCHOR.MIDDLE
                if plain:
                    cell.fill.background();rule(cell,spec.get('style',{}).get('rule_header','6B7785') if i==0 else spec.get('style',{}).get('rule_body','C9CFD6'),15875 if i==0 else 9525)
                else:cell.fill.solid();cell.fill.fore_color.rgb=color(spec.get('style',{}).get('table_header','E8EEF3') if i==0 else spec.get('style',{}).get('table_body','FFFFFF'))
                text(cell.text_frame,v,spec,PP_ALIGN.RIGHT if spec['alignments'][j]=='right' else PP_ALIGN.LEFT,i==0)
        return report
    pos={k:[x+a*w,y+b*h,c*w,e*h] for k,(a,b,c,e) in spec['positions'].items()}
    def edgepoints(a,b):
        ax,ay,aw,ah=a;bx,by,bw,bh=b;ac=(ax+aw/2,ay+ah/2);bc=(bx+bw/2,by+bh/2);dx=bc[0]-ac[0];dy=bc[1]-ac[1]
        if not dx and not dy:return ac[0],ac[1],bc[0],bc[1]
        def t(w,h):return min(w/2/abs(dx) if dx else math.inf,h/2/abs(dy) if dy else math.inf)
        u,v=t(aw,ah),t(bw,bh);return ac[0]+dx*u,ac[1]+dy*u,bc[0]-dx*v,bc[1]-dy*v
    # rectangle connection sites (python-pptx / OOXML: 0 top, 1 left, 2 bottom, 3 right); connectors are glued to them
    # (stCxn/endCxn) so that moving a node in PowerPoint moves the line with it.
    def site_xy(r,i):
        rx,ry,rw,rh=r;return {0:(rx+rw/2,ry),1:(rx,ry+rh/2),2:(rx+rw/2,ry+rh),3:(rx+rw,ry+rh/2)}[i]
    def sites(a,b):
        dx=(b[0]+b[2]/2)-(a[0]+a[2]/2);dy=(b[1]+b[3]/2)-(a[1]+a[3]/2)
        if abs(dx)>=abs(dy):return (3,1) if dx>=0 else (1,3)
        return (2,0) if dy>=0 else (0,2)
    pairs={e['id']:sites(pos[e['from']],pos[e['to']]) for e in d['edges'] if 'to' in e}
    coords={i:site_xy(pos[e['from']],pairs[i][0])+site_xy(pos[e['to']],pairs[i][1]) for e in d['edges'] if 'to' in e for i in [e['id']]}
    glue=[]
    for e in d['edges']:
        if 'to_edge' in e:
            ta,tb,tc,tf_=coords[e['to_edge']];mid=[(ta+tc)/2,(tb+tf_)/2,0,0];si=sites(pos[e['from']],mid)[0];sx,sy=site_xy(pos[e['from']],si);a,b,c,f=sx,sy,mid[0],mid[1];glue.append((e,si,None))
        else:
            a,b,c,f=coords[e['id']];glue.append((e,pairs[e['id']][0],pairs[e['id']][1]))

        # connector (horizontal, vertical, horizontal); aligned nodes and top/bottom sites stay straight.
        _horiz=glue[-1][1] in (1,3) and (glue[-1][2] in (1,3) if glue[-1][2] is not None else False)
        kind_=MSO_CONNECTOR.ELBOW if (_horiz and abs(b-f)>0.02) else MSO_CONNECTOR.STRAIGHT
        sh=slide.shapes.add_connector(kind_,*(Inches(v) for v in (a,b,c,f)));sh.line.color.rgb=color(spec.get('style',{}).get('accent','244E78'));sh.line.width=Pt(DIAGRAM_LINE_PT);no_effect(sh)
        glue[-1]=glue[-1]+(sh,)
        if e['directed']:
            ln=sh._element.spPr.get_or_add_ln();tail=OxmlElement('a:tailEnd');tail.set('type','triangle');ln.append(tail)
        # Label location explicitly specified to avoid guessing and obscuring edges.
        if str(e.get('label','')).strip():q=spec['edge_labels'][e['id']];box(slide,[x+q[0]*w,y+q[1]*h,q[2]*w,q[3]*h],e['label'],spec)
    nodes={n['id']:box(slide,pos[n['id']],n['label'],spec,True) for n in d['nodes']}
    for e,si,ti,cx in glue:
        cx.begin_connect(nodes[e['from']],si)
        if ti is not None:cx.end_connect(nodes[e['to']],ti)
    return report
