# Personal PPT Design

做可編輯簡報的 Skill：從來源材料製作、改版、局部精修或評論，內附程式繪製的插畫素材。

Copyright (c) 2026 Anna。本套件的程式、文件與插畫以 [MIT License](LICENSE) 授權；不含第三方圖片素材與字型。依賴套件另有授權，見 [Third party notices](THIRD_PARTY_NOTICES.md)。

將來源材料製成可編輯的簡報，也可針對既有簡報改版、局部精修或評論。從資料關係決定構圖：比較需要共同基準，精確查值需要清楚的欄列，假設關係需要可辨認的連線。以留白、精確對齊與字體層級建立節奏，保留會影響判讀的限制、單位與來源。

## 三種風格

沒有指定時用扁平幾何插畫；也可以直接說要哪一種，或給品牌色。以機構名義發表的工作簡報，開工前會先問一次風格與主題色。規則見[風格選擇](references/style-selection.md)。

| 風格 | 插圖 | 字型 |
|---|---|---|
| 扁平幾何插畫（預設） | 素材庫扁平版與程式繪製的圖形，封面與內容頁 | 思源宋體 TC（標題）、思源黑體 TC |
| 溫暖手繪插畫 | 素材庫手繪版與手繪線條的自繪物件 | 源泉圓體 TW |
| 簡潔正式 | 不放情境插畫 | 思源黑體 TC 或依需求 |

內容頁的圖要有說明作用；數值比較與查值用圖表或表格。

## 使用流程

1. 直接說主題、給資料。想指定畫風就說「用手繪風」。
2. 拿到第一版時，同一則回覆會一併提供：
   - 目前的畫風與配色。
   - 依主題推薦的 3–4 組配色和理由。
   - 適合本主題的素材名稱、頁碼和建議位置。
   - 另一個「簡報名-選項.pptx」：推薦配色預覽、扁平／手繪對照與全部色票、可直接使用的素材。
   - 最後直接問要不要改成手繪風（或扁平風）、換配色，或是換素材。
3. 說要換哪一項，或指定素材（名稱或頁碼）。
4. 在目標軟體打開檢查成品。

正式或不放插畫的簡報只提供配色預覽。

## 素材庫

人物、物件與場景共 60 頁，扁平與手繪兩種，都是可編輯的 PowerPoint 圖形。第一次使用時由程式產生（約一分鐘）並存入快取。衣服和彩色物件跟著簡報色盤換色。庫裡沒有的人物可以用同一套畫法現場組合（姿勢、服裝、髮型、年齡、體型），其他物件照主題現畫。

```sh
python -B scripts/asset_library.py list               # 名稱與頁碼
python -B scripts/asset_library.py build 新資料夾      # 產生整套目錄簡報
python -B scripts/style_options.py 新檔名.pptx        # 畫風、配色與素材樣本（--recommend id,id,id 加配色預覽頁）
```

第一版交付時的選項樣本和回覆文字由 `scripts/deliver_options.py` 產生，做法見[第一版交付後](references/after-first-draft.md)。

## 安裝

資料夾名稱必須是 `personal-ppt-design`。Claude Code：

```sh
git clone https://github.com/o3oan/personal-ppt-design ~/.claude/skills/personal-ppt-design
```

Codex 放到 `~/.codex/skills/personal-ppt-design`。也可以下載 ZIP 解壓到同一位置（GitHub 下載的資料夾名稱會多出分支名，請改回）。Python 依賴見下方「在本機測試」。

## 開始使用

解壓後保留完整的 `personal-ppt-design/` 資料夾；[SKILL.md](SKILL.md) 位於根目錄，profiles、references、config、schemas、scripts、examples、tests 與它同層。在允許匯入 Skill 的環境依該環境的操作方式選取套件；無法執行程式時，仍可依入口及 references 做設計評論，記錄無法完成的實作檢查。

可直接指定「將附件中的定稿改成 16:9 現場簡報，保留原文與所有引文」或「只評論第 4 頁的比較圖」。圖表、表格與圖解以 Compiler 優先；插畫頁用插畫工具直接繪製（Controlled Direct）。單一特殊頁走 Hybrid；整體構圖超出前兩者時走 Controlled Direct。現有檔案採保存式編修。操作與證據要求見[製作指引](references/production.md)。

## 在本機測試

使用可執行 Python 的環境（測試版本為 3.12）。完整自動渲染需 LibreOffice 及 Poppler；CairoSVG 另需系統的 cairo 函式庫；字型盤點依平台使用 fontconfig 或本機目錄。這些工具與字型皆需另備。

**1. 安裝系統工具與 Python 依賴（macOS 範例）**

```sh
brew install cairo poppler
brew install --cask libreoffice
brew install --cask font-noto-sans-cjk-tc
python3 -m venv ~/.venvs/ppt && source ~/.venvs/ppt/bin/activate
pip install -r requirements.txt
export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/lib
```

`pip install` 不會安裝 cairo。找不到時會出現 `no library called "cairo-2" was found`，含 SVG 的功能與部分測試會失敗。Intel Mac 將路徑改為 `/usr/local/lib`。Windows、Linux 尚未驗證。

**2. 從 Skill 根目錄執行檢查**

```sh
python -B scripts/workflow.py verify-package
python -B scripts/workflow.py doctor
python -B scripts/platform_probe.py --target other
python -B -m unittest discover -s tests
python -B examples/compiler_fixture.py ../demo-build
python -B examples/quickstart_deck.py ../quickstart-project
python -B scripts/workflow.py build ../quickstart-project/deck-spec.json --root ../quickstart-project --outdir ../quickstart-out
```

- `unittest` 不要加 `-t`。
- 專案與輸出資料夾必須是尚未存在的新資料夾。
- `build` 回報 `REVIEW_REQUIRED` 是正常的：本地檢查已完成，G1–G4 仍需獨立複核。
- 第一次寫規格請看[規格快速上手](references/spec-quickstart.md)。

範例會生成合成來源、規格、PPTX、渲染圖與 QA 報告。這個工程範例可用於檢查編譯與原生物件；正式交付仍須使用實際來源、選用字型預檢及 G1–G4。若目標程式會另存或播放檔案，還需以該程式檢查。套件完整性、Python 工具及合成案例是本機測試範圍。各主機的帳戶啟用、Windows／Linux 實機、PowerPoint 互動與播放尚未驗證。

## 自訂風格

在任務中指定[自訂 profile 範例](profiles/custom-profile.example.md)那樣的專案文字檔即可。明確要求可改寫 Default；Core 涵蓋來源、權限、素材權利與驗收。繁中工作可將環境變數 `PERSONAL_DESIGN_LOCALE` 設為 `zh-TW`，其他語言使用實際語言標籤。語言標籤、字型涵蓋與實際渲染是不同檢查。

Python 製作與字級檢查工具預設採用 [16:9 現場投影 preset](config/presets/live-presentation.json)。其中 20 pt 是該設定啟用後對所有自編文字的最低值；40／28／20 是角色起點。用正文 20–24 pt 的一致尺度、約三種字級及圖解線寬 2.5 pt 起稿，封面可有獨立尺度。其他媒介先確定閱讀條件，在專案中記錄適合的尺度與角色值。

需要讓工程工具套用不同門檻時，在套件外建立 JSON，例如 `{"minimum_pt":16,"body_pt":18,"preferred_size_count":4,"diagram_line_pt":1.75}`。將 `PERSONAL_DESIGN_DEFAULTS` 設為該檔路徑，再啟動製作及所有 QA 命令；同一案各步使用相同設定。另可設定 `maximum_family_count`。cover_pt、title_pt、note_pt 與 body_range_pt 是供作者參考的起點；builder 的文字物件若省略 pt 會採用 body_pt。封面、標題及註記可在物件規格明訂字級。這個檔案僅接受列出的數值鍵。驗證時以相同設定另啟 Python 程序。

## 色票

依主題選（[風格選擇](references/style-selection.md)「配色」）。`python scripts/workflow.py palettes --preview 新檔名.png` 產生預覽；設定在 `config/design-palettes.json`。

## 字型

思源黑體 TC、思源宋體 TC、源泉圓體 TW。套件不附字型；缺字型時會先詢問，再從官方來源安裝或改用其他字型。
