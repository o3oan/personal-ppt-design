"""Named, editable illustrations (people, objects, scenes) in flat and hand-drawn finish.

    python asset_library.py options              # what draw() can combine
    python asset_library.py list                 # page, name
    python asset_library.py build OUT_DIR        # the sixty catalogue pages in both finishes

    from asset_library import place
    place(page, '講者', x=900, bottom=690, height=420, style='手繪')

The catalogue is a set of examples. For anything else, compose a new figure in the same drawing style:

    from asset_library import draw
    draw(page, x=400, bottom=690, height=420, pose='call', outfit='hoodie', hair='curly', style='手繪')

The drawing code is in asset_build/. The first use builds the pages once into a cache.
"""
import colorsys, copy, hashlib, json, os, pathlib, random, shutil, subprocess, sys, tempfile
from pptx import Presentation
from pptx.oxml.ns import qn

HERE = pathlib.Path(__file__).resolve().parent
STYLES = {'flat': '扁平', 'hand': '手繪', '扁平': '扁平', '手繪': '手繪'}
PX = 9144    # EMU per page pixel: the page is 1333 x 750, the same as CurveDeck
PREFIX = '插畫：'
_decks = {}

SEATED = ('talk', 'notes', 'listen')
OPTIONS = {
    'pose': ('stand', 'walk', 'wave', 'raise', 'point', 'explain', 'thumb', 'cheer', 'hips', 'think', 'cross', 'shake', 'read', 'tablet',
             'hold', 'give', 'receive', 'mail', 'call', 'coffee', 'bag') + SEATED,
    'outfit': ('knit', 'tee', 'shirt', 'blazer', 'suit', 'lab', 'apron', 'cardigan', 'stripe', 'high', 'tie', 'bow', 'vest', 'waist', 'polo',
               'double', 'tux', 'coat', 'jacket', 'mandarin', 'qipao', 'hoodie', 'sailor', 'overalls', 'dress', 'gown'),
    'lower': ('pants', 'wide', 'skirt', 'pleats', 'shorts', 'long', 'mini', 'dress', 'gown', 'qipao'),
    'hair': ('short', 'side', 'buzz', 'curly', 'bob', 'long', 'ponytail', 'bun', 'braids', 'parted', 'mei', 'long_bangs', 'wavy', 'perm'),
    'face': ('smile', 'grin', 'laugh', 'calm', 'think', 'surprise', 'worry'),
    'view': ('front', 'A', 'B', 'M'),
    'extra': ('', 'backpack', 'cap', 'beret', 'beanie', 'scarf', 'lanyard', 'cane', 'tote'),
    'age': ('adult', 'child', 'elder'),
    'tone': (0, 1, 2),
    'flip': (1, -1),
}
BODY_TYPES = {'纖瘦': .81, '標準': 1, '寬肩': 1, '圓潤': 1}

# Theme colours of the drawings (clothes and coloured objects) by family. Skin, hair, wood, paper and greys stay.
# Each family is (base colour the drawings were made with, the other shades of it).
FAMILIES = {
    'primary': ('226452', '18483B 234C45 1E4B51 245A61 155A62 39555C 5B9896 93B6A4 94B3A2 92A99C 99C5BD 98B4AD BBD0CF'
                          ' 7C9688 7B9889 8B9D92 A6BBAE ACBBB7 A0BEBE'),
    'accent': ('A54B30', '9B3A1F 953A45 95503A 763622'),
    'second': ('344E73', '354E75 375A80 2B4666 253852 1F324C 203356 16263E 232F49 1F4FB5 507780 708E98 526479'),
}


def recolouring(palette):
    """{colour in the drawings: colour for this palette}. Shades keep their lightness step from the family colour,
    and the ink and crayon grain derived from each colour follow it."""
    from asset_build.handline import darker, lighter
    config = json.loads((HERE.parent / 'config/design-palettes.json').read_text(encoding='utf-8'))
    colours = {p['id']: p for p in config['palettes']}
    if palette not in colours:
        raise ValueError(f'unknown palette {palette!r}; available: {", ".join(colours)}')
    chosen = colours[palette]
    mix = ''.join(f'{(int(chosen["primary"][i:i+2], 16) + int(chosen["ink"][i:i+2], 16)) // 2:02X}' for i in (0, 2, 4))
    targets = {'primary': chosen['primary'], 'accent': chosen['accent'], 'second': mix}

    def hls(value):
        return colorsys.rgb_to_hls(*(int(value[i:i+2], 16) / 255 for i in (0, 2, 4)))

    table, derived = {}, {}
    for family, (base, shades) in FAMILIES.items():
        hue, light, saturation = hls(targets[family].upper())
        for source in [base, *shades.split()]:
            level = min(.93, max(.08, light + hls(source)[1] - hls(base)[1]))
            new = ''.join('%02X' % round(v * 255) for v in colorsys.hls_to_rgb(hue, level, saturation))
            table[source] = new
            derived[darker(source)], derived[lighter(source)] = darker(new), lighter(new)
    return {**derived, **table}    # a drawn colour wins over another colour's ink or grain


def _key():
    files = sorted(HERE.glob('asset_build/*.py')) + sorted(HERE.glob('flat_*.py')) + [HERE / 'font_manager.py']
    return hashlib.sha256(b''.join(f.read_bytes() for f in files)).hexdigest()[:16]


def build(out_dir):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    run = subprocess.run([sys.executable, str(HERE / 'asset_build/build.py'), str(out_dir)], env=env, capture_output=True, text=True)
    if run.returncode:
        raise RuntimeError('asset library build failed:\n' + run.stderr[-2000:])


def cache():
    root = pathlib.Path(os.environ.get('PERSONAL_PPT_CACHE') or pathlib.Path.home() / '.cache/personal-ppt-design')
    target = root / f'assets-{_key()}'
    if not target.is_dir():
        root.mkdir(parents=True, exist_ok=True)
        temp = pathlib.Path(tempfile.mkdtemp(dir=root))
        build(temp)
        try:
            temp.rename(target)
        except OSError:    # another process finished first
            shutil.rmtree(temp)
    return target


def _pages(style):
    """(page number, slide) for all sixty catalogue pages."""
    if style not in _decks:
        folder = cache() / ('扁平版' if style == '扁平' else '')
        _decks[style] = [s for part in ('01-35', '36-60') for s in Presentation(folder / f'{style}素材庫-{part}.pptx').slides]
    return enumerate(_decks[style], 1)


def hand_finish(source, out):
    """Give every drawn group in a saved deck the hand-drawn line; do this before placing hand-drawn assets."""
    from asset_build import handline
    if pathlib.Path(out).exists():
        raise FileExistsError(f'{out} exists; choose a new file name')
    handline.apply(str(source), str(out), tidy=True)


def catalogue():
    return [(n, s.name.removeprefix(PREFIX)) for n, slide in _pages('扁平') for s in slide.shapes if s.name.startswith(PREFIX)]


def _put(page, element, x, bottom, height, palette):
    """Scale a drawn group to `height`, give it the palette and add it to the page."""
    slide = getattr(page, 'slide', page)
    xfrm = element.find(qn('p:grpSpPr')).find(qn('a:xfrm'))
    off, ext = xfrm.find(qn('a:off')), xfrm.find(qn('a:ext'))
    k = height * PX / int(ext.get('cy'))
    width = int(int(ext.get('cx')) * k)
    off.set('x', str(int(x * PX - width / 2))); off.set('y', str(int((bottom - height) * PX)))
    ext.set('cx', str(width)); ext.set('cy', str(int(height * PX)))
    for line in element.iter(qn('a:ln')):    # outlines scale with the drawing
        if line.get('w'):
            line.set('w', str(int(int(line.get('w')) * k)))
    deck = getattr(page, 'deck', None)
    palette = palette or getattr(deck, 'palette', None)
    if palette and palette != 'original':
        table = recolouring(palette)
        for colour in element.iter(qn('a:srgbClr')):
            colour.set('val', table.get(colour.get('val').upper(), colour.get('val')))
    used = max((int(e.get('id')) for e in slide._element.iter(qn('p:cNvPr'))), default=1)
    for number, e in enumerate(element.iter(qn('p:cNvPr')), used + 1):
        e.set('id', str(number))
    slide.shapes._spTree.append(element)
    return slide.shapes[-1]


def draw(page, x, bottom, height, name='人物', style='flat', palette=None, body=None, seat=True, top=None, **options):
    """Compose a new figure in the library's drawing style. Same coordinates and colours as place().

    options: see OPTIONS (pose, outfit, lower, hair, face, view, extra, age, tone, flip), plus leg= (longer or shorter legs).
    top: clothing colour as RRGGBB; left out, it follows the palette. body: one of BODY_TYPES, standing poses only.
    seat=False leaves out the chair under a seated pose.
    """
    if style not in STYLES:
        raise ValueError(f'style must be one of {sorted(STYLES)}')
    for key, value in options.items():
        if key == 'leg':
            continue
        if key not in OPTIONS or value not in OPTIONS[key]:
            raise ValueError(f'{key}={value!r} is not available; choose from {OPTIONS.get(key, sorted(OPTIONS))}')
    pose = options.get('pose', 'stand')
    if body is not None and (body not in BODY_TYPES or pose in SEATED):
        raise ValueError(f'body must be one of {sorted(BODY_TYPES)} and needs a standing pose')
    sys.path.insert(0, str(HERE / 'asset_build'))
    try:
        import all_assets, handline
        from bodies import BODIES, LIMBS, reshape
        from flat_curves import CurveDeck
    finally:
        sys.path.pop(0)
    deck = getattr(page, 'deck', None)
    fonts = dict(title_font=deck.title_font, body_font=deck.body_font) if deck else {}
    scratch = CurveDeck(palette='pine', **fonts)
    sheet = scratch.page()
    figure = sheet.object(name)
    # the size the library draws at, which the body shapes and the hand-drawn line are made for
    cx, base, size = 660, 619, 1.28
    if pose in SEATED and seat:
        holder = type('Holder', (), {'object': lambda self, _: figure})()
        all_assets.chair(holder, cx, base, size, options.get('flip', 1))
    if top is not None:
        options['top'] = top.upper()
    all_assets.figure(figure, cx, base, size, **options)
    if body is not None:
        k = BODY_TYPES[body]
        for part in figure.group.shapes:
            middle = (part.left + part.width / 2) / PX
            factor = k if part.top / PX > 237 else 1 + (k - 1) * .24
            part.left = int((cx + (middle - cx) * factor) * PX - part.width * factor / 2)
            part.width = int(part.width * factor)
        figure.group._element.recalculate_extents()
        if body in BODIES:
            reshape(figure.group, BODIES[body], LIMBS.get(body))
    if STYLES[style] == '手繪':
        handline.finish_group(figure.group._element, random.Random(5))
    handline.compact(list(scratch.presentation.slides[0]._element.iter(qn('a:path'))))
    element = copy.deepcopy(figure.group._element)
    return _put(page, element, x, bottom, height, palette)


def place(page, name, x, bottom, height, style='flat', source_page=None, nth=0, palette=None):
    """Copy one asset onto `page` (a CurveDeck/FlatDeck page or a python-pptx slide).

    x is the horizontal centre and bottom the lowest edge, in page pixels. The same name can be on several
    catalogue pages (several views or outfits): choose with source_page, or nth among the matches.
    Clothes and coloured objects follow `palette`, by default the deck's own; palette='original' keeps the drawing.
    """
    if style not in STYLES:
        raise ValueError(f'style must be one of {sorted(STYLES)}')
    found = [s for n, slide in _pages(STYLES[style]) if source_page in (None, n)
             for s in slide.shapes if s.name == PREFIX + name]
    if not 0 <= nth < len(found):
        raise KeyError(f'no asset {name!r} (source_page={source_page}, nth={nth}); see catalogue()')
    slide = getattr(page, 'slide', page)
    return _put(page, copy.deepcopy(found[nth]._element), x, bottom, height, palette)


if __name__ == '__main__':
    if sys.argv[1:] == ['options']:
        for key, values in OPTIONS.items():
            print(f'{key}: {", ".join(map(str, values))}')
        print('body:', ', '.join(BODY_TYPES))
    elif sys.argv[1:] == ['list']:
        for number, name in catalogue():
            print(number, name)
    elif len(sys.argv) == 3 and sys.argv[1] == 'build':
        build(sys.argv[2])
    else:
        sys.exit(__doc__)
