import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from editorial_engine import compare, lint
from presentation_defaults import resolve
from production_path import CHECKS, validate


class PublicContract(unittest.TestCase):
    def test_style_settings_cannot_change_core(self):
        for key in ("authority", "source_integrity", "asset_rights", "skip_qa", "g4"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                resolve({key: False})
        record = {"path": "compiler", "tools": [{"name": "tool", "version": "1", "purpose": "build"}],
                  "checks": {k: {"status": "NOT RUN", "reason": "fixture"} for k in CHECKS}}
        del record["checks"]["g4"]
        self.assertEqual(validate(record)["status"], "INVALID")

    def test_authority_and_language_are_independent(self):
        block = {"id": "b", "page_id": "p1", "text": "軟件", "role": "body", "locked": False}
        view = {"locale": "en", "authority": "A", "blocks": [block]}
        self.assertFalse(lint(view)["findings"])
        view["locale"] = "zh-TW"
        self.assertEqual(lint(view)["findings"][0]["permission"], "REVIEW_ONLY")
        after = dict(view, blocks=[dict(block, text="軟體")])
        self.assertEqual(compare(view, after)["status"], "FAIL")

    def test_rendered_arial_face_and_substitution(self):
        from qa_engine import missing_rendered_families
        for name, missing in (("ArialMT", []), ("LiberationSans", ["Arial"])):
            with self.subTest(name=name):
                evidence = {"pages": [], "font_names": [name]}
                self.assertEqual(missing_rendered_families({"Arial"}, evidence)[0], missing)

    def test_rendered_font_identity(self):
        from qa_engine import compare_render_fonts
        cases = [
            ("思源黑體", ["思源黑體"], ([], [], [])),
            ("思源黑體", ["源泉圓體"], (["思源黑體"], [], ["源泉圓體"])),
            ("思源黑體", ["ABCDEF+SourceHanSansTC-Regular"], ([], [], [])),
            ("思源黑體", [""], ([], ["思源黑體"], [""])),
            ("", [""], ([], [""], [""])),
            ("未登錄字型", ["UnknownPS"], ([], ["未登錄字型"], ["UnknownPS"])),
            ("思源黑體", ["思源黑體", "源泉圓體"], ([], [], ["源泉圓體"])),
        ]
        for family, names, expected in cases:
            with self.subTest(family=family, names=names):
                result = compare_render_fonts({family}, {"pages": [], "font_names": names})
                self.assertEqual(result[:3], expected)

    def test_pdf_postscript_face_from_font_file(self):
        from qa_engine import compare_render_fonts
        inventory = {"Courier New": {"faces": [{"postscript_name": "CourierNewPSMT"}]}}
        evidence = {"pages": [], "font_names": ["CourierNewPSMT"]}
        self.assertEqual(compare_render_fonts({"Courier New"}, evidence, inventory)[:3], ([], [], []))

    def test_project_font_inventory(self):
        from unittest.mock import patch
        from font_install import selected_preflight
        def lookup(name, rows):
            return {"status": "AVAILABLE" if name == "Selected" else "MISSING"}
        with patch("font_install.inventory", return_value=[]), patch("font_install.resolve", lookup):
            self.assertEqual(selected_preflight(["Selected"])["status"], "AVAILABLE")
            self.assertEqual(selected_preflight(["Other"])["status"], "FONT_DECISION_REQUIRED")

    def test_review_gate_scope(self):
        from qa_review import GATES, adjudicate
        from qa_engine import digest
        report = {"artifact_sha256": "sample", "render_check": "NOT RUN", "findings": []}
        def review(rows):
            return adjudicate(report, {"artifact_sha256": "sample", "report_sha256": digest(report),
                                       "gates": rows})
        na = {"status": "N/A", "reason": "Written critique only", "reviewer": "Fixture",
              "evidence": "No new artifact in the brief"}
        with self.assertRaises(ValueError):
            review({gate: na for gate in GATES})
        with self.assertRaises(ValueError):
            review({"G1": {"status": "NOT RUN"}})
        pending = review({"G1": {"status": "NOT RUN", "reason": "Awaiting source"}})
        self.assertEqual(pending["not_run_reasons"]["G1"], "Awaiting source")
        report["deliverable_type"] = "critique"
        self.assertEqual(review({"G4": na})["gates"]["G4"], "N/A")
        self.assertEqual(review({"G4": na})["status"], "NOT RUN")

    def test_custom_minimum_through_compiler_and_readback(self):
        with tempfile.TemporaryDirectory() as td:
            project = Path(td)
            settings = project / "reading.json"
            settings.write_text(json.dumps({"minimum_pt": 16, "body_pt": 18, "diagram_line_pt": 1.75}))
            source = """
import json, sys
from pathlib import Path
from information_engine import DIAGRAM_LINE_PT
from pptx_compiler import compile_deck
from spec_builder import Deck
from typography_engine import audit
root = Path(sys.argv[1])
deck = Deck(root / "input", "Example Sans")
deck.page("index", [deck.T("index", "label", "Sample", [0, 0, 4, 1])])
spec = json.loads(deck.write().read_text())
report = compile_deck(spec, deck.root, root / "sample.pptx")
assert report["readback"][0]["status"] == "PASS_LOCAL_READBACK"
assert audit(root / "sample.pptx")["sizes"] == [18]
assert DIAGRAM_LINE_PT == 1.75
"""
            env = dict(os.environ, PYTHONPATH=str(ROOT / "scripts"), PERSONAL_DESIGN_DEFAULTS=str(settings))
            subprocess.run([sys.executable, "-B", "-c", source, td], check=True, env=env)

    def test_documented_package_dependencies_exist(self):
        self.assertEqual(ROOT.name, "personal-ppt-design")
        for path in ROOT.rglob("*.md"):
            for target in re.findall(r"\]\(([^)]+)\)", path.read_text()):
                if "://" not in target:
                    resolved = (path.parent / target).resolve()
                    self.assertTrue(resolved.is_relative_to(ROOT) and resolved.is_file(), (path.name, target))
        self.assertEqual({f.name for f in (ROOT / "profiles").iterdir()},
                         {"editorial-visual.md", "zh-tw-editorial.md", "custom-profile.example.md"})
