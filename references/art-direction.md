# Art direction and project visual language

> 本檔的風格與偏好條款是預設值，任務要求或自訂 profile 可覆寫；事實、權限、保護項目與驗收要求仍屬 Core。

Use when establishing or revising a deck's visual identity. Treat preferences as scoped rules, not fixed templates. Visual authority V2 preserves the established direction; V3 only repairs requested details.

## 1. Derive intent from the task
Identify what the work is about, whom it serves, how it will be read, what kind of information it contains and what atmosphere supports the message. A technical project serving daily life may benefit from human-centered editorial illustration rather than a generic technology aesthetic. A research report may be understated or expressive depending on evidence and audience. Avoid choosing a look from the industry label alone.

Select a concise visual intent (e.g. precise and calm, warm and culturally grounded, clear and approachable). Translate that intent into observable decisions, not a brand name or a mood word alone. Consider alternative concepts for a high-impact cover or major change; select based on content fit, legibility, distinctive expression, profile constraints and feasible production. Do not force a preliminary approval round.

## 2. Establish a coherent visual system
Maintain a small project-specific set of decisions. A brief internal record is enough; no separate deliverable required.

| Role | Decide |
|---|---|
| Background and surface | Light/dark roles by page function and applicable profile |
| Color | Primary, accent, neutral, semantic categories; contrast on actual background |
| Typography | Heading, body, numbers, labels; selected families and weights |
| Grid | Margins, recurring alignment axes, spacing relationships; allow content-led variation |
| Imagery | Subject, medium, shape language, detail, perspective, palette, cropping |
| Information graphics | Line, node, data and annotation conventions with consistent semantics |
| Rhythm | Variation in information density and composition; optional recurring motif |

A shared system is not a repeated page template. Use a hierarchy of roles rather than assigning every slide the same layout, equal columns or identical visual weight. Repeated elements should serve a stable function. Coordinate illustration and chart palettes without changing data semantics.

## 3. Color and imagery decisions
For professional presentations use the profile's preferred color families and restrained palette; exact hues remain project decisions. Distinguish background, text, primary, accent and semantic color roles. By default establish a restrained type scale, normally at most three intentional nominal sizes across the deck; avoid a recurring hero-number motif. Emphasis is limited to important information; not every page needs accent color. Avoid overly pale low-contrast text and excessively saturated large areas. If data categories or mandated branding conflict with a default restriction, do not invent an exception; follow explicit current requirements and flag unresolved conflicts. Content pages stay light by default; only permitted page types may use deep or primary backgrounds. Necessary data labels and sources are not decorative navigation.

Use a consistent image language, not identical imagery. Define subject, role, geometry, texture, line weight, perspective and density according to topic. Do not default to icons or generic AI imagery. Any graphic must have a clear information function by default; unapproved artistic exceptions remain unapproved. For personal/art contexts richer imagery may be suitable within explicit constraints. Authentic evidence must remain authentic. Generated or stock assets need a clear role and rights review. Do not copy a brand's proprietary layout, asset or token set as a shortcut. See visual-expression.md for asset creation.

## 4. Candidate directions, not presets
- An employee learning report: approachable typography and a restrained palette, meaningful charts or concept illustrations depending on the evidence.
- A research-methods report: clear structures, labels, precise models and sufficient methodological detail; visual expression supports rather than replaces evidence.
- A cultural travel project: topic-specific motifs, coherent illustration language and editorial rhythm; avoid turning all subsequent projects into the same palette or style.
- A technical architecture: legible relationship diagrams, explicit access boundaries and relevant screenshots; artistic direction may still come from the people or setting served.

These are original examples, not source cases or fixed profiles. Do not randomize composition or impose different styles on every page for novelty.

## 5. Critique the direction at deck scale
Check whether the visual intent is visible in actual compositions, not only the palette. Ask whether the selected style helps convey the topic, whether visuals are coherent without uniform layouts, whether there is an appropriate balance of restraint and expression, and whether a generic template could replace the design without losing meaning. Check profile constraints on every page; do not add forbidden containers, repeated rules, or decorative effects to solve an empty-space problem. When a direction is unsuitable, revise the design system only within visual authority. Keep protected content unchanged.

## 配色比較
- 比較或更換配色時，用本份簡報的封面、一張圖表頁、一張表格頁預覽（沒有的類型略過），最多四組，版面內容相同。
- 使用者給品牌色時以它為主色推出其他角色；品牌色不改，對比不足時只用在圖形，文字另用深色。
- 每組標出文字與背景對比值，低於 7:1 註明；由使用者選。
- `workflow.py palettes --preview` 只畫固定示意頁，以上步驟目前手動執行。
- 插畫風格可用，見[風格選擇](style-selection.md)；上文對情境插畫的限制適用於簡潔正式風格。未指定風格時預設用[扁平幾何插畫](illustration-flat.md)。
