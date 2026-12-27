# Personal PPT Design

Personal PPT Design 是一個專門用於簡報設計與製作的 AI Skill，適用於 Claude Code、Codex 等支援 Skill 的 AI 工具。

你可以提供一份研究報告、會議資料、簡報大綱，甚至是已經完成的 PowerPoint，請 AI 協助整理內容、規劃頁面、設計圖表與插畫，最後產出可以繼續編輯的 PowerPoint 檔案。

這個 Skill 的開發初衷，是希望減少 AI 生成簡報時常見的制式感。設計上以日常學習與工作中常見的簡報風格為基礎，從字體、配色、版面配置、資訊呈現到文案撰寫，都盡可能貼近一般人製作簡報的習慣，並內建簡報製作與品質檢查工具。

[下載 Skill（ZIP）](https://github.com/o3oan/personal-ppt-design/archive/refs/heads/main.zip) · [如何使用](#如何使用) · [使用範例](#使用範例) · [設計風格](#設計風格) · [常見問題](#常見問題)

## 主要功能

- **簡報製作**　從原始資料或既有大綱整理內容，規劃簡報架構、頁面順序與視覺呈現。
- **簡報改版**　重新設計既有簡報的版面、配色、字體與圖表，可以保留原始文字及指定的設計元素。
- **局部修改**　針對特定頁面調整排版、間距、對齊、文字大小或其他顯示問題。
- **簡報評論**　檢視既有簡報的內容、閱讀順序與視覺設計，提供具體的修改建議。
- **可編輯插畫**　透過程式繪製人物、物件與場景，產出的插畫可以直接在 PowerPoint 中編輯。
- **品質檢查**　對照來源核對資料，檢查文案、版面配置、文字溢出、物件重疊及實際輸出效果。

以下是用模擬資料製作的六頁成果報告，包含每月場次、年度比較與講座推廣流程。

![校園永續講座六頁成果報告](previews/preview-report.png)

## 如何使用

### 1. 下載與安裝

[下載 Personal PPT Design（ZIP）](https://github.com/o3oan/personal-ppt-design/archive/refs/heads/main.zip)

下載後，將 ZIP 檔交給支援 Skill 安裝及程式執行的 AI 工具，並輸入以下指令。

> 請幫我安裝這個 Skill，並完成第一次使用所需的環境設定。

如果使用的平台提供 Skill 匯入功能，也可以透過該平台的介面安裝。

第一次製作簡報時，AI 會自動檢查所需的套件、字型與執行環境。若有缺少的項目，會先取得你的同意再協助安裝，無須事先自行設定。

實際可使用的功能會依各平台提供的檔案存取、程式執行及安裝權限而有所不同。

### 2. 提供資料與需求

安裝完成後，直接用平常與 AI 對話的方式提出需求即可。如果已經有明確的想法，可以一併提供以下資訊。

| 項目 | 範例 |
| --- | --- |
| 簡報用途 | 課堂報告、研究發表、工作提案 |
| 聽眾 | 同學、教授、主管、客戶 |
| 報告時間 | 5 分鐘、15 分鐘 |
| 頁數 | 約 10 頁、不限頁數 |
| 設計風格 | 手繪插畫、簡潔正式 |
| 配色 | 深藍色、指定品牌色 |
| 內容限制 | 保留原文、可以精簡、不可更動數據 |

不需要每一項都填寫，沒有特別指定的部分會依據資料內容與使用情境安排。

### 3. 取得簡報與調整設計

完成新簡報或整份改版的第一版後，除了簡報本身，通常還會收到一份額外的設計選項檔案。

| 檔案 | 內容 |
| --- | --- |
| `簡報名稱.pptx` | 製作完成的簡報 |
| `簡報名稱-選項.pptx` | 3–4 組推薦配色、插畫風格對照與適合使用的素材 |

你可以參考選項檔案，直接告訴 AI 想調整的地方。

> 我喜歡第二組配色，幫我把整份簡報換成這組顏色，封面的插畫改成手繪風，其他內容維持原樣。

如果選擇簡潔正式或不使用插畫，選項檔案只會提供配色預覽。

## 使用範例

### 從原始資料製作簡報

> 請使用 Personal PPT Design，將附件中的研究報告整理成一份 10 分鐘的課堂簡報。聽眾是沒有讀過這篇論文的同學，請著重介紹研究問題、研究方法與研究結果，保留重要數據及文獻來源。

### 將大綱製作成簡報

> 根據我提供的大綱製作一份 16:9 的 PowerPoint，使用溫暖的手繪插畫風格。這是一場 5 分鐘的分享，文字盡量精簡，可以依照內容調整頁數。

### 重新設計既有簡報

> 這份簡報的內容已經定稿，請完整保留所有文字、數據與頁面順序，重新設計版面、字體與配色。整體風格希望簡潔正式，不需要插畫。

### 修改特定頁面

> 請幫我重新設計第 5 頁的研究架構圖，調整箭頭、變項位置及文字大小，其他頁面不要修改。

### 檢視簡報並提供建議

> 請逐頁檢查這份簡報，從內容、閱讀順序、資訊密度與視覺設計提出修改建議，並說明原因。先不要修改原始檔案。

## 設計風格

目前提供三種主要風格，也可以依照個人偏好、品牌規範或參考圖片調整。

以下用同一場市集的三頁簡報，比較不同風格如何呈現攤位類型、報名流程和攤位配置。範例使用模擬資料，預覽圖以 Noto Serif CJK TC 與 Noto Sans CJK TC 代替預設字型。

### 扁平幾何插畫（預設）

使用幾何圖形與色塊繪製人物、物件及場景，搭配簡潔的文字排版。適合課堂報告、知識分享及主題介紹。標題預設使用思源宋體 TC，內文使用思源黑體 TC。

![扁平幾何插畫呈現攤位類型、報名流程及配置圖](previews/preview-flat.png)

### 溫暖手繪插畫

使用帶有手繪線條的插畫與圓體字型，整體視覺較為柔和。適合個人分享、教育訓練、活動介紹及較輕鬆的簡報。標題與內文預設使用源泉圓體 TW。

![手繪插畫呈現相同的市集簡報](previews/preview-hand.png)

### 簡潔正式

以文字、圖表、表格及留白為主，不使用情境插畫。適合研究發表、商業提案、工作報告及正式場合。預設字型為思源黑體 TC。

![簡潔正式版以表格整理報名分工與攤位編號](previews/preview-formal.png)

一般情況下，未指定風格時會使用扁平幾何插畫。若是以公司、學校或其他機構名義發表的簡報，會在製作前確認尚未指定的設計風格與主題色。局部修改既有簡報時，則會沿用原本的設計。

## 插畫與素材庫

內建共 60 頁的人物、物件與場景素材，提供扁平及手繪兩種版本。

![插畫素材庫選輯，包含人物、物件與三個完整場景](previews/preview-catalog.png)

所有內建插畫皆由程式繪製，使用 PowerPoint 可編輯的圖形組成，因此可以在取得簡報後自行調整。

- 移動、縮放或重新組合物件
- 修改人物服裝與物件顏色
- 配合簡報主題更換配色
- 請 AI 依照需求繪製素材庫以外的人物與物件

第一次使用時，程式會自動產生素材庫並暫存，約需一分鐘。如果想事先瀏覽素材，也可以直接請 AI 匯出完整目錄。

> 請幫我產生這個 Skill 的完整插畫素材目錄，讓我挑選想使用的素材。

[查看素材庫說明](references/illustration-library.md)

## 配色

Skill 內建多組色票，製作時會依照簡報主題選擇適合的配色，也可以直接指定喜歡的顏色或提供品牌色碼。

> 使用深綠色作為主色，搭配米白色背景。

> 請使用公司的品牌色 `#174A72`，其他顏色由你搭配。

> 先提供幾組適合這個主題的配色讓我選擇。

<details>
<summary>展開查看完整配色預覽與色碼</summary>

![各組色票在淺底內容頁與深底封面的呈現效果](previews/preview-palettes.png)

</details>

[查看完整色票設定](config/design-palettes.json)

## 設計與編輯原則

這個 Skill 預設以現場投影及口頭報告的閱讀需求進行設計。

### 版面與字體

- 依照內容安排版面，避免整份簡報重複使用相同構圖。
- 透過字體大小、粗細、對齊及留白區分資訊層級。
- 預設使用 16:9 的投影片比例。
- 現場投影設定下，自編文字最小字級為 20 pt。
- 整份簡報盡量控制在三種字級。

### 內容與文案

- 依照報告時間與聽眾調整資訊量。
- 保留原始資料中的數據、單位、引用與必要限制。
- 依照使用者授權的範圍精簡或重組內容。
- 使用繁體中文時，優先採用臺灣常用語及自然的表達方式。

### 圖表與資訊呈現

- 比較數據時，使用具有共同基準的圖表。
- 需要查閱精確數值時，使用表格。
- 說明流程、架構或概念關係時，使用圖解。
- 插畫依內容需要使用，避免影響資訊閱讀。

以上設計偏好可以依照實際需求調整。

## 常見問題

### 需要會寫程式嗎？

不需要。一般使用時，透過對話提供資料與需求即可，相關程式由 AI 協助執行。

### 可以使用自己的字型或配色嗎？

可以。你可以提供字型名稱、品牌色碼、設計規範或參考圖片。指定字型需要在執行環境中可用。

### 可以只改排版，不修改文字嗎？

可以。提出需求時說明文字已經定稿，或指定需要完整保留的內容即可。

### 製作完成後還能自行編輯嗎？

可以。文字、原生圖表、表格及程式繪製的插畫都可以在 PowerPoint 中繼續編輯。外部圖片本身仍會保留為圖片格式。

### 可以在沒有程式執行功能的 AI 平台使用嗎？

仍可參考 Skill 中的設計與編輯規則，進行簡報規劃、文案修改及設計評論。實際產生 PowerPoint 檔案及執行自動檢查則需要相應的執行環境。

### 下載後需要另外安裝字型嗎？

套件本身不包含字型。第一次使用時會檢查所選風格需要的字型，若有缺少，可以請 AI 協助安裝或改用其他字型。

在不同電腦開啟簡報時，也建議確認該裝置是否具備相同字型，以避免換行及排版差異。

## 進階安裝與技術文件

一般使用者可以略過此章節。以下內容提供給希望手動安裝、修改設計設定或測試程式功能的使用者。

<details>
<summary>手動安裝</summary>

### Claude Code

```sh
git clone https://github.com/o3oan/personal-ppt-design.git ~/.claude/skills/personal-ppt-design
```

### Codex

```sh
git clone https://github.com/o3oan/personal-ppt-design.git ~/.codex/skills/personal-ppt-design
```

若使用 ZIP 手動安裝，請將解壓縮後的資料夾重新命名為 `personal-ppt-design`，並保留完整的目錄結構。

</details>

<details>
<summary>執行環境與依賴套件</summary>

目前本機測試使用 Python 3.12。

- Python 依賴套件請參考 [requirements.txt](requirements.txt)。
- 自動渲染與逐頁檢查需要 LibreOffice 及 Poppler。
- CairoSVG 需要系統的 cairo 函式庫。

macOS 安裝範例，請在 Skill 根目錄執行。

```sh
brew install cairo poppler
brew install --cask libreoffice

python3 -m venv ~/.venvs/ppt
source ~/.venvs/ppt/bin/activate
python -m pip install -r requirements.txt

export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib"
```

檢查不同風格所需的執行環境，依使用的風格選一行執行。

```sh
python -B scripts/style_preflight.py --style flat
python -B scripts/style_preflight.py --style illustrated
python -B scripts/style_preflight.py --style formal
```

Windows 與 Linux 的完整實機測試尚未完成。

</details>

<details>
<summary>自訂設計規範</summary>

可以參考 [Custom Profile 範例](profiles/custom-profile.example.md)，建立自己的設計偏好。

預設的字級與線條設定收錄於 [Live Presentation Preset](config/presets/live-presentation.json)。

如需修改程式使用的檢查門檻，可在套件外建立 JSON 設定檔。

```json
{
  "minimum_pt": 16,
  "body_pt": 18,
  "preferred_size_count": 4,
  "diagram_line_pt": 1.75
}
```

將環境變數 `PERSONAL_DESIGN_DEFAULTS` 指向該檔案，製作與檢查時使用相同設定。

</details>

<details>
<summary>本機測試與範例</summary>

在 Skill 根目錄執行以下指令。

```sh
python -B scripts/workflow.py verify-package
python -B scripts/workflow.py doctor
python -B scripts/platform_probe.py --target other
python -B -m unittest discover -s tests
python -B examples/compiler_fixture.py ../demo-build
python -B examples/quickstart_deck.py ../quickstart-project
python -B scripts/workflow.py build ../quickstart-project/deck-spec.json --root ../quickstart-project --outdir ../quickstart-out
```

專案及輸出資料夾需使用尚未存在的路徑。

回傳 `REVIEW_REQUIRED` 表示自動檢查已完成，仍需進一步複核內容、文案、設計及實際輸出結果。

</details>

<details>
<summary>更多技術文件</summary>

- [Skill 入口與執行規則](SKILL.md)
- [視覺設計預設](profiles/editorial-visual.md)
- [文案編輯與校稿](profiles/zh-tw-editorial.md)
- [風格選擇](references/style-selection.md)
- [版面配置](references/layouts.md)
- [插畫素材庫](references/illustration-library.md)
- [簡報製作流程](references/production.md)
- [規格快速上手](references/spec-quickstart.md)
- [交付前品質檢查](references/production-qa.md)
- [執行環境與平台支援](references/platform-runtime.md)

</details>

## License

Copyright © 2026 Anna

本專案的程式、文件與插畫採用 [MIT License](LICENSE) 授權。

套件不包含第三方圖片與字型。其他依賴套件的授權資訊請參考 [Third Party Notices](THIRD_PARTY_NOTICES.md)。
