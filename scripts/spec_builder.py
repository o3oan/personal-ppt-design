#!/usr/bin/env python3
"""Deck-spec authoring helper. Removes JSON boilerplate for the deck-1 compiler; adds no design rules.

It writes the source snapshots, hashes every file into the manifest, and emits deck-spec.json. Typical use:

    from spec_builder import Deck
    d=Deck('new-project-dir','GenSenRounded2 TW')          # directory must not exist
    d.source('s1',{'categories':[...],'series':[...]},{'unit':..,'population':..,'period':..,'denominator':..})
    d.chart('c1','s1','bar',[0,25])
    d.page('p1',[d.T('p1','title','標題',[0,0,12.3,.9],28,'title'),
                 d.V('chart1','chart','c1',[0,1.2,12.3,5])])
    spec_path=d.write()      # then: python scripts/workflow.py build deck-spec.json --root project-dir --outdir build-dir

Text height: the compiler anchors text vertically centred, so content-fitted boxes keep top alignment predictable; `Tf`
sizes a box with a heuristic (`est_h`). The heuristic is conservative and is only an estimate: prefer
typography_engine.measure_wrapped with the real font file, or set style valign='top' and give generous boxes.
"""
from presentation_defaults import ACTIVE
import json, hashlib, math
import re
INK = '171717'      # body text
NOTE = '2B2B2B'     # notes and sources: dark text on light pages (V-26: no light text on a light page; contrast >= 7:1)
MIN_TEXT_CONTRAST = 7.0
ASSET_ROLES = ('evidence', 'explanation', 'metaphor', 'context', 'artistic')
DIAGRAM_RELATIONSHIPS = ('process', 'hierarchy', 'network', 'research-model')
EDGE_RELATIONS = ('flow', 'optional', 'association', 'hypothesis', 'hierarchy', 'dependency')
CHART_TYPES = ('bar', 'line', 'stacked', 'scatter')
from pathlib import Path

def palettes():
    """The preset palettes from config/design-palettes.json."""
    import json
    return json.loads((Path(__file__).resolve().parents[1] / 'config' / 'design-palettes.json').read_text(encoding='utf-8'))['palettes']

def accent_is_focus(pal):
    """True when the palette's accent is meant for focus (chart highlight, key shape). Palettes whose color_roles describe the accent as a secondary/pale
    colour (次要圖形, 淺色底) keep it for fills only and use `primary` as the focus colour."""
    return not any('次要' in role or '淺色底' in role for col, role in pal.get('color_roles', {}).items() if col.upper() == pal['accent'].upper())

def _contrast(a, b):
    def lum(h):
        c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        c = [x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4 for x in c]
        return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)

def _mix(a, b, t):
    """Colour a moved t of the way towards b."""
    return ''.join(f'{round(int(a[i:i+2], 16) * (1 - t) + int(b[i:i+2], 16) * t):02X}' for i in (0, 2, 4))

def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()

class Deck:
    def __init__(s, root, font, canvas=(13.333, 7.5), margins=.5, accent=None, min_contrast=MIN_TEXT_CONTRAST, palette=None, locale=None):
        s.locale = locale  # language tag written into the spec, e.g. 'zh-TW'
        s.primary = None
        s.palette = None
        s.ink, s.note, s.bg, s.dark_bg, s.dark_bar, s.dark_ink = INK, NOTE, 'F6F3EC', '16283A', '2DD4BF', 'FFFFFF'
        s.min_contrast = min_contrast  # 0 turns the text-contrast check off
        s.accent = accent  # one project accent colour (hex, no #); charts, diagrams and templates use it when set
        if palette: s.use_palette(palette, accent is None)
        s.root = Path(root); s.root.mkdir(parents=True, exist_ok=False); s.font = font; s.canvas = list(canvas); s.margins = margins
        s.sources = []; s.info = []; s.pages = []; s.assets = []; s.placements = []; s.briefs = []; s.custom = []
        s.notes = {}; s.styles = {}; s.bgs = {}; s.manifest = []
    def use_palette(s, palette_id, set_accent=True):
        """Take colours from config/design-palettes.json (V-25). Page background and ink come straight from the palette; `primary` colours structure
        (diagram lines, key numbers, marker bars). The focus colour for charts is `accent` unless the palette marks it as a secondary/pale colour (see accent_is_focus),
        otherwise `primary` (some palettes keep a pale accent for fills only: it is never used for text). Cover and Q&A pages use `dark_background`
        when the palette has one, else `ink`; their marker bar takes the first of primary/accent/line that is visible on that colour."""
        pal = next((p for p in palettes() if p['id'] == palette_id), None)
        if pal is None: raise ValueError(f"unknown palette {palette_id!r}; available: {', '.join(p['id'] for p in palettes())} (run `python scripts/workflow.py palettes` to list them)")
        s.palette = pal; s.primary = pal['primary']; s.ink = s.note = pal['ink']; s.bg = pal['background']; s.title_ink = pal.get('title', pal['ink'])
        s.dark_bg = pal.get('dark_background', pal['ink']); s.dark_ink = pal.get('dark_ink', 'FFFFFF')
        s.dark_bar = next((c for c in (pal.get('dark_primary'), pal['primary'], pal['accent'], pal['line'], 'FFFFFF') if c and _contrast(c, s.dark_bg) >= 3), 'FFFFFF')
        if set_accent: s.accent = pal['accent'] if accent_is_focus(pal) else pal['primary']
    def _theme(s, kind, style):
        """Give a chart, table or diagram the palette's colours; anything set by the caller wins."""
        if not s.palette: return style
        p = s.palette; style = dict(style or {}); style.setdefault('text_color', s.ink)
        greys = [p['muted'], _mix(p['muted'], p['background'], .3), p['line'], _mix(p['muted'], p['background'], .55)]
        if kind == 'chart':
            style.setdefault('palette', greys)
            if 'highlight_series' in style:
                style['highlight_series'] = dict(dict(accents=[s.accent, p['muted']], neutrals=[p['line'], greys[3]]), **style['highlight_series'])
        elif kind == 'table':
            style.setdefault('rule_header', p['muted']); style.setdefault('rule_body', p['line'])
        else:
            style.setdefault('accent', s.primary or s.accent); style.setdefault('node_fill', p['surface'])
        return style
    def add_file(s, name, data=None):
        """Register a file in the manifest (write `data` first if given). Assets are registered automatically by `asset`."""
        p = (s.root / name).resolve()
        if not p.is_relative_to(s.root.resolve()) or p == s.root.resolve() or Path(name).is_absolute(): raise ValueError("unsafe manifest path")
        p.parent.mkdir(parents=True, exist_ok=True)
        if data is not None: p.write_bytes(data if isinstance(data, bytes) else data.encode())
        s.manifest = [m for m in s.manifest if m['file'] != name]; s.manifest.append(dict(file=name, sha256=sha(p)))
    def source(s, id, data, context):
        if not re.fullmatch(r'[A-Za-z0-9_.-]+', id) or id.startswith('.'): raise ValueError(f'source id {id!r}: use letters, digits, _ - . only (it becomes a file name inside the spec folder)')
        d = dict(id=id, data=data, context=context); name = id + '.json'
        s.add_file(name, json.dumps(d, ensure_ascii=False, indent=2)); d['file'] = name; s.sources.append(d)
    def _src(s, source_id):
        src = next((x for x in s.sources if x['id'] == source_id), None)
        if src is None: raise KeyError('unknown source '+source_id)
        return src
    def chart(s, id, source_id, chart_type, axis, pt=ACTIVE["body_pt"], rel=None, style=None, highlight=None, labels=False, light=False, **kw):
        """`highlight=[category index, ...]` on a single-series bar chart colours those bars with the Deck accent and keeps the rest neutral. `light=True` (no highlight) draws the single series in that same light grey so charts with and without a focus match."""
        if chart_type not in CHART_TYPES: raise ValueError(f'chart_type {chart_type!r}; allowed: {CHART_TYPES}')
        src = s._src(source_id)
        if chart_type == 'stacked' and not (src['context'].get('exclusive') is True and src['context'].get('common_denominator') is True): raise ValueError('stacked chart: the source context must declare exclusive: true and common_denominator: true; omit context.total for absolute stacks whose category totals differ')
        if any(v < 0 for sr in src['data'].get('series', []) for v in sr.get('values', [])) and chart_type in ('bar', 'stacked'): print('s.note: negative bar values - the local LibreOffice render may draw them as positive; verify in the target Office app (see references/information-design.md).')
        rel = rel or {'bar': 'comparison', 'line': 'trend', 'stacked': 'part-to-whole', 'scatter': 'association'}[chart_type]
        if labels:  # print values on the marks and drop the redundant axis title, axis and gridlines
            kw['data_labels'] = True; kw.setdefault('label_number_format', '#,##0'); style = dict(style or {}, axis_title=False, hide_value_axis=True)
        if light and highlight is None: style = dict(style or {}, palette=[s.palette['line'] if s.palette else 'B9C0C7'])  # same light grey as the non-focus bars of a highlighted chart
        if highlight is not None:
            if not s.accent: raise ValueError('chart highlight needs Deck(..., accent="RRGGBB")')
            style = dict(style or {}, highlight=dict(points=list(highlight), accents=[s.accent], neutral=s.palette['line'] if s.palette else 'B9C0C7'))
        d = dict(id=id, kind='chart', source_id=source_id, context=src['context'], data=src['data'], relationship=rel, chart_type=chart_type, axis=axis, font=s.font, font_pt=pt, **kw)
        style = s._theme('chart', style)
        if style: d['style'] = style
        s.info.append(d)
    @staticmethod
    def auto_weights(data, pt=ACTIVE["body_pt"], min_w=1.0, max_w=6.0):
        """Column weights from the longest cell in each column (CJK = 1 em, other = 0.56 em), so short labels do not wrap to an orphan character."""
        u = lambda t: sum(1.0 if ord(c) > 0x2e80 or c in '，。、；：？！（）「」％' else 0.56 for c in str(t))
        rows = [data['columns']] + data['rows']
        return [min(max_w, max(min_w, max(u(r[j]) for r in rows) * pt / 72 + 0.3)) for j in range(len(data['columns']))]
    def table(s, id, source_id, weights=None, aligns=None, pt=ACTIVE["body_pt"], style=None):
        src = s._src(source_id)
        if weights is None: weights = s.auto_weights(src['data'], pt)
        if aligns is None: aligns = ['left'] * len(src['data']['columns'])
        d = dict(id=id, kind='table', source_id=source_id, context=src['context'], data=src['data'], relationship='comparison', weights=weights, alignments=aligns, font=s.font, font_pt=pt)
        style = s._theme('table', style)
        if style: d['style'] = style
        s.info.append(d)
    def diagram(s, id, source_id, relationship, positions, edge_labels=None, pt=ACTIVE["body_pt"], style=None):
        if relationship not in DIAGRAM_RELATIONSHIPS: raise ValueError(f'relationship {relationship!r}; allowed: {DIAGRAM_RELATIONSHIPS}')
        src = s._src(source_id)
        for e in src['data'].get('edges', []):
            if e.get('relation') not in EDGE_RELATIONS: raise ValueError(f"edge relation {e.get('relation')!r}; allowed: {EDGE_RELATIONS}")
        edge_labels = edge_labels or {}
        if s.palette: style = s._theme('diagram', style)
        elif style is None and s.accent: style = dict(accent=s.primary or s.accent, node_fill='FFFFFF')
        d = dict(id=id, kind='diagram', source_id=source_id, context=src['context'], data=src['data'], relationship=relationship, positions=positions, edge_labels=edge_labels, font=s.font, font_pt=pt)
        if style: d['style'] = style
        s.info.append(d)
    def page(s, id, objs, bg=None, notes=None, regions=None, overlaps=None):
        """`overlaps=[(id_a, id_b, reason), ...]` declares objects that overlap on purpose (e.g. a picture on its panel)."""
        pg = dict(version='page-1', page_id=id, canvas=s.canvas, margins=[s.margins]*4, regions=regions or [], objects=objs)
        if overlaps: pg['intentional_overlaps'] = [dict(ids=[a, b], reason=r) for a, b, r in overlaps]
        s.pages.append(pg)
        if bg: s.bgs[id] = bg
        if notes: s.notes[id] = notes
    def T(s, pid, oid, txt, rect, pt=ACTIVE["body_pt"], role='body', color=None, bold=False, align='left', font=None, valign=None):
        if s.palette and role == 'title' and color in (None, s.ink): color = s.title_ink    # light pages only: dark pages pass dark_ink
        st = {'text_color': color or (s.ink if s.palette else '1B2A3A')}
        if bold: st['bold'] = True
        if align != 'left': st['align'] = align
        if font: st['font'] = font
        if valign: st['valign'] = valign
        s.styles[f'{pid}/{oid}'] = st
        return dict(id=oid, kind='text', role=role, region='safe', rect=rect, text=txt, font_pt=pt)
    @staticmethod
    def est_h(txt, w, pt):
        """Heuristic height (inches) of wrapped CJK-mixed text; conservative. Not a measurement."""
        em = pt / 72; units = lambda ch: 1.0 if ord(ch) > 0x2e80 or ch in '，。、；：？！（）「」％' else 0.56
        lines = 0
        for para in txt.split('\n'):
            u = sum(units(c) for c in para) * 1.06; avail = (w - 0.16) / em; lines += max(1, math.ceil(u / avail))
        return lines * pt * 1.32 / 72 + 0.14
    def Tf(s, pid, oid, txt, x, y, w, pt=ACTIVE["body_pt"], role='body', color=None, bold=False, align='left', minh=0):
        """Text box sized to its content (returns (object, height))."""
        h = max(minh, s.est_h(txt, w, pt)); return s.T(pid, oid, txt, [x, y, w, h], pt, role, color, bold, align), h
    def V(s, oid, kind, ref, rect, role='body'):
        """Place a chart/table/diagram (`kind`, `ref`=information id), an image (`ref`=asset id) or a custom shape."""
        return dict(id=oid, kind=kind, role=role, region='safe', rect=rect, payload_ref=ref)
    def asset(s, id, file, role, source, page_id, obj, inches=None, mode='contain', purpose='', origin='original', rights_basis='', rights_status='cleared', rights_reference='', poster=None, reuse=None):
        if role not in ASSET_ROLES: raise ValueError(f'asset role {role!r}; allowed: {ASSET_ROLES}')
        if not rights_basis: raise ValueError('state the rights basis; unknown rights must be resolved before delivery')
        a = dict(id=id, file=file, sha256=sha(s.root / file), origin=origin, source=source, rights=dict(status=rights_status, basis=rights_basis, reference=rights_reference or 'n/a'), role=role)
        if poster is not None: a['poster_frame'] = poster
        s.assets.append(a)
        pl = dict(page_id=page_id, object_id=obj, asset_id=id, inches=inches, mode=mode, purpose=purpose)
        if reuse: pl['reuse_reason'] = reuse
        s.placements.append(pl)
    def centered(s, width):
        """x position (in safe-region inches) that centres a block of the given width; the safe region is canvas width minus margins."""
        return round((s.canvas[0] - 2 * s.margins - width) / 2, 3)
    def rect(s, id, fill):
        s.custom.append(dict(id=id, type='rect', fill=fill))
    def _fill_inches(s):
        """Placement inches must equal the object rectangle; derive them from the page when not given."""
        for pl in s.placements:
            if pl.get('inches') is None:
                pg = next(p for p in s.pages if p['page_id'] == pl['page_id']); ob = next(o for o in pg['objects'] if o['id'] == pl['object_id'])
                pl['inches'] = list(ob['rect'][2:])
    def cover(s, pid, title, subtitle='', tag='', bg=None, bar=None, title_pt=40, light=False):
        """Cover page: marker bar, bold title, optional subtitle and tag line. Colours are explicit; text/background contrast is checked by QA.
        The default cover is dark (視覺預設 allows a dark cover). `light=True` uses the light page background and keeps the right side free,
        so a code-drawn illustration can be added after building (FlatDeck / CurveDeck .open())."""
        if light:
            bg = bg or s.bg; ink = s.ink; sub = s.ink; bar = bar or s.primary or s.accent or '0F766E'
        else:
            bg = bg or s.dark_bg; ink = sub = s.dark_ink; bar = bar or s.dark_bar
        s.rect(pid + '-bar', bar)
        tw = 6.4 if light else 11.5
        objs = [s.V(pid + '-bar', 'custom', pid + '-bar', [0, 1.55, .9, .09], role='other'), s.T(pid, 'title', title, [0, 1.8, tw, 1.9 if light else 1.6], title_pt, 'title', ink, True)]
        if subtitle: objs.append(s.T(pid, 'sub', subtitle, [0, 3.9, tw - .5, max(.9, s.est_h(subtitle, tw - .5, 28))], 28, 'body', sub))
        if tag: objs.append(s.T(pid, 'tag', tag, [0, 5.8, tw - .5, .5], 20, 'source', s.note if light else s.dark_ink))
        s.page(pid, objs, bg=bg)
    def section(s, pid, label, title, bg=None, bar=None):
        """Section divider (dark background allowed by V-26 / 視覺預設): a small label (20 pt) and the section topic (40 pt). Topic only, no findings (E-01)."""
        bg = bg or s.dark_bg; bar = bar or s.dark_bar
        s.rect(pid + '-bar', bar)
        s.page(pid, [s.V(pid + '-bar', 'custom', pid + '-bar', [0, 2.2, .9, .09], role='other'), s.T(pid, 'label', label, [0, 2.45, 11, .5], 20, 'source', s.dark_ink), s.T(pid, 'title', title, [0, 3.0, 11.5, 1.2], 40, 'title', s.dark_ink, True)], bg=bg)
    def big_numbers(s, pid, title, items, note='', bg=None, number_pt=40):
        """Key-number page: 2-4 (number, caption) pairs in equal columns. Use sparingly (V-07): only when the figures carry the argument. Numbers default to 40 pt, the cover-scale step of the 40/28/20 set; give the page a topic-label title (E-01)."""
        if not 2 <= len(items) <= 4: raise ValueError('big_numbers takes 2-4 (number, caption) pairs')
        col = round((12.333 - .4 * (len(items) - 1)) / len(items), 3); color = s.primary or s.accent or '0F766E'
        objs = [s.T(pid, 'title', title, [0, 0, 12.3, .8], 28, 'title', s.ink, True)]
        for i, (num, cap) in enumerate(items):
            x = round(i * (col + .4), 3)
            objs += [s.T(pid, f'n{i+1}', num, [x, 1.9, col, 1.0], number_pt, 'body', color, True), s.T(pid, f'c{i+1}', cap, [x, 3.0, col, .9], 20, 'body', s.ink)]
        if note: objs.append(s.T(pid, 'note', note, [0, 5.8, 12.3, .6], 20, 'source', s.note))
        s.page(pid, objs, bg=bg or s.bg)
    def visual_page(s, pid, title, kind, ref, side='', claim='', note='', bg=None, wide=False, vw=None):
        """Topic-label title (E-01) + one chart/table/diagram + optional side text + optional one-line claim at the bottom of the body (E-02) + source note.
        Without side text the visual is centred (V-18); `vw` sets its width in inches (default: full width, or 8.2 beside side text). The side text is top-aligned with the visual."""
        beside = bool(side) and not wide
        vw = vw or (8.2 if beside else 12.3)
        x = 0 if (beside or vw >= 12.3) else round((12.333 - vw) / 2, 3)
        vh = 3.8 if claim else 4.4
        objs = [s.T(pid, 'title', title, [0, 0, 12.3, .8], 28, 'title', s.ink, True), s.V('visual', kind, ref, [x, 1.3, vw, vh])]
        if beside: objs.append(s.T(pid, 'side', side, [8.7, 1.3, 3.6, vh], 20, 'body', s.ink, valign='top'))
        if claim: objs.append(s.T(pid, 'claim', claim, [0, 5.4, 12.3, .5], 20, 'body', s.ink, True))
        if note: objs.append(s.T(pid, 'note', note, [0, 5.95, 12.3, .5], 20, 'source', s.note))
        s.page(pid, objs, bg=bg or s.bg)
    def statement(s, pid, claim, support='', bg=None):
        """One large claim and an optional supporting line: a pause page between data pages."""
        s.rect(pid + '-bar', s.primary or s.accent or '0F766E')
        objs = [s.V(pid + '-bar', 'custom', pid + '-bar', [0, 1.9, .9, .09], role='other'), s.T(pid, 'claim', claim, [0, 2.2, 11.5, 1.9], 40, 'title', s.ink, True)]
        if support: objs.append(s.T(pid, 'support', support, [0, 4.3, 11, 1.2], 24, 'body', s.ink, valign='top'))
        s.page(pid, objs, bg=bg or s.bg)
    def closing(s, pid, title, items=(), dark=False, numbered=False):
        """Closing page. Next steps, conclusions and decisions are CONTENT pages: keep them light (default). Only a Q&A or thank-you page may use dark=True (視覺預設).
        Sizes stay inside the 40/28/20 set: 28 pt title (content-page title), 20 pt items. Numbering is off by default (E-03: do not count for its own sake)."""
        bg, ink, bar = (s.dark_bg, s.dark_ink, s.dark_bar) if dark else (s.bg, s.ink, s.primary or s.accent or '0F766E')
        s.rect(pid + '-bar', bar)
        objs = [s.V(pid + '-bar', 'custom', pid + '-bar', [0, 1.35, .9, .09], role='other'), s.T(pid, 'title', title, [0, 1.6, 11.5, .8], 28, 'title', ink, True)]
        if items:
            body = '\n\n'.join((f'{i+1}　{t}' if numbered else t) for i, t in enumerate(items))
            objs.append(s.T(pid, 'body', body, [0, 2.7, 11, 3.2], 20, 'body', ink, valign='top'))
        s.page(pid, objs, bg=bg)
    def contrast_problems(s):
        """Text colours whose contrast against the page background is below MIN_TEXT_CONTRAST (default text is dark ink on white)."""
        from token_engine import contrast
        out = []
        for pg in s.pages:
            bg = s.bgs.get(pg['page_id'], 'FFFFFF')
            for o in pg['objects']:
                if o['kind'] != 'text': continue
                col = s.styles.get(f"{pg['page_id']}/{o['id']}", {}).get('text_color', s.ink)
                r = contrast(col, bg)
                need = s.min_contrast if o.get('font_pt', 20) < 40 else min(s.min_contrast, 4.5)  # very large text only needs 4.5:1
                if o.get('role') == 'title' and s.palette and col == s.palette.get('title'): need = min(need, 4.5)    # the palette's own title colour
                if r < need: out.append(f"page {pg['page_id']}: text [{o['id']}] colour {col} on {bg} has contrast {r:.1f}:1 (< {need:g}:1); on a light page use a darker text colour, on a dark page a lighter one, or pass min_contrast=0")
        return out
    def check(s):
        """Run the geometry gate on every page now and raise one error that names each page, rule and object."""
        from layout_engine import compile_page
        from pptx_compiler import describe_findings
        plans = [compile_page(p) for p in s.pages]
        bad = describe_findings(plans, lambda f: f['level'] == 'FAIL' or f['rule'] in ('overlap_candidate', 'estimated_text_overflow'))
        if bad != 'no detail available': raise ValueError('layout problems before build: ' + bad)
        low = s.contrast_problems() if s.min_contrast else []
        if low: raise ValueError('low-contrast text: ' + '; '.join(low))
    def write(s):
        s.check()
        s._fill_inches()
        for a in s.assets:
            if not any(m['file'] == a['file'] for m in s.manifest): s.manifest.append(dict(file=a['file'], sha256=a['sha256']))
        spec = dict(version='deck-1', contract=dict(mode='new_deck', content_authority='approved_spec'), font=s.font, manifest=s.manifest, pages=s.pages, sources=s.sources,
                    information=s.info, assets=dict(assets=s.assets, placements=s.placements, briefs=s.briefs, review_ppi=150, similarity_review_distance=.12),
                    custom=s.custom, notes=s.notes, appearance=dict(page_backgrounds=s.bgs, text_styles=s.styles))
        if s.locale:
            spec['locale'] = s.locale
        p = s.root / 'deck-spec.json'; p.write_text(json.dumps(spec, ensure_ascii=False, indent=2)); return p
