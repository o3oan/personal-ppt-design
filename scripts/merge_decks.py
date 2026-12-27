"""Combine a content deck with illustration pages from flat_objects.FlatDeck.

    python scripts/merge_decks.py content.pptx art.pptx NEW.pptx --order A1,C1,A2,C2,C3,A3

The illustration deck comes from flat_objects.FlatDeck or CurveDeck.
A<n> is slide n of the illustration deck, C<n> slide n of the content deck. Every slide of both decks
must be listed exactly once, so nothing is dropped. The content deck is the base (charts, tables and
notes stay as they are); illustration pages are copied in as native title text and movable pictures.
"""
import argparse, copy
from pathlib import Path

try:
    from pptx import Presentation
    from pptx.opc.constants import RELATIONSHIP_TYPE as RT
    from pptx.opc.package import Part
    from pptx.oxml.ns import qn
except ImportError as error:
    raise SystemExit(f'缺少套件（{error.name}）。先執行 python scripts/style_preflight.py --style illustrated，經使用者同意後再安裝。')

SVG_EMBED = '{http://schemas.microsoft.com/office/drawing/2016/SVG/main}svgBlip'


def _copy_slide(deck, slide, layout):
    for rel in slide.part.rels.values():
        if rel.reltype not in (RT.IMAGE, RT.SLIDE_LAYOUT):
            raise ValueError(f'illustration slide has unsupported content ({rel.reltype.rsplit("/", 1)[-1]}); '
                             'only pages from flat_objects can be merged')
    new = deck.slides.add_slide(layout)
    for placeholder in list(new.placeholders):
        placeholder._element.getparent().remove(placeholder._element)
    ids = {}
    for rid, rel in slide.part.rels.items():
        if rel.reltype == RT.IMAGE:
            source = rel.target_part
            name = deck.part.package.next_partname(f'/ppt/media/art%d.{source.partname.ext}')
            part = Part(name, source.content_type, deck.part.package, source.blob)
            ids[rid] = new.part.relate_to(part, RT.IMAGE)
    content = copy.deepcopy(slide._element.find(qn('p:cSld')))
    for element in content.iter(qn('a:blip'), SVG_EMBED):
        element.set(qn('r:embed'), ids[element.get(qn('r:embed'))])
    new._element.replace(new._element.find(qn('p:cSld')), content)


def merge(content, art, out, order):
    """Write a new PPTX; never overwrites. Returns the slide count."""
    out = Path(out)
    if out.exists():
        raise FileExistsError(f'{out} already exists; choose a new file name')
    deck, pictures = Presentation(str(content)), Presentation(str(art))
    if (abs(deck.slide_width - pictures.slide_width) > 1000 or abs(deck.slide_height - pictures.slide_height) > 1000):
        raise ValueError('the two decks have different slide sizes; build both at 16:9 (13.333 x 7.5 in)')
    counts = {'C': len(deck.slides), 'A': len(pictures.slides)}
    order = [token.strip().upper() for token in order]
    expected = sorted(f'{kind}{n}' for kind, total in counts.items() for n in range(1, total + 1))
    if sorted(order) != expected:
        raise ValueError(f'--order must list every slide exactly once: A1-A{counts["A"]} and C1-C{counts["C"]}')
    layout = min(deck.slide_layouts, key=lambda item: len(item.placeholders))
    for slide in pictures.slides:
        _copy_slide(deck, slide, layout)
    listing = deck.slides._sldIdLst
    entries = list(listing)
    position = {f'C{n}': entries[n - 1] for n in range(1, counts['C'] + 1)}
    position.update({f'A{n}': entries[counts['C'] + n - 1] for n in range(1, counts['A'] + 1)})
    for entry in entries:
        listing.remove(entry)
    for token in order:
        listing.append(position[token])
    deck.save(str(out))
    return len(order)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('content'); parser.add_argument('art'); parser.add_argument('out')
    parser.add_argument('--order', required=True, help='e.g. A1,C1,A2,C2,C3,A3')
    args = parser.parse_args()
    try:
        print(merge(args.content, args.art, args.out, args.order.split(',')), 'slides')
    except (ValueError, FileExistsError) as error:
        raise SystemExit(str(error))
