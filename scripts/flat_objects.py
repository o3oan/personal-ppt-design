"""Flat geometric illustrations drawn as native PowerPoint shapes.

One object (a stall, a phone, a calendar, a numbered booth) is one group: it moves as a whole and each
part can be recoloured. Labels, arrows and backdrops share the page, so art can sit on content pages.
Coordinates are hundredths of an inch on a 13.333 x 7.5 in slide (1333 x 750).
To put objects beside a native chart or table, build that page with the compiler, then FlatDeck.open().
Rules: references/illustration-flat.md. Example: examples/flat_vector_deck.py. Figures come from asset_library.
"""
import json, re, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
try:
    from lxml import etree
    from pptx import Presentation
    from pptx.dml.color import RGBColor
    from pptx.enum.shapes import MSO_SHAPE
    from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
    from pptx.oxml.ns import qn
    from PIL import ImageFont
    from token_engine import contrast
except ImportError as error:
    raise SystemExit(f'缺少套件（{error.name}）。先執行 python scripts/style_preflight.py --style flat，經使用者同意後再安裝。')

PALETTES = {p['id']: p for p in json.loads((HERE.parent / 'config' / 'design-palettes.json').read_text(encoding='utf-8'))['palettes']}
_P = PALETTES['flat-brick']
WARN = '8E2A31'     # below target, overdue: does not follow the theme, so green never reads as a warning


def colours(brand=None, palette=None):
    """Style colours. `brand` (RRGGBB) replaces the accent only; the beige neutrals stay.
    Use `red` for shapes, `accent_text` for accent-coloured words and `on_accent` for words on an accent shape."""
    if brand is not None and not re.fullmatch(r'[0-9A-Fa-f]{6}', brand):
        raise ValueError(f'brand colour {brand!r} must be six hex digits without #')
    if palette is not None and palette not in PALETTES:
        raise ValueError(f'unknown palette {palette!r}; choose one of {", ".join(PALETTES)}')
    chosen = PALETTES[palette] if palette else _P
    # shapes follow the palette's primary colour; some accents are pale fills
    accent = (brand or chosen['primary']).upper()
    ink, surface, bg = chosen['ink'], chosen['surface'], chosen['background']
    if chosen is _P:
        panel = 'E6DACA'
    else:           # halfway between background and line colour
        panel = ''.join(f'{(int(bg[i:i + 2], 16) + int(chosen["line"][i:i + 2], 16)) // 2:02X}' for i in (0, 2, 4))
    return dict(bg=bg, white=surface, dark=ink, title=ink if brand else chosen.get('title', ink), red=accent, tan=chosen['line'],
                panel=panel, taupe='8A7C6E', sand='B8A384', olive='6E7454', warn=WARN,
                accent_text=accent if contrast(accent, bg) >= 4.5 else ink,
                on_accent=max((surface, ink), key=lambda c: contrast(c, accent)))
COLORS = colours()
TITLE_FONT, BODY_FONT = 'Source Han Serif TC', 'Source Han Sans TC'
UNIT = 9144          # EMU per coordinate unit
LEFT = 58            # text left edge, level with content-page titles
MIN_PT = 20
ART, BACKDROP, LINK = '插畫：', '底板：', '連線：'     # qa_engine.py recognises these name prefixes


def _style(shape, fill=None, line=None, line_width=2, dash=False):
    theme = shape._element.find(qn('p:style'))       # theme styling would add shadows and outlines
    if theme is not None:
        shape._element.remove(theme)
    if fill:
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor.from_string(fill)
    else:
        shape.fill.background()
    if line:
        shape.line.color.rgb = RGBColor.from_string(line)
        shape.line.width = int(line_width * UNIT)
        if dash:
            shape.line.dash_style = 7
    else:
        shape.line.fill.background()
    return shape


def _text(shapes, x, y, w, h, value, pt, color, font, bold, align):
    if pt < MIN_PT:
        raise ValueError(f'text {value!r} is {pt} pt; the minimum is {MIN_PT} pt')
    box = shapes.add_textbox(x * UNIT, y * UNIT, w * UNIT, h * UNIT)
    frame = box.text_frame
    frame.word_wrap = True
    frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
    frame.vertical_anchor = MSO_ANCHOR.TOP
    for index, line in enumerate(value.split('\n')):
        paragraph = frame.paragraphs[0] if index == 0 else frame.add_paragraph()
        paragraph.alignment = {'left': PP_ALIGN.LEFT, 'center': PP_ALIGN.CENTER}[align]
        run = paragraph.add_run()
        run.text = line
        run.font.size, run.font.bold, run.font.name = pt * 12700, bold, font
        run.font.color.rgb = RGBColor.from_string(color)
        properties = run._r.get_or_add_rPr()
        properties.set('lang', 'zh-TW')
        etree.SubElement(properties, qn('a:ea')).set('typeface', font)
    return box


class Obj:
    """One movable object."""
    def __init__(self, page, name, shadow=False):
        self.page = page
        self.group = page.slide.shapes.add_group_shape()
        self.group.name = ART + name
        if shadow:    # one light shadow for the whole object, always towards the lower right
            effects = etree.SubElement(self.group._element.find(qn('p:grpSpPr')), qn('a:effectLst'))
            outer = etree.SubElement(effects, qn('a:outerShdw'), blurRad='50800', dist='38100', dir='2700000', rotWithShape='0')
            colour = etree.SubElement(outer, qn('a:srgbClr'), val=page.deck.colors['dark'])
            etree.SubElement(colour, qn('a:alpha'), val='18000')

    def _shape(self, kind, x, y, w, h, fill, **style):
        return _style(self.group.shapes.add_shape(kind, x * UNIT, y * UNIT, w * UNIT, h * UNIT), fill, **style)

    def rect(self, x, y, w, h, fill=None, **style):
        return self._shape(MSO_SHAPE.RECTANGLE, x, y, w, h, fill, **style)

    def oval(self, x, y, w, h, fill=None, **style):
        return self._shape(MSO_SHAPE.OVAL, x, y, w, h, fill, **style)

    def poly(self, points, fill=None, **style):
        builder = self.group.shapes.build_freeform(points[0][0], points[0][1], scale=UNIT)
        builder.add_line_segments(points[1:], close=True)
        return _style(builder.convert_to_shape(), fill, **style)

    def text(self, x, y, w, h, value, pt=MIN_PT, color=None, bold=False, align='center', title=False):
        """Text that belongs to the object and moves with it."""
        font = self.page.deck.title_font if title else self.page.deck.body_font
        return _text(self.group.shapes, x, y, w, h, value, pt, color or self.page.deck.colors['dark'], font, bold, align)


class Page:
    def __init__(self, deck, slide=None):
        self.deck = deck
        if slide is None:
            slide = deck.presentation.slides.add_slide(deck.presentation.slide_layouts[6])
            slide.background.fill.solid()
            slide.background.fill.fore_color.rgb = RGBColor.from_string(deck.colors['bg'])
        self.slide = slide

    def object(self, name, shadow=False):
        return self.deck.object_class(self, name, shadow)

    def title(self, value, x=LEFT, y=50, w=800, pt=28):
        self.deck.check_title(value, pt, w)
        return self.text(x, y, w, 60 * len(value.split('\n')), value, pt, color=self.deck.colors.get('title'), bold=True, title=True)

    def text(self, x, y, w, h, value, pt=MIN_PT, color=None, bold=False, align='left', title=False):
        font = self.deck.title_font if title else self.deck.body_font
        return _text(self.slide.shapes, x, y, w, h, value, pt, color or self.deck.colors['dark'], font, bold, align)

    def backdrop(self, x, y, w, h, fill=None, name='區塊'):
        shape = _style(self.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, x * UNIT, y * UNIT, w * UNIT, h * UNIT), fill or self.deck.colors['panel'])
        shape.name = BACKDROP + name
        if self.slide.slide_id in self.deck.existing:    # behind the content that was already there
            tree = self.slide.shapes._spTree
            tree.remove(shape._element)
            tree.insert(2, shape._element)
        return shape

    def arrow(self, points, name='箭頭', color=None):
        builder = self.slide.shapes.build_freeform(points[0][0], points[0][1], scale=UNIT)
        builder.add_line_segments(points[1:], close=False)
        shape = _style(builder.convert_to_shape(), None, line=color or self.deck.colors['red'], line_width=3, dash=True)
        head = etree.SubElement(shape.line._get_or_add_ln(), qn('a:tailEnd'))
        for key, value in (('type', 'triangle'), ('w', 'med'), ('len', 'med')):
            head.set(key, value)
        shape.name = LINK + name
        return shape


class FlatDeck:
    object_class, page_class = Obj, Page
    default_palette = None    # only a style with its own fixed look sets this

    def __init__(self, title_font=TITLE_FONT, body_font=BODY_FONT, brand=None, palette=None):
        from font_manager import resolve
        palette = palette or self.default_palette
        if palette is None:
            raise ValueError('choose a palette for this topic (references/style-selection.md), e.g. palette="cobalt"; '
                             f'available: {", ".join(PALETTES)}')
        self.colors = colours(brand, palette)
        self.palette = palette    # ready-made assets take their colours from this
        found = {}
        for family in (title_font, body_font):
            found[family] = [face for face in resolve(family)['faces'] if 'error' not in face]
            if not found[family]:
                raise ValueError(f'font {family!r} is not installed; run scripts/style_preflight.py --style flat '
                                 'and ask the user before installing it or using another one')
        self.title_font, self.body_font = title_font, body_font
        faces = found[title_font]
        self.title_face = next((face for face in faces if {'B', 'Bold'} & set(face['style'].split(','))), faces[0])
        self.presentation = Presentation()
        self.presentation.slide_width, self.presentation.slide_height = 12192000, 6858000
        self.existing = {}    # slide_id -> content that was on an opened page before anything was added
        self.kept_charts = set()    # (slide_id, shape_id) of charts that came with an opened file

    @classmethod
    def open(cls, path, **options):
        """Open a built 16:9 deck (for example the compiler's) so objects can share a page with its charts and tables."""
        deck = cls(**options)
        deck.presentation = Presentation(str(path))
        size = deck.presentation.slide_width, deck.presentation.slide_height
        if abs(size[0] - 12192000) > 1000 or abs(size[1] - 6858000) > 1000:    # 13.333 in rounds a little differently
            raise ValueError('only 16:9 decks (13.333 x 7.5 in) are supported')
        deck.kept_charts = {(slide.slide_id, shape.shape_id) for slide, shape in deck._charts()}
        return deck

    def page_at(self, number):
        """Page `number` (from 1) of the opened deck. Its title, charts and text stay as they are."""
        if not 1 <= number <= len(self.presentation.slides):
            raise ValueError(f'the deck has no page {number}')
        slide = self.presentation.slides[number - 1]
        self.existing.setdefault(slide.slide_id, {shape.shape_id for shape in slide.shapes})
        return self.page_class(self, slide)

    def _check_clear(self):
        """Objects added to an opened page must not cover its chart, table, picture or text."""
        meet = lambda a, b: min(a.left + a.width, b.left + b.width) > max(a.left, b.left) and min(a.top + a.height, b.top + b.height) > max(a.top, b.top)
        for slide in self.presentation.slides:
            before = self.existing.get(slide.slide_id)
            if before is None:
                continue
            content = [s for s in slide.shapes if s.shape_id in before and (s.has_text_frame and s.text_frame.text.strip()
                                                                            or not s.has_text_frame and s.shape_type != 1)]
            for new in (s for s in slide.shapes if s.shape_id not in before and not s.name.startswith((BACKDROP, LINK))):
                for old in content:
                    if meet(new, old):
                        raise ValueError(f'{new.name!r} would cover {old.name!r}; move it or make that content box smaller')

    def check_title(self, value, pt, width):
        """Stop instead of letting a long title wrap in the middle of a word."""
        measure = ImageFont.truetype(self.title_face['file'], pt, index=self.title_face['index'])
        for line in value.split('\n'):
            if measure.getlength(line) > width * .72 * .97:    # width is in hundredths of an inch
                raise ValueError(f'title line too wide: {line!r}; add a line break (\\n) between words or widen it')

    def page(self):
        return self.page_class(self)

    def _charts(self):
        def walk(shapes):
            for shape in shapes:
                if shape.shape_type == 6:    # group
                    yield from walk(shape.shapes)
                elif getattr(shape, 'has_chart', False):
                    yield shape
        for slide in self.presentation.slides:
            for shape in walk(slide.shapes):
                yield slide, shape

    def _chart_fonts(self):
        """python-pptx names only the Latin face, so Chinese chart labels fall back to another font. Name all three."""
        for slide, shape in self._charts():
            if (slide.slide_id, shape.shape_id) in self.kept_charts:
                continue
            root = shape.chart._chartSpace
            if next(root.iter(qn('a:latin')), None) is None:    # no face chosen at all
                shape.chart.font.name = self.body_font
            chosen = next(root.iter(qn('a:latin'))).get('typeface')
            for props in root.iter(qn('a:defRPr'), qn('a:rPr')):
                latin = props.find(qn('a:latin'))
                if latin is None:
                    continue    # inherits from a parent that is handled here
                previous = latin
                for tag in ('a:ea', 'a:cs'):
                    face = props.find(qn(tag))
                    if face is None:
                        face = props.makeelement(qn(tag), {'typeface': latin.get('typeface') or chosen})
                        previous.addnext(face)
                    previous = face

    def save(self, out):
        """Write a new PPTX; never overwrites."""
        out = Path(out)
        if out.exists():
            raise FileExistsError(f'{out} already exists; choose a new file name')
        self._check_clear()
        self._chart_fonts()
        self.presentation.save(str(out))
        return out
