# Claude for PowerPoint

> 本檔的風格與偏好條款是預設值，任務要求或自訂 profile 可覆寫；事實、權限、保護項目與驗收要求仍屬 Core。

Claude for PowerPoint is the fifth deployment target. Its adapter consists of a manual native-app workflow and an external structural verification helper. Use the same Personal Taste, Editorial Engine, Compiler, production paths and G1–G4 as the other targets.

## Account and activation

Anthropic lists the Office add-ins on paid Claude plans. Enable Skills and code execution/file creation in Claude; organizational policy can control these capabilities. With authorization, upload the same ZIP through Claude's current Plugins interface or the legacy Customize → Skills interface and enable it. In PowerPoint, sign in to the same account, type `/` in the sidebar and look for the enabled Skill, then test both the listed command and a natural request. Record the actual displayed name and client version. Treat code execution, filesystem access, fonts and rendering in the add-in as UNKNOWN until observed on that setup. Its access to the open document does not establish access to an external file or Python runtime.

- [Use Skills in Claude](https://support.claude.com/en/articles/12512180-use-skills-in-claude)
- [Claude for Microsoft 365](https://www.claude.com/claude-for-powerpoint)
- [Create custom Skills](https://support.claude.com/en/articles/12512198-creating-custom-skills)
- [Agent Skills frontmatter](https://agentskills.io/specification)

## Choose the shared production path

| Task | Procedure |
|---|---|
| New deck | Start with the Compiler when it can represent the task. If it cannot run in the add-in, use an authorized external runtime and open the resulting PPTX in PowerPoint. Use native authoring for an approved Controlled Direct case, or for the documented local exception in a Hybrid case. |
| Redesign | Freeze the original and create a distinct working copy. Record content/visual authority and identify approved slides and objects. Apply revisions to the copy using preservation-aware Direct. |
| Local refinement | Follow the same copy workflow and identify exact editable object IDs. Preserve finalized text, data, theme and out-of-scope objects. Stop and request a narrower or independently validated workflow if the app saves extra changes. |

For redraws that need added shapes, new slides, chart dependencies or master changes, the current automated comparator cannot certify preservation. Document and verify those authorized changes with independent structural, visual and source evidence. The helper covers existing top-level text/shape, picture, graphic frame and connector objects within fixed slide parts.

## Preserve and verify

1. Record source SHA-256 before opening, make a separate copy, and verify identity. Use `scripts/inspect_pptx.py` or OOXML to identify actual slide parts and shape IDs. Slide part numbers need not match visible slide order.
2. Freeze the approved scope externally. Example JSON with placeholders to replace:

   ```json
   {"source_sha256":"PRE_EDIT_SHA256","slides":{"ppt/slides/slide1.xml":["2"]}}
   ```

3. Edit only the authorized objects in the copy. Save separately. From a verified shell run:

   ```sh
   python scripts/powerpoint_adapter.py original.pptx revised.pptx scope.json > preservation.json
   ```

   The helper checks that every non-authorized package part is byte-identical, that slide XML outside authorized objects is unchanged, and that authorized objects still occupy their original positions with the same IDs and object types. A PowerPoint save can update protected metadata or normalize XML; record the result and investigate each difference. Structural PASS also requires an observed canonical XML change inside an authorized object. An XML declaration change by itself fails the check. Structural PASS is limited to this comparison.
4. Validate the shared production path record and compare actual copy to source via the Editorial Engine. Export signed-off input and output copies through the same PowerPoint renderer. Use `native_render.py` for candidate QA ingestion and `render_deck.py compare` for rendered differences. Review all protected regions, any overlap of changed objects with them, target-app editing, and G1–G4. Require playback evidence for applicable animation.
5. Retain version/account eligibility without sensitive IDs, discovered Skill name, path record, before/after hashes, permissions, source/readback evidence, PDF/page hashes and independent gate results. Treat unavailable mandatory observations as NOT RUN with a reason.

## Isolated first device run

Use the five-page Compiler fixture as the common engineering control. In a test account or approved project, also test a three-slide new deck, a copied deck redesign with fixed content, and a one-object refinement. For each, record whether the shared scripts ran in the add-in or externally. Compare one deliberate out-of-scope edit as a negative test. An unauthorized upload or an edit to the original is outside this flow.
