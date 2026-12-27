# Cross-platform runtime configuration

> 本檔的風格與偏好條款是預設值，任務要求或自訂 profile 可覆寫；事實、權限、保護項目與驗收要求仍屬 Core。

## One distribution; environment-specific capability

Keep the complete `personal-ppt-design/` directory and the same package version on each surface. The canonical design rules, profiles, Editorial Engine, Compiler, route policy and G1–G4 standards do not fork by provider. The environment adapter is a diagnosis and evidence contract; it is not a second compiler, second design system, substitute skill or reason to bypass protections.

For a task involving a new environment, changed Python/renderer/fonts, or a different device, confirm the active package and run from its root with that environment's interpreter:

```sh
python scripts/workflow.py verify-package
python scripts/platform_probe.py --target codex
```

Use target labels `codex`, `claude-code`, `chatgpt`, `claude`, `claude-powerpoint`, or `other`. They are declarative; the same observed dependencies must give the same tier regardless of the label. The probe checks real imports in subprocesses, distribution versions against the shared requirements, executable discovery and existing font preflight. It neither installs nor launches an authoring app; no source material is required. Exit 0 means full prerequisites detected, 3 partial capability, 1 invalid package; read the JSON rather than interpreting exit 0 as artifact approval. Optionally use `--out /path/to/new-report.json` outside the Skill directory. A report from another device or cloud session cannot establish current availability. If the platform cannot execute Python at all, record guidance-only manually, with reasons; do not fabricate the probe.

| Tier | Meaning | Production permission |
|---|---|---|
| Full prerequisites (`FULL_PREREQUISITES`) | Every shared module imports, dependencies match specified ranges, renderer binaries are found, and preferred-font preflight is AVAILABLE. | Eligible to test the shared Compiler and complete QA with this environment. Actual compilation, rendering, Office fidelity, skill activation and G1–G4 still require independent evidence. |
| Compatibility (`COMPATIBILITY`) | At least one shared module executes but a prerequisite is missing or uncertain. | Use executable shared modules where supported. Inspect exact task prerequisites. If Compiler is unavailable, seek another authorized compatible environment first; only an independently verified native alternative that respects production-path policy can produce a candidate. Never treat a missing dependency as a feature-limit exception by itself. |
| Guidance only (`GUIDANCE_ONLY`) | Shared executable tools cannot run, or no Python/runtime is accessible. | Apply canonical design/editorial guidance to planning or critique. Do not claim actual compiler or engine execution or final PPTX/visual QA. For artifact delivery, arrange a capable authorized environment or report the blocker. |
| Invalid package (`PACKAGE_INVALID`) | Package contents mismatch manifest. | Stop execution of Skill helpers; obtain the verified package. |

Do not silently reduce quality from full to compatibility. **The tier describes capability, not permission to change standards.** For example, `IMPORT_OK` on `editorial_text` only indicates lint/compare imports; native extraction still needs python-pptx. A found executable is not proof of successful rendering; a font available at preflight does not prove target-renderer font identity. Lack of pdffonts cannot be replaced by a visual guess. Do not install fonts or substitute families without the existing consent process. Use project-specific source/asset paths; do not hard-code macOS paths into canonical rules.

## Runtime dependency map

The single `requirements.txt` remains the distribution-level list. A minimal environment can run selected shared tools without installing everything. These are prerequisites, not separate versions of the engines:

| Capability | Requirements / evidence |
|---|---|
| Editorial JSON lint/compare, PPTX XML structural inspection, source/spec builder, production-path record, tokens | Python standard library and readable package/source. Native extraction adds python-pptx. |
| Geometry | jsonschema |
| Typography and font inventory | Pillow, fonttools; fontconfig or existing native font-inventory fallback. Run actual font preflight. |
| Information objects / native Compiler / Controlled Direct | python-pptx, lxml, jsonschema and shared module dependencies (Pillow, NumPy, defusedxml, fonttools); verify task-specific media and font requirements before authoring. |
| Assets / media | Pillow, NumPy, jsonschema, defusedxml; SVG and trusted PDF inspection/conversion may require CairoSVG, PyMuPDF and working native Cairo; exercise the relevant path with original media. |
| Render/QA | Python QA dependencies, working LibreOffice/soffice, pdftoppm, pdffonts; PyMuPDF for rendered font-span evidence where applicable. Final target Office behavior still requires target-app evidence. |
| Optional JS authoring helper | Node and PptxGenJS only when selected for an authorized native route; not a prerequisite for Compiler or full Python QA. |

On local macOS/Linux, create a venv **outside** the hashed Skill folder and retain its interpreter path. On Windows use an equivalent authorized venv, native tools, and explicit Python executable. Install only in that environment and only after permission. A network/DNS failure is a blocker, not permission to bypass the sandbox, fetch arbitrary mirrors, or use global installs.

```sh
# Run from a controlled local project with the verified Skill folder.
python3 -m venv .personal-design-venv
.personal-design-venv/bin/python -m pip install -r personal-ppt-design/requirements.txt
.personal-design-venv/bin/python personal-ppt-design/scripts/platform_probe.py --target codex
```

Windows equivalent: `py -3 -m venv .personal-design-venv` then use `.personal-design-venv\Scripts\python.exe` for the two Python calls. System renderer tools and fonts need separate permission and official sources. Cloud environments may be ephemeral, restricted to a managed interpreter, or have network/install limits. Use already available packages first, never assume system installation rights; record missing prerequisites.

## Platform deployment and activation

The following are deployment instructions, **not claims that an installation or activation test has been performed**. UI and eligibility may change; verify official docs and actual account settings on deployment. Do not upload the package to a third-party service, replace an existing installed Skill, or publish it without explicit authorization for that destination.

| Target | Deployment approach | Environment distinction |
|---|---|---|
| Codex | Copy full folder to a test project's `.agents/skills/personal-ppt-design/` where supported, or use current Skills UI. Keep an isolated comparison repo and start a fresh session. | Local or cloud Codex runtime; run probe in the actual shell. |
| Claude Code | Copy full folder to an isolated project's `.claude/skills/personal-ppt-design/`; start fresh, verify loading. | Local shell or Claude Code cloud session; probe separately for each. |
| ChatGPT | On eligible accounts with Skills controls, use the supported upload workflow with the same ZIP. In an unsupported project, use the same canonical instructions and make referenced files readable; record this as manual guidance, not verified activation. | Desktop execution and managed cloud containers differ. Confirm script access, Python and renderer separately; do not infer support from product name. |
| Claude for PowerPoint | Enable the same Claude account Skill and follow the [add-in adapter](claude-powerpoint.md). | Host shell and add-in capabilities are independent. An external shell probe leaves in-app capabilities UNKNOWN. |
| Claude | Use the current custom Skill/plugin upload workflow with the same ZIP if enabled. Code execution must be available for scripts; verify in a fresh conversation. | Managed tool execution, dependencies and font/render access vary. Run probe in that environment, not on a different device. |

For authorized isolated local test projects, the stdlib helper stages the **same** verified directory instead of maintaining provider-specific copies:

```sh
python scripts/stage_skill.py --target codex --project /existing/isolated/codex-project
python scripts/stage_skill.py --target claude-code --project /existing/isolated/claude-project
```

It copies only into the new project-scoped Skill location, checks hashes on both sides, refuses an existing installation or symlink and records activation NOT RUN. The helper does not create projects or upload to cloud accounts. Start a fresh session in each target separately and verify actual discovery.

Official deployment references:
- OpenAI Skills in ChatGPT: https://help.openai.com/en/articles/20001066-skills-in-chatgpt
- OpenAI Build Skills: https://learn.chatgpt.com/docs/build-skills
- OpenAI CLI installation directories: https://developers.openai.com/api/reference/cli
- Claude Code Skills: https://code.claude.com/docs/en/skills
- Claude Custom Skills: https://support.claude.com/en/articles/12512180-use-skills-in-claude
- Claude Skills requirements: https://support.claude.com/en/articles/12512176-what-are-skills

## One acceptance contract per platform

For each authorized target, record package SHA-256/version, platform/session identity (non-sensitive), actual interpreter, probe summary, and tested task scope. Then:

1. Confirm actual skill discovery/activation in a fresh test session; distinguish explicitly supplied manual guidance from automatic discovery. Keep baseline and comparison repos isolated; check whether each can see `personal-ppt-design`.
2. Run the same source-bound representative task(s). Include a supported native Compiler case; test Hybrid/Controlled Direct only for actual feature/composition gaps; use a protected-existing-deck case for preservation. Do not manufacture unsupported requirements to force a route.
3. On every artifact inspect native editable objects and actual render. Use source evidence, editorial protected-copy/readback, typography and final QA as described in the shared policy; record G1–G4 independently. For a missing tool, use an independently verified equivalent where scope permits; a missing necessary check stays NOT RUN.
4. Record elapsed time, attempts/regenerations, manual interventions, and tokens only when observable. Keep exact inputs, tool versions and results in the isolated working directory. No speed or aesthetic improvement claims without comparable evidence.

A platform is not certified just because the ZIP imports, the script starts, or the preflight reports full prerequisites. For a font or environment limitation, move to an authorized capable environment or deliver a clearly labelled incomplete candidate. Keep requirements, hashes, core policies and check semantics identical.

## Observed native export fallback

If LibreOffice is absent or fails, preserve the failure evidence. The target application (for example, local Microsoft PowerPoint) may export a static PDF of the exact unchanged PPTX; do not use cloud conversion for confidential decks without permission. Record the source SHA-256 **before opening/export**, export all slides in slide-sized pages (not handouts), and verify source bytes afterward. If the file was saved or changed, begin again with the new frozen source. Record actual application/version, export mode, actor/session and known limitations. Use the common QA code, not a new acceptance path:

```sh
python scripts/native_render.py deck.pptx local-export.pdf new-evidence-dir   --expected-deck-sha256 PRE_EXPORT_SHA256   --renderer "Actual application and export mode"   --observed-export "Who observed the export, and how"   --spec deck-spec.json --compile-report compile-report.json
```

Omit spec/report only if actually unavailable. This requires PyMuPDF, python-pptx, the shared QA dependencies and Poppler. It refuses a changed deck, different PDF page count/aspect ratio, incomplete rasterization or existing output. It records the PDF hash, page-image hashes and external export attestation, then invokes the existing QA engine; 1 = FAIL, 3 = review required. Metadata and hashes do not independently prove PDF origin or slide order. Match every rendered page to source and inspect typography, glyphs, objects and design at readable scale. PDF cannot establish animation playback or complete native-object behavior. All mandatory G1–G4 and font standards remain in force. A detected font replacement remains FAIL, not permission to change the family. When neither native nor automatic rendering is available, mark unperformed checks NOT RUN.

Font inventory and renderer identity are separate. Use exact confirmed font-family names rather than assuming locale aliases or PostScript face names work. When an app was already open during installation, a safe restart and newly exported font fixture may help distinguish stale registration from other causes; never close unsaved work. If the target app substitutes a preferred family, diagnose app registration and compare rendered fonts again; obtain specific authorization for any alternate family.
