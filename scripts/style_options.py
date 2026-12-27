"""Two sample pages to show after a first draft: finishes and colours, then ready-made assets.

    python scripts/style_options.py NEW.pptx [--current PALETTE_ID] [--recommend ID,ID,ID] [--preview-only]

With --recommend, a palette preview page comes first: the current palette and the 3-4 recommended ones, applied
to the same figures and named (--preview-only writes just that page).
Then: the same figures flat and hand-drawn, and every palette. Page 2: a selection of library assets by name.
"""
import argparse, pathlib
from asset_library import place
from flat_curves import CurveDeck
import json

PICKS = [    # name, catalogue page, height, label
    ('講者', 16, 250, '簡報講解'), ('翻閱書本', 21, 240, '閱讀'), ('服務人員', 17, 200, '櫃台服務'), ('舉手的學生', 19, 190, '課堂'),
    ('長者1', 32, 240, '長者'), ('孩童2', 32, 180, '孩童'), ('圓潤', 37, 240, '身形'), ('步行', 30, 240, '步行'),
    ('筆記型電腦', 22, 90, '電腦'), ('直立書本', 39, 90, '書本'), ('行事曆', 41, 90, '行事曆'), ('果樹', 46, 120, '植物'),
    ('小屋', 47, 110, '建築'), ('書籍攤', 48, 120, '攤位'), ('咖啡杯', 44, 90, '食物'), ('靈感', 59, 80, '符號'),
]


def palettes():
    config = pathlib.Path(__file__).resolve().parents[1] / 'config/design-palettes.json'
    return {p['id']: p for p in json.loads(config.read_text(encoding='utf-8'))['palettes']}


def preview(deck, colours, current, recommend):
    """Current and recommended palettes side by side, each applied to the same figures."""
    page = deck.page()
    page.title('推薦配色預覽')
    ids = [current, *recommend]
    width = 1240 / len(ids)
    for i, key in enumerate(ids):
        value, left = colours[key], 47 + i * width
        page.backdrop(left, 120, width - 16, 450, value['background'], name=f'預覽{i + 1}')
        place(page, '講者', left + width * .32, 500, 280, source_page=16, palette=key)
        place(page, '翻閱書本', left + width * .70, 500, 260, source_page=21, palette=key)
        for j, role in enumerate(('primary', 'accent', 'ink')):
            page.backdrop(left + (width - 16) / 2 - 60 + j * 42, 525, 36, 28, value[role], name=f'預覽{i + 1}-{role}')
        page.text(left, 590, width - 16, 62, value['name'], align='center', pt=20)
        if key == current:
            page.text(left, 640, width - 16, 45, '（目前）', align='center', pt=20)


def build(out, current=None, recommend=(), preview_only=False):
    out = pathlib.Path(out)
    if out.exists():
        raise FileExistsError(f'{out} exists; choose a new file name')
    colours = palettes()
    current = current or 'pine'
    if current not in colours:
        raise ValueError(f'unknown palette {current!r}; available: {", ".join(colours)}')
    recommend = list(recommend)
    if recommend:
        unknown = [key for key in recommend if key not in colours]
        if unknown:
            raise ValueError(f'unknown palette {", ".join(unknown)}; available: {", ".join(colours)}')
        if not 3 <= len(set(recommend)) == len(recommend) <= 4 or current in recommend:
            raise ValueError('recommend 3 or 4 different palettes, not including the current one')
    elif preview_only:
        raise ValueError('--preview-only needs --recommend')
    deck = CurveDeck(palette=current)
    if recommend:
        preview(deck, colours, current, recommend)
    if preview_only:
        deck.save(str(out))
        return out

    page = deck.page()
    page.title('插圖畫風與配色選擇')
    for left, style, label in ((0, '扁平', 'A 扁平風'), (667, '手繪', 'B 手繪風')):
        page.text(left + 60, 100, 540, 45, label, align='center')
        place(page, '講者', left + 230, 440, 280, style=style, source_page=16)
        place(page, '圓潤', left + 420, 440, 270, style=style, source_page=37)
        place(page, '盆栽', left + 550, 440, 110, style=style, source_page=22)
    for i, (key, value) in enumerate(colours.items()):
        x, y = 45 + i % 4 * 318, 470 + i // 4 * 68
        for j, role in enumerate(('background', 'primary', 'accent', 'ink')):
            page.backdrop(x + j * 18, y + 8, 16, 34, value[role], name=f'色票{i + 1}-{j}')
        mark = '（目前）' if key == current else ''
        name = value['name']    # in full, as the reply writes it; a long one breaks at its last dot
        if len(name + mark) > 7 and '・' in name:
            head, _, tail = name.rpartition('・')
            name = f'{head}・\n{tail}'
        page.text(x + 74, y, 244, 66, f'{i + 1} {name}{mark}', pt=20)

    page = deck.page()
    page.title('可直接使用的素材（扁平、手繪都有）')
    for i, (name, source, height, label) in enumerate(PICKS):
        x, bottom = 115 + i % 8 * 158, 390 if i < 8 else 620
        place(page, name, x, bottom, height, source_page=source)
        page.text(x - 75, bottom + 12, 150, 45, label, align='center')
    deck.save(str(out))
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('out')
    p.add_argument('--current')
    p.add_argument('--recommend', default='', help='3-4 palette ids, comma separated')
    p.add_argument('--preview-only', action='store_true')
    a = p.parse_args()
    build(a.out, a.current, [key for key in a.recommend.split(',') if key], a.preview_only)
    print(a.out)
