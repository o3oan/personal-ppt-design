# 素材庫與現畫（扁平與手繪的人物、物件、場景）

素材庫是現成的範例，不是全部。順序：庫裡有合適的就直接用；沒有就**現畫一組**（下節），畫風、換色和手繪版都和庫裡相同。

## 用法
```python
from flat_curves import CurveDeck
from asset_library import place
deck = CurveDeck(palette='pine'); page = deck.page()
place(page, '講者', x=900, bottom=690, height=420)                     # 扁平
place(page, '圓潤', x=400, bottom=690, height=400, style='手繪', source_page=37)
deck.save('NEW.pptx')
```
- `page` 可以是 CurveDeck／FlatDeck 的頁面，或 python-pptx 的投影片。座標是 1333×750 的頁面像素：`x` 是水平中心，`bottom` 是最低點，寬度依比例。
- `style`：`flat`／`扁平`（扁平幾何風格）、`hand`／`手繪`（溫暖手繪風格）。
- 查名稱：`python scripts/asset_library.py list`（頁碼與名稱）。整套翻看：`python scripts/asset_library.py build 資料夾`。
- 同名素材出現在多頁（不同角度、服裝）時，用 `source_page` 指定頁，或用 `nth` 指定第幾個。
- 第一次使用要先產生素材（約一分鐘），之後讀快取（`~/.cache/personal-ppt-design`，可用 `PERSONAL_PPT_CACHE` 改位置）。

## 現畫人物
```python
from asset_library import draw
draw(page, x=300, bottom=690, height=420, pose='call', outfit='hoodie', hair='curly')
draw(page, x=600, bottom=690, height=420, pose='notes', outfit='apron', age='elder', style='手繪')
draw(page, x=900, bottom=690, height=420, outfit='polo', body='圓潤', top='8E2A31')
```
- 可組合：`pose` 姿勢、`outfit` 服裝、`lower` 下身、`hair` 髮型、`face` 表情、`view` 角度、`age` 年齡、`extra` 配件、`tone` 膚色、`flip` 左右、`leg` 腿長、`body` 體型（站姿）。清單：`python scripts/asset_library.py options`。
- 衣服預設用色盤主色；同頁多人用 `top=` 換不同衣色。
- 坐姿（talk、notes、listen）自帶椅子，不要椅子給 `seat=False`。`gown` 只有站姿。
- 新組合放入後渲染放大檢查：手、袖口、配件有沒有錯位。
- 要新的姿勢或部件時，在 `scripts/asset_build/all_assets.py` 的 `figure()` 加，沿用同一套畫法。

## 現畫物件與場景
庫裡沒有的物件，用[扁平幾何](illustration-flat.md)的物件畫法（`page.object(...)` 的 `path`、`rect`、`oval`、`poly`）自己畫，和人物放在同一場景。

## 手繪風的自繪物件
素材庫沒有的物件，先用 `CurveDeck` 畫好並存檔，再加上手繪線條，最後開啟放素材：
```python
from asset_library import hand_finish, place
hand_finish('草稿.pptx', '手繪.pptx')
deck = CurveDeck.open('手繪.pptx', palette='pine')
place(deck.page_at(1), '講者', x=900, bottom=690, height=420, style='手繪')
```
手繪風的封面、章節頁與結尾頁也這樣做：素材庫場景加上需要的自繪物件。

## 描線原則（現畫與手繪都適用）
**一個東西只描一次外框，裡面的細節不描。**

- 一個東西放一個 `page.object(...)`。盆器裡的土與石頭、葉脈、水滴、口袋標籤這類內部細節，只用色塊區分。
- `hand_finish` 依形狀判斷：寬度很細的線條（葉脈、裂痕）保持乾淨；完全落在較大色塊裡、顏色不同的形狀不描；重疊且顏色相近的形狀共用一個外框。要讓細節不被描邊，就照這三種方式畫。
- 一個東西由兩塊組成時（水滴的尖端和圓身、盆身和盆沿），用同色或相近色並讓它們重疊。
- 葉子、毛髮這類重複元素不要疊得太密，縮小後會糊成一團。
- 手繪人物和素材已經有手繪線，`hand_finish` 會自動跳過，不會描第二次。
- 轉完放大檢查：雙線、碎線、灰色粗條、一串珠子般的外框都要改掉再交。

## 目錄
| 頁 | 內容 |
|---|---|
| 1–8 | 胸像：表情、髮型，正面與側面各角度 |
| 9–12 | 頭身比例、站姿與坐姿、手勢 |
| 13–14、24–29 | 服裝（日常、職業、制服、正式） |
| 15–19、23、33–35、54–58、60 | 場景：訪談、簡報、櫃台、會議、課堂、閱讀、市集等 |
| 20–21、30–32 | 動作、互動、年齡 |
| 22、39–48 | 物件：文具、數位用品、家具、食物、天氣、植物、建築、攤位 |
| 36–38 | 臉型、身形（纖瘦、標準、寬肩、圓潤）、坐姿聆聽與閱讀 |
| 49–53、59 | 裝飾線、流程、座位圖、符號 |

## 限制
- 衣服和彩色物件跟著簡報色盤換色（`place` 預設用簡報的色盤，也可給 `palette=色票id`；`palette='original'` 保留原色）。膚色、髮色、木頭、樹葉與紙張不變。
- 素材是原生可編輯群組。群組內的文字（如 53 頁座號）不隨大小縮放，放入後檢查是否仍至少 20 pt。
- 放入後照常渲染檢查：有沒有蓋住文字、超出頁面。
