# 規格快速上手

用 [Deck builder](../scripts/spec_builder.py) 寫規格，比手寫 JSON 少很多出錯機會。完整的可執行範例是 [quickstart_deck.py](../examples/quickstart_deck.py)：6 頁，含封面、關鍵數字、強調色長條圖、表格、流程圖與後續行動頁。

```sh
python -B examples/quickstart_deck.py ../quickstart-project
python -B scripts/workflow.py build ../quickstart-project/deck-spec.json --root ../quickstart-project --outdir ../quickstart-out
```

專案資料夾與輸出資料夾都必須是尚未存在的新資料夾。

## 四步驟

1. `d = Deck(project, font, palette='cobalt')`：建立專案，指定字型與[色票](../config/design-palettes.json)（V-25）。色票決定頁面背景、文字色、封面底色；主色（primary）用於結構（圖解框線、重點數字、標示線），圖表中真正要聚焦的資料用強調色（V-16）；有些色票的 accent 是只供填色的淺色，這時聚焦色改用主色，淺色不作文字；`muted` 對比不足 7:1，模板不使用。要自訂單一強調色，改傳 `accent='RRGGBB'`（不給 palette 時使用 Deck 內建的淺米色底與黑字）。**不預設固定色票：**依主題、情境與受眾選色票；專業與機構簡報用 `ink-blue-red` 或 `cobalt`，有機構色碼時用機構色（[風格選擇](style-selection.md)「配色」）。使用者想換色時，執行 `python scripts/workflow.py palettes --preview 新檔名.png` 讓他看過再選。可用 id 見 `config/design-palettes.json`。
2. `d.source(id, data, context)`：凍結資料。context 須含 unit、population、period、denominator。
3. `d.chart / d.table / d.diagram`：宣告視覺規格。`d.chart(..., highlight=[5])` 把單一系列長條圖的第 6 根標成強調色，其餘維持中性。`d.diagram` 在有設定 accent 時，外框與連線自動使用該色。
4. `d.cover / d.big_numbers / d.page`，最後 `d.write()`。`write()` 會先檢查每頁版面，出錯時一次列出頁面、規則與物件。

**語言與字型。** 繁中簡報在 `Deck(...)` 加 `locale='zh-TW'`（其他語言填對應標籤）。字型必須是本機已安裝的字型，缺字型時建置回報 `FONT_DECISION_REQUIRED`；快速上手範例預設 `Noto Sans CJK TC`，可在專案路徑後面加第二個參數換成其他已安裝字型。

## 版型與預設

頁面標題只命名主題，用短標籤；發現或比較結果放在內文最下方的一行主張，每頁最多一項，且須有來源支持（E-01、E-02）。不為計數而寫「三項」「三個步驟」（E-03）。

| 方法 | 用途 |
|---|---|
| `d.cover(pid, title, subtitle, tag, light=False)` | 封面（預設深色底，視覺預設允許）。`light=True` 改用淺色頁面底並空出右側；建好後用 `CurveDeck.open()` 把程式繪製的插畫畫上去（[素材庫](illustration-library.md)） |
| `d.section(pid, label, title)` | 章節頁：深色底、20 pt 小標加 40 pt 章節主題，只命名主題 |
| `d.big_numbers(pid, title, [(數字, 說明), ...], note)` | 2–4 個關鍵數字，預設 40 pt。數字焦點要節制，只有關鍵論述需要時才用（V-07） |
| `d.visual_page(pid, title, kind, ref, side, claim, note, wide, vw)` | 標題＋圖表／表格／圖解。無側欄文字時視覺置中（V-18）；有側欄時兩者頂端對齊；`claim` 是底部一行主張 |
| `d.statement(pid, claim, support)` | 一句大主張的停頓頁，只在確有表達作用時用 |
| `d.closing(pid, title, [項目, ...], dark=False, numbered=False)` | 結論、後續行動、決策屬內容頁，用淺底，標題 28 pt、項目 20 pt。只有 Q&A 或致謝頁才用 `dark=True`；編號預設關閉（E-03） |

- 淺色背景不用淺色文字，不只是淺灰，淺藍、淺黃也一樣（V-26）；註記與來源預設用深色（`NOTE = 2B2B2B`）。`d.write()` 會檢查所有文字對比：一般文字須 7:1 以上，40 pt 以上須 4.5:1 以上；不符時直接報錯。要關閉檢查，建立 Deck 時傳 `min_contrast=0`。建置後的 QA 也會對任何 PPTX 的明確文字顏色做同樣檢查（`low_contrast_text`、`text_contrast_below_7`）。
- `d.chart(..., labels=True)` 在長條上標示數值，並隱去多餘的數值軸、格線與軸標題。長條圖的數值軸固定在下方。標示的數值預設加千分位（`3,200`）；要別的格式，傳 `label_number_format='0.0'` 之類。

## 讓簡報有設計感：節奏、圖表選擇與插畫

模板只提供乾淨的骨架，設計感要靠整份簡報的安排：

- **版面要換著用。** 不要連續兩頁同型。常見順序：封面（可帶插畫）→ 關鍵數字 → 趨勢圖 → 比較表 → 流程圖 → 後續行動。內容多時，用章節頁（`d.section`）分段。
- **圖表依內容選。** 依時間排列的資料（月份、年度）用折線圖（`'line'`，資料要有等距 `time_positions`）；類別比較用長條；占比用堆疊。同一份簡報不要連放兩張一樣的長條圖。
- **長條圖的灰要一致。** 有焦點時傳 `highlight=[序號]`；沒有焦點、只是列出數值時傳 `light=True`，這樣兩種圖的灰相同。
- **插畫直接放在頁面上，不加白框或色塊，顏色須和頁面底搭得起來。**
- **插畫一律由程式繪製。** 人物、物件與場景用[素材庫](illustration-library.md)（扁平與手繪），其他圖示物件用[扁平幾何](illustration-flat.md)。插畫不能代替資料；一份簡報只用一套插畫風格。
- 插畫是原生可編輯圖形，可單獨選取、移動與改色。

## 座標與安全區

- 畫布預設 13.333 × 7.5 吋，邊界 0.5 吋。**安全區是 12.333 × 6.5 吋**，所有 `rect=[x, y, w, h]` 以安全區左上角為原點、單位為吋。`x+w` 不可超過 12.333，`y+h` 不可超過 6.5。
- 流程圖的 `positions`、`edge_labels` 是**圖解框內的比例**（0–1），不是吋。
- 文字不可重疊；文字框要夠高。`d.Tf(...)` 會依內容估算高度。
- 預設 16:9 現場投影 preset：最小 20 pt，建議用約三種字級（標題 28、內文 20、封面 40）。所有版型只用 40／28／20 三種字級，與 V-09 一致；`statement` 頁的 40 pt 大主張只在確有表達作用時使用。

## 常用選項

| 目的 | 寫法 |
|---|---|
| 頁面底色 | `d.page(id, objs, bg='F6F3EC')` |
| 文字顏色、粗體 | `d.T(pid, oid, text, rect, pt, role, color, bold)` |
| 圖表不顯示數值軸標題 | `style={'axis_title': False}` |
| 在長條上標示數值 | `labels=True`（等於 data_labels＋隱藏數值軸） |
| 折線圖 | 資料需含等距的 `time_positions`，如 `[1,2,3,4,5,6]` |
| 圖表類型與關係 | bar→comparison、line→trend、stacked→part-to-whole、scatter→association |
| 圖解連線 | relation 限 flow、optional、association、hypothesis、hierarchy、dependency |

## 建置失敗時

`workflow.py build` 會回報 JSON：`status`、`error`、`detail`。版面錯誤的 detail 會列出頁面、規則與物件，例如 `page p1: outside_safe_area [note]`。需要完整 traceback 時設定 `PERSONAL_DESIGN_DEBUG=1`。

## 建置之後

- 輸出資料夾內：`deck.pptx`、`qa.json`、`renders/`（每頁 PNG 與 `contact-1.png` 總覽）。先看總覽，再逐頁看實際尺寸。
- Q&A 或致謝頁只在使用者要求、或場合需要時加；沒有內容就不硬補。最後一頁可以是「後續行動」這類內容頁。
- QA 的 `*_candidate` 提醒（版面重複、左右或內文失衡）是請人看圖的候選，不是失敗。結尾頁、封面本來就稀疏，看過後在複核紀錄的 notes 寫「已看，屬設計」即可；真的失衡才改版。

`build` 完成只代表本地檢查跑完。要記錄 G1–G4 的複核結果，見[收尾 G1–G4](gate-closure.md)。
