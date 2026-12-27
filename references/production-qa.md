# Production, assurance and feedback

> 本檔的風格與偏好條款是預設值，任務要求或自訂 profile 可覆寫；事實、權限、保護項目與驗收要求仍屬 Core。

Read with the core and presentation reference; for local changes read relevant sections. The active profile governs preference checks.

## Preflight and production
Identify the exact source and protected scope, requested format, fonts/glyphs, asset provenance, permissions, output dimensions and available tools. Preserve source bytes; write a new version. Choose native-first for editable text, charts, tables and diagrams; hybrid for editable information plus separate expressive artwork; image-first only for exploration or authorized image deliverables. A scalable SVG is not necessarily editable at element level. For an editable deck verify native objects, chart data and text, not merely file extension. Never flatten essential text or substitute a preview for final output. Do not install fonts or dependencies without permission. Verify font family, regional variant, weights, glyphs, embedding rights and actual fallback; disclose unresolved substitution. Keep sensitive data local to authorized environments. Do not distribute third-party assets or private material without rights and approval.

## Four independent gates
| Gate | Required inspection | Evidence |
|---|---|---|
| G1 Content | designated source, claims, units, denominator, precision, limitations, actual relationship, authority | source comparison, calculations, protected-content diff |
| G2 Editorial | wording, terminology, Taiwan Chinese when appropriate, meaningful wrapping, argument, redundancy, finalized copy | independent text review and exact protected text comparison |
| G3 Design | art direction, hierarchy, optical alignment, readability, space, color, semantic diagrams, illustration and deck rhythm | final page renders at readable scale plus contact sheet and critique |
| G4 Artifact | valid package, page order, required native objects, font availability and rendering, overflow, overlap, assets, editability | structural inspection, final-format rendering and actual editing/playback tests as required |

Check all active profile rules, including forbidden containers/effects, light content backgrounds, opt-in navigation and at most three font families. inspect recurrence of oversized numeric focal points across the entire deck; prefer moderate labels, chart encodings, weight and position. Do not invent a numerical quota. inventory nominal authored sizes across slides, including chart labels, notes only if in scope, and inherited sizes where resolvable. Aim for at most three intentional sizes; review exceptions for necessary legibility. This is a SHOULD, not an automatic hard failure. Count family separately from size; do not equate explicit declarations or theme placeholders with actual rendered faces. An incomplete inventory is NOT RUN for full compliance. Inspect smallest labels and actual substitution visually; a contact sheet is not sufficient.

## 交付前逐頁清單
自動檢查只看重疊、字級與對比，看不出內容是否放對位置。交付前用可讀尺寸逐頁看渲染圖（總覽縮圖不算），每頁回答：

1. **歸屬**：每個區塊是否在它所屬的項目下？屬於某制度、計畫或分類的細項，不另立成無主的區塊。
2. **完整**：對照本頁出處，關鍵數字、分母與限定是否都在？
3. **層次**：不讀內文，能否看出有幾組、哪個是標題、哪個是細項？
4. **閱讀順序**：分欄、分區的先後是否一眼可辨？有沒有擠成一段的多個要點？
5. **空間**：有沒有大片空白與擁擠並存？

任一項不通過就先修再交付。維護多個版本時，另跑版本比對（下段），逐一判斷差異是刻意或漏改。

```sh
python scripts/compare_versions.py A.pptx B.pptx
```
逐頁列出文字與數字差異，忽略排版與斷行。exit 0＝相同，3＝有差異。只提醒，不判定對錯。

`qa_engine.py` 報告的 `triage` 欄：`action` 逐條列出需處理項目，`minor` 依規則合併並附頁碼。先看 `action`。

## Preferred engineering route (optional dependencies)
For new decks follow SKILL.md §6A: compiler first (`pptx_compiler.py` from a structured spec), with a recorded Hybrid or Direct path only when the compiler cannot express a needed feature. Native objects through any path; PptxGenJS is acceptable only on the Direct path when recorded. Use Python for calculations and geometry or authorized vector/illustration assets as needed. For existing decks use preservation-aware tools (python-pptx or targeted OOXML are candidates); do not round-trip unsupported elements blindly. Read scripts/README.md for tested layout primitives, token validation, explicit-line measurement, native single-series bars, connectors, render pipeline and visual diff. Establish custom tokens for each project, keep intentional sizes compact, and do not use helper defaults as an aesthetic template. Measure the final inner text bounds; approximate measurement does not replace actual render. Geometry warnings apply only to supplied rectangles. Verify chart labels, order, values, axis and editability. Compare protected pages using structural and pixel evidence in the same environment; neither alone is sufficient. No automatic install or dependency requirement.

## Optional objective inspection
Run `python scripts/inspect_pptx.py deck.pptx` from the skill directory with Python 3.9+; no third-party Python dependency. It reports slide-order native text, direct run font and size declarations, chart text declarations, picture and graphic-frame counts, missing explicit attributes and package relationships. It does not resolve all inheritance, themes, chart defaults, shape transforms, or rendered fonts. Its counts are partial evidence, never an automatic compliance PASS. Use `--before original.pptx --protected 1,3` to compare ordered slide XML bytes and reachable internal dependency fingerprints; also compare text sequences. Byte changes are review signals, not proof of visual change; byte equality does not establish rendering equivalence on different environments. External links are not fetched. Review output locally; text can contain private content. See scripts/README.md. Use available environment render tools to render the final artifact; never require a specific vendor. If a renderer is absent, mark rendering NOT RUN. Do not assume LibreOffice rendering equals PowerPoint or projector output. Verify final page count, inspect all pages individually, and inspect a montage for rhythm. Automated geometric warnings need visual adjudication because intentional overlap is possible.

## Critique and revision
Review page message, semantic accuracy, alternative representation, optical craft and expressive opportunity; review deck narrative, density, repetition and consistency. Record Before / After / Why for material issues, location, severity, protected scope and evidence. Critical: factual errors, lost essential content, unauthorized edits, unusable artifact, rights/privacy violations. Major: unreadability, semantic distortion, hard constraint violation, essential editability failure, material art-direction mismatch. Minor: limited spacing or optical defects. Opportunity: a better design without a current defect. Compare materially different options when beneficial, not fixed color variants; choose by information gain, artistic relevance, scope and production feasibility. Fix Critical/Major before claiming full acceptance; refine minor issues and meaningful opportunities within scope. Stop if further work adds no meaningful improvement; disclose unresolved issues. Re-render affected pages and recheck protected items; global changes require deck-wide review. Prior evidence is invalid for affected checks.

Refinement: only specified type/space/alignment. Local redesign: specified pages, preserve overall direction and other pages. System adjustment: specified shared style, recheck whole deck without rewriting copy. Full redesign: new direction only as authorized; content authority remains independent. Never overwrite originals or expand scope to repair an unrelated defect. Compare protected page order, text, notes, relevant objects and render results; if unavailable disclose. Critique-only never edits.

## Delivery and learning
Record artifact/version, source/version, authority, tools, G1–G4 check status with evidence, issues/fixes and final path. PASS means performed and supported; FAIL means observed nonconformance; NOT RUN means missing/unperformed evidence; N/A requires reason. No weighted score can cancel a hard failure. Partial structural evidence is not full G4. Deliver usable work and disclose missing checks, substitutions, trade-offs and unresolved defects. Do not claim user acceptance or successful installation without evidence.
Classify feedback as global, contextual, project or quality. Update long-term preferences only on explicit confirmation and actual durable write; retain original feedback, scope, version and verification. Ambiguous feedback stays project-local. Quality defects become regression cases, not taste rules. Custom profiles, artifacts and feedback stay private. Do not publish or send to external tools without authorization.

## Evaluation candidate update
Run scripts/audit_deck.py on the final PPTX and page PNGs if available; review all flags, including rounded shape candidates, small text, repeated media and vertical mass. Record unresolved checks; rerun after repairs. No script replaces G1–G4 or visual inspection.

## Operational notes
- **Rendering command:** use `python scripts/render_deck.py render deck.pptx out-dir`. It finds `libreoffice` or `soffice`, uses a fresh temporary LibreOffice profile, and points fontconfig at the system config so user-installed fonts are visible. Calling `soffice` by hand with a relative path or a profile directory inside the work folder has hung or failed in tests (4R-C control sessions lost 10-15 minutes). If you must call it directly: absolute input path, `-env:UserInstallation` pointing at a new temp directory outside the work folder, and `FONTCONFIG_FILE` set.
- **CJK / Latin spacing:** LibreOffice inserts a small space between CJK text and Latin letters or digits at render time even when the PPTX text has none. This is a renderer behaviour, not a file defect; do not "fix" it by editing the text. PowerPoint and Keynote were not tested here; verify there before judging spacing.
- **Font substitution:** `qa_engine` fails the render check when a family declared on visible text is missing from the rendered PDF (`render_font_substitution`).
- **Chart text:** `typography_engine` inspects chart XML. UNKNOWN is reported only for elements whose size or visibility the XML does not fix (for example a possible auto title). Renderer defaults in PowerPoint are still not proven.
- **Side balance:** `side_balance_candidate` (Minor, pages 2+) flags a page whose content hugs one side (left and right margins differ by 15% of the width or more) or whose side-by-side text and figure/table have vertical centres differing by 5% of the height or more. It reproduced the two pages the user rejected in the CULT pilot and the 'text sits high next to the table' pages in the ACAD pilot. Fixes: vertically centre the text block against the figure or table (compiler `valign`), rebalance column widths, or centre the whole content group. Covers and deliberately asymmetric pages may trigger it; inspect the render. Thresholds come from three pilot decks only.
- **Balance signal:** `body_balance_candidate` is Minor; it is a contrast-mask signal and over-reports on tables and text pages.
- **PDF from PowerPoint:** the Export dialog's default "Best for electronic distribution and accessibility (uses Microsoft online service)" renders in the cloud: the deck is **uploaded to Microsoft**, and the PDF came back with Calibri and MS-Gothic instead of the declared font. Never choose that option for private or unreleased material. Export with "Best for printing" (local), or produce the PDF through the LibreOffice route in `render_deck.py`, and run `pdffonts` on the result: the declared families must appear, otherwise record `render_font_substitution`. A local export of the test deck embedded GenSenRounded2TW-B and -R. If a sandboxed PowerPoint asks for folder access to save a file, that is the user's decision, not the agent's.
- **SVG fallback after a PowerPoint re-save:** PowerPoint for Mac keeps the SVG and the GIF/PNG bytes unchanged when it re-saves a deck, but removes the PNG fallback of the SVG picture, so viewers without SVG support show nothing. `qa_engine` reports `svg_without_png_fallback` (Minor, REVIEW). Deliver the compiler output as generated, or re-verify and re-add the fallback after a re-save. The compiler now writes each picture's placement `purpose` as its alt text (previously the file name, for example `image.png`), so state in `purpose` what the picture shows; `qa_engine` reports `generic_alt_text` (Minor, REVIEW) when alt text is empty or a file name, which also catches Direct Production decks. PowerPoint opened and re-saved a deck with a fade transition and a fade entrance animation without repair and kept both; the Skill still defaults to static pages.
- **Negative-value scan:** the scan runs per chart and reports the page and object; a failure on one chart does not skip the others.
