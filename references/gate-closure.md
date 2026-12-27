# 收尾 G1–G4

`workflow.py build` 的結果永遠是 `REVIEW_REQUIRED`，四道門都是 `NOT RUN`：機器檢查不能代替複核。這份說明怎麼把複核結果記錄下來。工具只做記錄與比對，**不會驗證複核是否真的做過**，所以 PASS 必須有真人或獨立流程的實際證據。作者本人或同一個代理人不能自己簽自己的 PASS；沒有獨立複核時，維持 NOT RUN 並寫明原因，這是正確的交付狀態。

## 四道門看什麼

| 門 | 核對內容 | 典型證據 |
|---|---|---|
| G1 Content | 來源、權限、數字、分母、單位與必要限定 | 逐項對照來源檔，列出核對過的數字 |
| G2 Editorial | 定稿、語境、論證、文字量、斷行；標題、主張、旁註的角色 | 逐頁文案檢視記錄 |
| G3 Design | 字型、可讀性、層級、構圖、對齊、整份節奏 | 看過 `renders/` 的實際尺寸與縮圖，記錄逐頁判斷 |
| G4 Artifact | 檔案可開啟與編輯、字型替換、溢出、重疊、素材、最終渲染 | 在目標程式（如 PowerPoint）開啟的紀錄與截圖 |

## 步驟

**1. 建置，取得 `qa.json`**

```sh
python -B scripts/workflow.py build ../project/deck-spec.json --root ../project --outdir ../out
```

**2. 產生空白複核檔。** 它綁定這份成品與這份報告的雜湊，所有門都先寫成 NOT RUN。

```sh
python -B scripts/qa_review.py template ../out/qa.json -o ../out/review.json
```

**3. 由複核者逐項填寫 `review.json`。**

- `gates.G1`–`G4`：把 `status` 改成 `PASS`、`FAIL`、`NOT RUN` 或 `N/A`。
  - `PASS`、`FAIL`、`N/A` 必須有 `reviewer`、`reason`、`evidence` 三個欄位，缺一不可。
  - `NOT RUN` 必須有 `reason`。
  - `N/A` 只允許用在「只評論、無新成品」時的 G4。
- `findings`：`qa.json` 的每項提醒都要有決定。
  - `"decision": "resolved"`，並寫 `reason`（為什麼可接受或怎麼修好的）與 `evidence`（看了哪一頁、哪個檔）。
  - 確認是真問題時寫 `"decision": "confirmed"`，整份會判為 FAIL。

```json
{
  "gates": {
    "G3": {
      "status": "PASS",
      "reviewer": "複核者姓名或角色",
      "reason": "逐頁檢視 6 頁渲染圖與縮圖，層級與對齊一致",
      "evidence": "out/renders/page-1.png 至 page-6.png；第 6 頁留白為刻意"
    }
  },
  "findings": {
    "QA-xxxxxxxx": {"decision": "resolved", "reason": "結尾頁刻意留白", "evidence": "out/renders/page-6.png"}
  }
}
```

`G3`、`G4` 即使寫 PASS，只要 `render_check` 不是 PASS 或仍有未決提醒，就會被降回 NOT RUN。

**4. 檢查並取得結論**

```sh
python -B scripts/qa_review.py check ../out/qa.json ../out/review.json
```

| 結果 | 意思 | 結束碼 |
|---|---|---|
| `REVIEW_RECORDED` | 四門皆 PASS 或 N/A，且提醒都有決定。仍不等於自動驗收。 | 0 |
| `NOT RUN` | 仍有門未做或提醒未決，輸出會列出原因 | 3 |
| `FAIL` | 有 FAIL 的門或確認的問題 | 1 |

雜湊對不上（成品或報告在複核後被改過）會直接報錯：改了就要重新建置、重新複核。

## 製作路徑紀錄

除了 G1–G4，還要記錄來源、字型、內容保護與渲染。先產生空白紀錄，再把實際做過的檢查填上證據：

```sh
python -B scripts/production_path.py --template compiler > ../out/path-record.json
python -B scripts/production_path.py ../out/path-record.json
```

`RECORD_COMPLETE` 只表示紀錄欄位完整，不代表檢查真的做過。走 hybrid 或 direct 路徑時，範本另含需要填寫的原因與頁面分工。

## 交付時一併說明

交付成品時附上：`qa.json`、`review.json`、`path-record.json` 與三者的雜湊，並寫出所有 NOT RUN 的原因與未決限制。
