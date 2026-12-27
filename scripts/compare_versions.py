#!/usr/bin/env python3
"""Page-by-page text and number differences between two versions of a deck. Read-only.

    python scripts/compare_versions.py A.pptx B.pptx
Layout, line breaks and the way text is split into boxes are ignored; speaker notes are not compared.
Exit 0 = same, 3 = differences to look at.
"""
import argparse, json, re, sys, unicodedata
from collections import Counter
from difflib import SequenceMatcher

from pptx import Presentation

NUMBER = re.compile(r'\d+(?:,\d{3})*(?:\.\d+)?%?')


def shape_texts(shape):
    if shape.shape_type == 6:    # group
        for child in shape.shapes:
            yield from shape_texts(child)
    elif shape.has_text_frame:
        yield from (p.text for p in shape.text_frame.paragraphs)
    elif getattr(shape, 'has_table', False):
        for cell in shape.table.iter_cells():
            if not cell.is_spanned:
                yield from cell.text.split('\n')
    elif getattr(shape, 'has_chart', False):
        for plot in shape.chart.plots:
            yield from (str(c) for c in plot.categories)
            for series in plot.series:
                yield from (f'{v:g}' for v in series.values if v is not None)


def pages(path):
    out = []
    for slide in Presentation(str(path)).slides:
        shapes = sorted(slide.shapes, key=lambda s: (s.top or 0, s.left or 0))
        lines = [t.strip() for s in shapes for t in shape_texts(s) for t in re.split('[\v\n]', t) if t.strip()]
        out.append(lines)
    return out


def plain(text):
    """Compare words, not punctuation or spacing."""
    return ''.join(c for c in unicodedata.normalize('NFKC', text) if c.isalnum())


def numbers(lines):
    return Counter(n.replace(',', '') for line in lines for n in NUMBER.findall(line))


def page_diff(a, b):
    whole_a, whole_b = plain(''.join(a)), plain(''.join(b))
    missing = lambda lines, other: [l for l in lines if plain(l) and plain(l) not in other]
    result = dict(only_in_a=missing(a, whole_b), only_in_b=missing(b, whole_a),
                  numbers_only_in_a=sorted((numbers(a) - numbers(b)).elements()),
                  numbers_only_in_b=sorted((numbers(b) - numbers(a)).elements()))
    return {k: v for k, v in result.items() if v}


def compare(path_a, path_b):
    a, b = pages(path_a), pages(path_b)
    title = lambda lines: plain(lines[0]) if lines else ''
    rows = []
    matcher = SequenceMatcher(None, [title(p) for p in a], [title(p) for p in b], autojunk=False)
    for tag, i1, i2, j1, j2 in matcher.get_opcodes():
        for k in range(max(i2 - i1, j2 - j1)):
            i = i1 + k if i1 + k < i2 else None
            j = j1 + k if j1 + k < j2 else None
            if i is None or j is None:
                rows.append(dict(page_a=None if i is None else i + 1, page_b=None if j is None else j + 1,
                                 unmatched=(a[i] if j is None else b[j])))
            elif difference := page_diff(a[i], b[j]):
                rows.append(dict(page_a=i + 1, page_b=j + 1, **difference))
    return dict(pages_a=len(a), pages_b=len(b), differences=rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    parser.add_argument('a')
    parser.add_argument('b')
    args = parser.parse_args()
    result = compare(args.a, args.b)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(3 if result['differences'] else 0)
