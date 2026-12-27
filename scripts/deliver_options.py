"""Everything the first delivery needs: the option samples and the reply text to paste.

    python scripts/deliver_options.py 簡報.pptx --current PALETTE_ID \\
        --used "扁平插畫的坐姿人物、曬衣繩與工具" \\
        --pick cocoa=像洗舊的布料，適合手作主題 --pick indigo=... --pick plum=... \\
        --asset "縫紉:58:攜帶物品頁" ... (5-8 of them, name:catalogue page:where it would go)

Writes 簡報-選項.pptx beside the deck (palette preview, finishes and palettes, ready-made assets) and prints the
reply block. --no-assets is for formal decks without illustration: only the palette preview is written.
--hand says the delivered deck is already hand-drawn.
"""
import argparse, pathlib
from asset_library import catalogue
from style_options import build, palettes


def parse(picks, assets, current, no_assets):
    colours = palettes()
    chosen = []
    for item in picks:
        key, _, reason = item.partition('=')
        if not reason.strip():
            raise ValueError(f'--pick {item!r}: write it as ID=理由')
        chosen.append((key.strip(), reason.strip()))
    if not 3 <= len(chosen) <= 4:
        raise ValueError('give 3 or 4 --pick palettes')
    if no_assets:
        return colours, chosen, []
    known = set(catalogue())
    listed = []
    for item in assets:
        parts = [part.strip() for part in item.split(':', 2)]
        if len(parts) != 3 or not parts[1].isdigit() or not parts[2]:
            raise ValueError(f'--asset {item!r}: write it as 名稱:頁:放在哪')
        if (int(parts[1]), parts[0]) not in known:
            raise ValueError(f'no asset {parts[0]!r} on page {parts[1]}; see python scripts/asset_library.py list')
        listed.append(parts)
    if not 5 <= len(listed) <= 8:
        raise ValueError('give 5 to 8 --asset entries')
    return colours, chosen, listed


def deliver(deck, current, used, picks, assets=(), hand=False, no_assets=False):
    deck = pathlib.Path(deck)
    if not deck.is_file():
        raise FileNotFoundError(deck)
    colours, chosen, listed = parse(picks, assets, current, no_assets)
    out = deck.with_name(f'{deck.stem}-{"配色預覽" if no_assets else "選項"}.pptx')
    build(out, current, [key for key, _ in chosen], preview_only=no_assets)
    lines = [f'**目前版本：**{"手繪" if hand else "扁平"}風，配色「{colours[current]["name"]}」；{used}。', '',
             f'**推薦配色**（套色預覽在 `{out.name}` 第 1 頁）：']
    lines += [f'- **{colours[key]["name"]}**：{reason}' for key, reason in chosen]
    if not no_assets:
        lines += ['', '**可以換上的素材**（頁碼是素材庫頁次）：']
        lines += [f'- **{name}**（第 {page} 頁）：{where}' for name, page, where in listed]
        lines += ['', f'**樣本：**`{out.name}` 第 2 頁是扁平／手繪對照和全部色票，第 3 頁是可直接使用的素材。']
    question = ('要不要換配色，或是加上插畫？' if no_assets else
                f'要不要改成{"扁平" if hand else "手繪"}風、換配色，或是換素材？')
    lines += ['', question]
    return out, '\n'.join(lines)


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('deck')
    p.add_argument('--current', required=True)
    p.add_argument('--used', required=True, help='one phrase: the figures and assets in this deck')
    p.add_argument('--pick', action='append', default=[])
    p.add_argument('--asset', action='append', default=[])
    p.add_argument('--hand', action='store_true')
    p.add_argument('--no-assets', action='store_true')
    a = p.parse_args()
    out, reply = deliver(a.deck, a.current, a.used, a.pick, a.asset, a.hand, a.no_assets)
    print(f'已寫入 {out}\n以下整段原樣放進回覆，問句留在最後一行：\n---\n{reply}\n---')
