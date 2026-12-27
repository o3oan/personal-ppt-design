#!/usr/bin/env python3
"""Worked example: a 6-slide deck written with the Deck helper (synthetic demo data).

    python -B examples/quickstart_deck.py ../quickstart-project
    python -B scripts/workflow.py build ../quickstart-project/deck-spec.json --root ../quickstart-project --outdir ../quickstart-out

The project folder and the output folder must not exist yet. See references/spec-quickstart.md.
"""
import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'scripts'))
from spec_builder import Deck

FONT = 'Noto Sans CJK TC'   # any installed family; `workflow.py doctor` lists the optional fonts it can find


def build(project, font=FONT):
    # locale tags the text so PowerPoint applies Chinese line breaking; change it for other languages.
    d = Deck(project, font, palette='flat-brick', locale='zh-TW')

    # 1. Sources: freeze the data with unit, population, period and denominator.
    d.source('talks', {'categories': ['1月', '2月', '3月', '4月', '5月', '6月'], 'series': [{'name': '場次', 'values': [6, 8, 10, 12, 11, 13]}]},
             {'unit': '場次', 'population': '校園永續講座（示範資料）', 'period': '2026 年 1–6 月', 'denominator': '共 60 場，每場計一次'})
    d.source('compare', {'columns': ['指標', '2025', '2026', '增幅'], 'rows': [['講座場次', '38', '60', '+58%'], ['參與人次', '1,240', '2,310', '+86%'], ['志工人數', '22', '35', '+59%']]},
             {'unit': '場／人次／人', 'population': '校園永續講座（示範資料）', 'period': '2025 與 2026 年 1–6 月', 'denominator': '各年度 1–6 月合計'})
    d.source('flow', {'nodes': [{'id': 'a', 'label': '宣傳'}, {'id': 'b', 'label': '報名'}, {'id': 'c', 'label': '出席'}],
                      'edges': [{'id': 'e1', 'from': 'a', 'to': 'b', 'relation': 'flow', 'directed': True, 'label': '導流'},
                                {'id': 'e2', 'from': 'b', 'to': 'c', 'relation': 'flow', 'directed': True, 'label': '提醒'}]},
             {'status': '流程示意，非轉換率'})

    # 2. Visual specs. highlight=[5] colours the 6th bar with the Deck accent; the rest stay neutral.
    d.chart('c-talks', 'talks', 'bar', [0, 15], highlight=[5], labels=True)   # labels=True prints values on the bars and drops the axis
    d.table('t-compare', 'compare', aligns=['left', 'right', 'right', 'right'])
    d.diagram('g-flow', 'flow', 'process',
              positions={'a': [.02, .30, .24, .30], 'b': [.38, .30, .24, .30], 'c': [.74, .30, .24, .30]},   # fractions of the diagram box
              edge_labels={'e1': [.26, .16, .12, .13], 'e2': [.62, .16, .12, .13]})

    # 3. Pages. Rects are [x, y, w, h] in inches INSIDE the safe area: 12.333 x 6.5 for the default canvas and margins.
    #    Templates: cover (dark opening), big_numbers, visual_page, closing (light; dark=True only for Q&A / thank-you).
    #    Titles are short topic labels (E-01); put a finding in the one-line `claim` at the bottom of the body (E-02), only when it is supported.
    d.cover('p1', '校園永續講座\n2026 上半年', '成果摘要', '示範資料')  # light=True leaves the right side free for a code-drawn illustration
    d.big_numbers('p2', '上半年服務規模', [('60', '場講座（去年 38）'), ('2,310', '參與人次（去年 1,240）'), ('35', '位志工（去年 22）')], note='2025、2026 年 1–6 月合計；示範資料。')
    d.visual_page('p3', '各月份場次', 'chart', 'c-talks', claim='6 月 13 場，為上半年單月最高。', note='共 60 場；示範資料，非實際統計。')
    d.visual_page('p4', '兩年上半年比較', 'table', 't-compare', vw=9, claim='參與人次增幅最大，為 86%。', note='增幅 = (2026 − 2025) ÷ 2025；示範資料。')
    d.visual_page('p5', '講座推廣流程', 'diagram', 'g-flow', note='流程示意，不代表實際轉換率。')
    d.closing('p6', '後續行動', ['招募下學期志工', '與合作學院共同辦理', '建立場次回饋問卷'])
    return d.write()


if __name__ == '__main__':
    # Usage: quickstart_deck.py NEW_PROJECT_DIR ["installed font family"]
    print(build(*sys.argv[1:3]))
