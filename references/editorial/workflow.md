# Editorial workflow

> 本檔的風格與偏好條款是預設值，任務要求或自訂 profile 可覆寫；事實、權限、保護項目與驗收要求仍屬 Core。

Use for authorized presentation copy creation, editing or critique. Consult [existing editorial guidance](../editorial.md), [editorial defaults](../../profiles/zh-tw-editorial.md), and consult [defect taxonomy](defect-taxonomy.md) when diagnosing problems. Authority A/B/C and protected objects remain binding. Do not rewrite finalized text under a visual-only task.

## Think, edit, adapt, verify

1. Establish reader, medium (live/self-reading/dual), purpose, source/version and page role. Trace consequential claims to actual evidence, values, units, scope, uncertainty and limitations. Decide information hierarchy and argument before layout. Do not invent missing information.
2. Develop the authorized content. Address why/how/conditions/implications only when useful and supported. Avoid an imposed story arc, forced counts, filler headings, generic slogans and repeated page claims. Separate evidence, interpretation, hypothesis and expected benefits.
3. Make a distinct editorial pass on meaning, tone and concrete expression. Verify whether each sentence serves the purpose. Keep necessary technical terms and intentional rhetorical language. Remove needless lead-ins and modifiers only where they add no information.
4. Adapt to the medium: information slides often benefit from keywords, labels, short phrases, lists, charts or tables; full sentences may be appropriate for explanations, conclusions, context or self-reading. Do not impose a word quota or a fixed layout. Maintain short topic-label titles and optional bottom-line conclusions per the editorial defaults. Required qualifications remain visible with the relevant claim. Notes may hold supporting, not interpretation-changing, details.
5. Compare the proposed text to the source and authorization. Preserve locked text, order, numeric values and evidence; retain limitations. For claims without evidence, mark unknown or use appropriate qualified phrasing. No changes just to evade AI detection; no AI authorship score.
6. After layout, compare the actual final artifact and approved content, review visual context, check chart/table labels and all applicable G1/G2. Use the existing G3/G4 process too; content/design are separate authority axes. Record unresolved checks and distinguish self-review from independent evidence.

## Candidate lint and protected-text check

The local helper is read-only; it never edits copy and never makes network calls. See scripts/README.md and examples/editorial/content-view.json for command syntax and fields. Reuse the existing task contract and source map; do not require a parallel hand-authored contract. The lightweight view holds stable block IDs, page IDs, role, text, locked status, source IDs and explicit A/B/C content authority. Bind extraction IDs to actual source/approval records where possible; text extraction alone does not establish source claims or locks.

- Lint candidates (E01/E04/E05/E06/E08) have exact character locations. Investigate, confirm or clear them in context. Metrics describe text quantity; they are not aesthetic thresholds.
- No automatic title wording checks; source/unknown/title roles excluded from phrase scans. Assign unknown roles deliberately (custom PPTX text boxes are undecided). The example term dictionary is deliberately limited and optional; do not auto-convert quotes, official names, technical language or locked copy.
- Compare only supplied stable block IDs, exact text, page IDs and relative order; explicit locks and authority A are enforced for supplied blocks. Do not infer full protected-page integrity. After native editing, use existing inspect_pptx and G1–G4 evidence to check actual file, dependencies, and complete protected scope.
- Limitations: extraction covers native slide text and tables, not charts, notes, masters, SmartArt, imagery or visual reading order. Inspect those separately when relevant. Lint does not verify claim accuracy, quantitative qualifiers, structure, semantic fidelity, naturalness or whether wording actually violates a style preference. No overall PASS from the helper.
- Keep original artifacts and candidate/review records distinct. Use CANDIDATE, CONFIRMED, CLEARED, UNKNOWN or NOT RUN with reasons. Do not label the author's self-review as independent. A complete record is not proof of quality.

## Context strategies (not fixed styles)

Academic: use precise variables, methods, actual findings and qualifiers; avoid overstated causality. For slides show short method/limitation labels when they communicate enough, with explanatory sentence where needed.

HR / professional: present measured changes, comparisons, units and decision context. Avoid vague value claims and ceremonial wording; preserve uncertainty and actionable scope.

Culture / artistic: express topic, materials, purpose and relationships; allow narrative and intentional metaphor where supported by the setting and purpose. A proposal, wall label and promotional guide can appropriately differ.

Product / project: name behaviors, capabilities, actual implementation and limits; distinguish plans from results. Avoid advertising language when the reader needs evidence.

These strategies guide selection, not one style per deck; repeat relevant terminology where precision requires it. See the example library for alternatives and reasons.
