# Personal PPT Design

Personal PPT Design 是一個給 Claude Code、Codex 等 AI 工具使用的簡報設計 Skill。你可以交給它一份報告或大綱，請它整理內容、安排每頁要講的重點，做成能在 PowerPoint 裡繼續編輯的 `.pptx`。如果已經有簡報，也可以只改其中幾頁，或先請它看過一遍，給你修改建議。

例如，只有一分鐘可以介紹問卷結果時，可以請它把各組的比例畫成長條圖。如果會後還要讓人查各組的人數和比例，就把完整表格放在附錄。

插畫也可以自己改。內建的人物、物件和場景都由程式用 PowerPoint 圖形畫出來。拿到檔案後，你可以移動人物、調整大小，或把衣服換成學校的代表色。

[安裝](#安裝) · [使用範例](#使用範例) · [風格與配色](#風格與配色) · [進階設定與測試](#進階設定與測試)

## 安裝

要產生或修改 `.pptx`，AI 工具需要能讀寫檔案並執行 Python。若環境只能讀取文件，仍可請它參考 [SKILL.md](SKILL.md) 和相關指引評論簡報。

### 1. 下載 Skill

依你使用的工具選一組指令，在終端機執行。以下以 macOS 為例。

**Claude Code**

```sh
git clone https://github.com/o3oan/personal-ppt-design.git ~/.claude/skills/personal-ppt-design
cd ~/.claude/skills/personal-ppt-design
```

**Codex**

```sh
git clone https://github.com/o3oan/personal-ppt-design.git ~/.codex/skills/personal-ppt-design
cd ~/.codex/skills/personal-ppt-design
```

也可以[下載 ZIP](https://github.com/o3oan/personal-ppt-design/archive/refs/heads/main.zip)。解壓後把資料夾改名為 `personal-ppt-design`，整個移到上方對應的位置，再執行該組的 `cd` 指令。進入資料夾後，應該能直接看到 `SKILL.md`、`requirements.txt` 和 `scripts/`。

### 2. 準備製作環境

以下指令使用 Homebrew 和 Python 3，專案測試使用 Python 3.12。請在剛才的資料夾內執行。

```sh
brew install cairo poppler
brew install --cask libreoffice
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export DYLD_FALLBACK_LIBRARY_PATH="$(brew --prefix)/lib${DYLD_FALLBACK_LIBRARY_PATH:+:$DYLD_FALLBACK_LIBRARY_PATH}"
```

CairoSVG 需要系統裡的 cairo 才能處理 SVG。LibreOffice 和 Poppler 用來把投影片轉成圖片，方便逐頁檢查排版。若看到 `no library called "cairo-2" was found`，請確認已安裝 cairo，並在啟動 AI 工具的終端機執行上面的 `export` 指令。

### 3. 檢查字型和套件

先選一種想用的風格。預設的扁平幾何插畫使用思源宋體 TC 和思源黑體 TC，字型需另外安裝。

```sh
python -B scripts/style_preflight.py --style flat
```

看到 `"ready": true` 就可以開始。若顯示 `false`，依輸出中的套件名稱或字型下載連結補齊後再檢查一次。這個指令只做檢查，不會自行安裝。手繪風請把 `flat` 換成 `illustrated`，正式版則用 `formal`。

回到放簡報資料的工作目錄，從同一個終端機啟動 Claude Code 或 Codex。下次開新終端機時，先回到 Skill 資料夾執行 `source .venv/bin/activate` 和上面的 `export` 指令。若 AI 工具使用獨立環境，請確認它也能使用這些套件和字型。

## 使用範例

把原始資料放在 AI 工具能讀取的位置，說明**要講給誰聽、能講多久、哪些內容可以改**。有指定的頁數、品牌色或範本，也可以一起提供。

### 從一份報告開始

> 請用 personal-ppt-design 把附件的問卷報告做成 5 分鐘的課堂簡報，交付 16:9 的 PowerPoint 檔。同學沒看過原文，請先簡單交代調查對象，再挑兩個最值得討論的結果。文字可以精簡，請保留各組樣本數、百分比的分母和資料來源，完整表格放附錄。

新做簡報或整份改版時，第一版通常會附一份 `簡報名-選項.pptx`。裡面有 3–4 組推薦配色、扁平與手繪插畫的對照，以及適合這份簡報的素材。正式版或指定不放插畫時，只提供配色預覽。

看完選項後，可以直接指定下一版要改哪裡。

> 用選項檔裡的第二組配色。封面換成手繪人物，第 3 頁保留原本的長條圖，把各組樣本數移到組名旁邊。其他頁的文字和順序都不要動。

### 已經有簡報時

| 想做的事 | 可以這樣說 |
| --- | --- |
| 全份重新排版 | 這份簡報的文字已經定稿，請逐字保留內文、引文和頁序。沿用學校的配色，重新安排圖表和文字的位置，另存新檔。 |
| 只修一頁 | 只改第 4 頁。右邊的圖例擋到數字，請移到圖表下方，其他地方維持原樣。 |
| 先聽建議 | 請看第 3 到 5 頁，指出哪些地方容易讓人看錯組別或比較基準，逐頁說明怎麼改。先不要動檔案。 |

修改既有簡報時會在副本上處理。只修局部會沿用原來的風格，也不會另外產生選項檔。交付前會核對來源、文字和版面，並說明哪些項目無法檢查。正式報告前，建議用當天的電腦開啟簡報，確認字型、換行和播放效果。

## 風格與配色

| 風格 | 畫面 | 預設字型 |
| --- | --- | --- |
| 扁平幾何插畫（預設） | 用色塊和幾何圖形畫人物、物件與場景 | 標題用思源宋體 TC，內文用思源黑體 TC |
| 溫暖手繪插畫 | 人物和物件帶有手繪線條 | 源泉圓體 TW |
| 簡潔正式 | 以文字、圖表和表格為主，不放情境插畫 | 思源黑體 TC |

以公司、學校或政府單位名義發表的簡報，若資料裡沒有指定風格和主題色，製作前會先確認。你也可以直接說「用正式版，主色用 `#174A72`」。插畫版指定品牌色時，會用在需要強調的地方，保留原本的底色和中性色。

[素材庫](references/illustration-library.md)共 60 頁，提供扁平和手繪兩種版本。可以用素材名稱或目錄頁碼指定插圖，也可以描述需要的動作、服裝或場景。第一次使用時，程式會產生素材並存入快取，約需一分鐘。

## 進階設定與測試

以下指令都在 Skill 根目錄執行。平常透過對話製作簡報，可以略過這一節。

<details>
<summary>預覽配色、查詢素材與匯出目錄</summary>

```sh
python -B scripts/workflow.py palettes --preview ../palettes.png
python -B scripts/asset_library.py list
python -B scripts/asset_library.py build ../asset-catalog
python -B scripts/style_options.py ../style-options.pptx
```

依序產生[色票](config/design-palettes.json)預覽、列出素材名稱與頁碼、匯出完整目錄、製作風格樣本。請使用尚未存在的輸出路徑。若要在樣本中加入指定配色，可在最後一行加上 `--recommend id,id,id`，把各個 `id` 換成色票代碼。

</details>

<details>
<summary>自訂字級、字型與編輯偏好</summary>

固定使用同一套規範時，可以參考[自訂風格範例](profiles/custom-profile.example.md)寫成文字檔，放在專案裡，請 AI 製作時套用。當次說明優先於風格檔。來源核對、素材使用權和交付檢查仍會保留。

[16:9 現場投影設定](config/presets/live-presentation.json)將自編文字的最低字級設為 20 pt。封面、標題和正文分別從 40、28、20 pt 開始，正文通常用 20–24 pt，整份簡報盡量維持三種字級。

若要連同製作與檢查程式的門檻一起調整，請在套件外另存一份 JSON，例如供近距離閱讀的版本可以使用以下設定。

```json
{
  "minimum_pt": 16,
  "body_pt": 18,
  "preferred_size_count": 4,
  "diagram_line_pt": 1.75
}
```

將 `PERSONAL_DESIGN_DEFAULTS` 設為該檔的絕對路徑，再啟動製作與檢查程序。兩者須使用同一份設定。也可設定 `maximum_family_count`。文字物件省略字級時會採用 `body_pt`。繁中簡報直接製作時可設 `PERSONAL_DESIGN_LOCALE=zh-TW`。

</details>

<details>
<summary>檢查套件與試做範例簡報</summary>

```sh
python -B scripts/workflow.py verify-package
python -B scripts/workflow.py doctor
python -B scripts/platform_probe.py --target other
python -B -m unittest discover -s tests
python -B examples/compiler_fixture.py ../demo-build
python -B examples/quickstart_deck.py ../quickstart-project
python -B scripts/workflow.py build ../quickstart-project/deck-spec.json --root ../quickstart-project --outdir ../quickstart-out
```

請使用尚未建立的專案和輸出資料夾。`unittest` 指令請勿加上 `-t`。範例使用模擬資料，會產生簡報規格、PPTX、逐頁預覽和檢查報告。`REVIEW_REQUIRED` 表示還需要人工或獨立複核內容、文案、設計和實際檔案。

要自行撰寫簡報規格，可從[規格快速上手](references/spec-quickstart.md)開始。圖表和表格優先由編譯器產生，插畫頁則直接繪製可編輯圖形。混合製作與既有檔案的處理方式見[製作指引](references/production.md)。

目前的本機測試涵蓋套件完整性、Python 工具與模擬案例。Windows、Linux 實機、各平台帳戶的 Skill 啟用，以及 PowerPoint 互動與播放尚未驗證。

</details>

## 授權

Copyright © 2026 Anna。程式、文件和插畫採用 [MIT License](LICENSE)。套件不含第三方圖片和字型，依賴套件的授權請見 [Third Party Notices](THIRD_PARTY_NOTICES.md)。
