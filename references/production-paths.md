# Production paths

> 本檔的風格與偏好條款是預設值，任務要求或自訂 profile 可覆寫；事實、權限、保護項目與驗收要求仍屬 Core。

Compiler-first, not Compiler-only. Use Compiler for new decks within its supported subset. Check support up front, rather than attempting a knowingly invalid compile. For isolated unsupported pages or objects, prefer Hybrid. For a broader required feature/composition gap where Hybrid cannot faithfully express the deliverable, select Controlled Direct. For existing decks, use preservation-aware editing; never rebuild unmodified pages. Record the concrete reason, tools and evidence. The route does not waive an active rule or a necessary quality check.

| Path | What it is | Typical use |
|---|---|---|
| **Compiler** (default) | New deck authored as a deck-spec (version `deck-1`) and built with `workflow.py build` / `pptx_compiler.py`. Source snapshots, hashes, geometry, data checks and QA binding come with it. | New native decks whose pages, charts, tables, diagrams and assets fall in the supported subset. |
| **Hybrid** | Compiler builds the supported pages/objects; specific pages or objects the compiler cannot express are produced directly (python-pptx, PptxGenJS or OOXML) and merged, or the compiled deck is then edited with a preservation-aware editor. The compiled original is kept untouched; each page is labelled with the path that produced it. | One or two special layouts or objects in an otherwise supported deck. |
| **Direct Production** | The whole deck, or an existing deck, is produced or edited with python-pptx, PptxGenJS or OOXML. | The compiler's feature limits, the composition freedom the page needs, or protection of an existing deck (the compiler does not edit existing decks, and must not rebuild them) make it unsuitable. |

For authorized new B/C python-pptx Direct projects, prefer [Controlled Direct Production](controlled-direct.md) to reuse shared authoring controls without a full deck specification. It does not change the permitted reasons below or replace existing-file preservation. Other native tools must meet the same source/protection/visual QA contract with independently verified methods; do not claim unsupported API or automatic enforcement parity.

## When an alternative path is acceptable
Use Hybrid or Direct when at least one of these holds and you can name it concretely:
1. **Feature limit** — a required object or behaviour is not supported (name it, e.g. "per-point label colours", "free-form annotation layer", "unsupported chart type").
2. **Composition freedom** — the page's composition needs placement or structure the geometry engine cannot express without distorting the design.
3. **Existing-deck protection** — revision or critique of an existing deck; protected content must be edited in place.

Convenience alone ("the spec is tedious") is not a reason to leave the compiler. Do not choose a route that cannot meet a necessary rule merely to reduce effort. Supplement the missing control or choose another suitable route; if it cannot be verified, report the candidate as incomplete rather than approved. If setup cost is the obstacle, use `scripts/spec_builder.py` first and report the friction (see below).

## Check the compiler's supported list before choosing an alternative
Before recording `compiler_unsupported`, check this list and `scripts/README.md`:
- Supported: chart types bar, line, stacked (percent or absolute), scatter; `data_labels`/`label_number_format` (not scatter); `style.highlight` (single-series bar) and `style.highlight_series` (multi-series, stacked); tables (plain or filled, per-column alignment); diagrams with process/hierarchy/network/research-model, directed `flow` edges without labels, and `to_edge` for an edge that points at another edge's midpoint; text `valign`; SVG and GIF placement; declared `intentional_overlaps`.
- Diagrams draw 2.5 pt outlines and connectors glued to node connection sites (movable in PowerPoint). Not supported (valid reasons for Hybrid or Direct): custom error bars or confidence-interval whiskers on native charts, uncertainty encodings, existing-deck editing, video or interaction, curved or multi-segment connectors, per-point label colours.
A reason that names a feature on the supported list is an invalid reason; re-check before recording it.

## What must be recorded
Write a production-path record (JSON) and check it with `python scripts/production_path.py record.json`:
- `path`: `compiler`, `hybrid` or `direct`.
- For hybrid/direct: `reason`, `selection_basis` (feature_limit / composition_freedom / existing_deck_protection / other) and `compiler_unsupported` — the specific unsupported features or limitations.
- `tools`: every tool actually used, each with name, version (or `unknown`) and purpose.
- For hybrid: `pages_by_path` listing which pages came from the compiler and which were produced directly.
- `checks`: `sources`, `fonts`, `content_protection`, `render`, `g1`, `g2`, `g3`, `g4`, each `PASS`/`FAIL`/`NOT RUN`/`N/A` with evidence (NOT RUN and N/A need a reason).
The validator checks completeness only; it does not perform or certify any check.

## Parity: no path removes a check
| Area | Compiler | Hybrid / Direct (still required) |
|---|---|---|
| Sources and rights | source snapshots and manifest hashes | a source list per page (data, calculation, file hash where files exist); asset provenance and rights; hash the originals |
| Fonts | `font_install.py preflight`, build gate | preflight, `typography_engine.py --check-fonts`, rendered-font check (`render_font_substitution`) |
| Content protection | contract authority; compile never edits protected content | `inspect_pptx.py --before original.pptx --protected …`; original kept; unrelated objects unchanged |
| Rendering | fresh render bound to the deck hash | `qa_engine.py deck.pptx --fresh-render dir` (omit `--spec`/`--compile-report` only because none exists; those checks are then NOT RUN, not skipped), `audit_deck.py --renders`, inspect every page |
| G1–G4 | `qa_review.adjudicate` bound to artifact and report hashes | the same, using the QA report produced for the final deck |
The QA report for a Direct deck has no compile report or spec, so checks that depend on them are NOT RUN. Record that; do not silently drop them.

## Reducing setup cost (so the compiler is not bypassed for convenience)
A compiler deck needs source snapshots, a manifest of hashes, explicit rectangles and asset records. Reduce that work with these helpers instead of bypassing the compiler.

Available:
- `scripts/spec_builder.py`: writes snapshots, hashes the manifest and assets, copies context into information objects, defaults page canvas/margins, and emits `deck-spec.json` in one call.
- Compiler gaps closed: data labels, per-point emphasis, plain tables, `valign`, edge-to-edge diagram arrows; declared text-over-image overlaps documented; `measured_height` documented as optional and author-supplied.

Not done (candidates, in suggested order; none measured yet):
1. Default region templates (title/body) so simple pages need no explicit rectangles.
2. Measured text heights from the resolved font file instead of a heuristic.
3. An outline-to-spec scaffold (outline plus data files in, deck-spec out).
4. A timing comparison (time to first valid build per path) before claiming any saving.

## Illustration pages
`FlatDeck` and asset-library output is Controlled Direct (`compiler_unsupported`: separately movable illustration objects). A deck that combines them with compiled pages, by `merge_decks.py` or `open()`, is Hybrid.
