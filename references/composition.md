# Composition and design craftsmanship

> 本檔的風格與偏好條款是預設值，任務要求或自訂 profile 可覆寫；事實、權限、保護項目與驗收要求仍屬 Core。

Read for layout creation, redesign or critique. Respect the current content/visual authority and active profile. Use information-design.md to determine what relationships the composition must communicate; art-direction.md defines the shared project language.

## 1. Start with hierarchy, not containers
Identify the page's main message, supporting evidence, context, and necessary qualifications. Decide what the reader should notice first, next and last. Allocate area, position, scale, weight and contrast to those roles. By default, use restrained numeric emphasis and shared deck-wide type sizes; do not repeatedly use oversized percentages or KPI figures as focal points. Prefer placement, weight, proximity, charts and whitespace. Reserve exceptional numeric scale for a genuinely decisive claim. A number is not automatically the main message; equally important values may deserve equal treatment. Keep units, labels and qualifications close to the claims they explain. Do not introduce arrows, numbering or visual rankings where none exists.

Build an open composition using alignment, proximity, typography and deliberate negative space. Group related items more tightly than unrelated groups. Do not replace every card with a horizontal rule. Use a boundary only when it clarifies a real grouping or relationship and is permitted by the profile. Repeated containers, side-accent cards, rounded containers and floating shadows are avoided by default. Do not disguise them as panels or callouts. Retain authentic interface screenshots as source evidence, not as a layout vocabulary.

## 2. Establish a flexible grid
Define safe margins and recurring alignment axes based on the canvas, text roles and information density. Align related baselines and consistent edges; choose column widths from actual content rather than a prescribed column count. A grid is a coordination system, not a set of identical slots. Let illustrations, charts and text occupy different spans as needed. Use optical correction when mathematical alignment appears visually wrong (e.g. a circle or letter with an irregular visible edge); inspect the actual render. Preserve useful asymmetry without forcing every page off center. Symmetry is appropriate when the information is genuinely balanced.

## 3. Choose composition by information role
| Need | Consider | Check |
|---|---|---|
| Clear definition or argument | Single text axis, paragraph with evidence | No decorative substitute for missing substance |
| Parallel categories | Open columns or aligned rows | No invented order; enough inter-group space |
| Comparison | Shared baseline, aligned labels or matrix | Comparable units and clear differences |
| Key finding with support | Dominant finding plus secondary evidence | Dominance justified by page purpose |
| Concept with explanation | Asymmetric text/image layout | Image adds meaning; adequate text area |
| System or research model | Relationship-led spatial arrangement | Accurate edges, directions, boundaries |
| Dense reference material | Structured table or appendix | Readable at intended viewing scale |

These are choices, not templates. Avoid forcing a centered heading and identical columns on every page. Do not use a huge single statement as the default; preserve required supporting information. A deliberate quiet page may be appropriate for a transition, not merely because content was removed.

## 4. Refine proportion and spacing
Set the main visual scale relative to its role, then size supporting material. Inspect the distribution of visual weight, including dense text, saturated colors and dark shapes. Align text to meaningful visual edges; use consistent gap relationships rather than equal distances between all items. Check visual balance at full size and thumbnail size. Avoid arbitrary empty corners, cramped areas, overly tight text, ornamental lines, gratuitous gradients and redundant icons. An intentionally empty area is not a defect. If content does not fit, adjust widths, group placement and (where authorized) page division or wording before shrinking everything.

## 5. Critique and repair
Ask whether a reader can identify the main message and follow the intended order, whether grouping reflects semantics, and whether the layout would still work without decorative containers. Inspect optical alignment, image crop, text overflow, overlaps, and readable label distances. Check that hierarchy is visible without relying on color alone. Compare the whole deck for excessive repeated compositions; change only where variation helps. Fix within scope; do not edit protected text to solve layout problems. A local refinement must not alter unrelated pages. See production-qa.md when implemented for gate evidence and revision controls.

## Evaluation candidate update
Plan title and main content region independently before placing elements. Compare visual mass across both axes after render; do not simply stack from the top or mechanically center. Use contentRegion/alignBlock when useful. Audit signals trigger visual review, not automatic relocation.

## Text over images
Text placed over an image is allowed when declared. Add `intentional_overlaps` to the page specification, e.g. `{"ids":["photo","caption"],"reason":"caption on photo with dark scrim, contrast reviewed"}`. Undeclared overlaps are `overlap_candidate` and block compilation; declared ones become a REVIEW `intentional_overlap`. The engine does not measure contrast against the image: review it on the render (G3) and keep text at or above 20 pt.

## Table pages
- **Table only** (apart from the title and a source/caption line below it): centre the table horizontally in the content region. Do not leave it hugging one side with the other side empty.
- **Table with explanatory or other text**: give the table one side and the text the other, sized so that together they balance the page; do not stack a small table in a corner under a large blank area. Compare the two blocks' visual weight, not only their widths.
- A bottom-line conclusion (editorial.md, "Titles and conclusions") is a short bold or accent line under the table or content group and is treated like the source/note line: it does not make the page a table-with-text page. The QA table-only check treats a short line below the table (one or two paragraphs, at most 80 characters) as a source or conclusion line and still checks that the table is centred; longer text below the table is treated as body text and the check is skipped. It cannot tell a conclusion from a source line, and does not need to: both leave the page table-only.
- "Table only" excludes a title, a source or note line placed below the table, and nothing else; a heading or paragraph beside or above the table makes it a table-with-text page.
- QA flags the first case as `table_only_page_alignment_candidate` (REVIEW, Minor). The second case is judged by reading the render; the existing page-balance signal is only a hint. `spec_builder.Deck.centered(width)` returns the x position that centres a block.

## Side-by-side pages
When a page places text beside a figure, chart or table, align the text block's vertical centre with the figure's (use `valign` middle) or align the top and bottom edges; never leave the text hanging from the top of a taller figure. When the content group is narrower than the safe region, centre the group horizontally or widen it; do not leave an empty strip down one side. The `side_balance_candidate` QA signal checks both.
