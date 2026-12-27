# 從來源到可編輯成品

## 插畫與素材

插畫一律由程式繪製（[素材庫](illustration-library.md)、[扁平幾何](illustration-flat.md)），是原生可編輯圖形，可單獨移動、縮放與改色。同一份簡報只用一套插畫風格；關鍵標籤、數字、資料關係與連線用原生 PowerPoint 物件，不把整頁壓成單張圖片。

使用者自備 SVG 時，保留原始檔、權利依據與雜湊。SVG 可整組移動與縮放，組內筆畫不因此成為可編輯形狀；需要逐項改色或移動時，在目標 PowerPoint 執行「轉換成圖形」並檢查結果後，才能宣稱可編輯。

| 情境 | 製作與核對 |
|---|---|
| 新建、支援的文字／圖表／表格／圖解／圖片 | 用 [Deck builder](../scripts/spec_builder.py) 建立來源快照、物件與座標，再由 [Compiler](../scripts/pptx_compiler.py) 比對雜湊、原生資料與讀回結果。規格寫法、座標與安全區見[規格快速上手](spec-quickstart.md)。 |
| 少數頁面或物件超出 Compiler 能力 | 保留編譯原檔，僅在副本補上缺口；按頁記錄 Compiler 與直接製作部分，對組合後的檔案重新檢查與渲染。 |
| 新建 B/C 且整體需要自訂原生構圖 | 使用 [DirectDeck](../scripts/direct_production.py)，記錄具體限制、每個物件的來源與位置。自訂物件另需語意與可編輯性複核。 |
| 現有簡報 | 保留原件、先界定可改頁與物件。單項文字替換可用[文字編修工具](../scripts/powerpoint_text_edit.py)，以[保存檢查](../scripts/powerpoint_adapter.py)比對。Office 回存的結構比對與位元組一致性應各自記錄。 |

使用 [production_path](../scripts/production_path.py) 記錄 sources、fonts、content_protection、render 與 G1–G4。每道檢查記錄證據或未執行原因。Hybrid 另記每頁路由。受保護的文字可用 [editorial_engine](../scripts/editorial_engine.py) 擷取、比對；review candidate 需要人工判讀。新簡報四道門皆適用，未執行須記原因。僅評論且無新成品時，在與證據綁定的報告標示 deliverable_type 為 critique，G4 可附理由及證據記 N/A。中文用語掃描僅於文字檢視 JSON 的 locale 設為 zh-TW 時啟用。

在專案資料夾準備 [deck](../schemas/deck-spec.schema.json)、[page](../schemas/page-spec.schema.json)、[information](../schemas/information-spec.schema.json) 與 [asset](../schemas/asset-spec.schema.json) 規格。從 Skill 根目錄執行下列命令；PROJECT、SPEC 與 OUTPUT 代表你的來源目錄、規格檔及新的輸出目錄。

```sh
python scripts/workflow.py build SPEC --root PROJECT --outdir OUTPUT
```

缺選用字型先核對目標裝置。替代方案須經同意並記錄，輸出後逐字檢查字形與實際使用字型。產物包含編譯及 QA 報告；以最終成品建立新渲染。自動渲染不可用時，可由目標程式匯出 PDF，用 [native_render](../scripts/native_render.py) 將匯出證據綁定至成品。可搜尋 PDF 需比對文字擷取。靜態 PDF 不能驗證播放與向量在 Office 回存後的行為。

審閱全頁及縮圖。確認所有內容與關係、原件或證據圖的真實性、字型替換、保護物件與裁切，記錄每個重大異常的處理；以 [qa_review](../scripts/qa_review.py) 綁定成品、檢查報告與人工判斷。命令與填寫方式見[收尾 G1–G4](gate-closure.md)。
