"""Capability claims must follow measured prerequisites, never the platform label."""
import unittest
from unittest.mock import patch
from platform_probe import classify, probe, version_range, COMPONENTS, PACKAGES, TOOLS


def state():
    return ({"status": "PASS"},
            {n: {"status": "IMPORT_OK"} for n in COMPONENTS},
            {n: {"status": "IMPORT_OK", "version_range": "PASS"} for n in PACKAGES},
            {n: {"status": "FOUND"} for n in TOOLS},
            {"status": "AVAILABLE"})


class PlatformProbeTests(unittest.TestCase):
    def test_full_prerequisites(self):
        self.assertEqual(classify(*state()), "FULL_PREREQUISITES")

    def test_missing_compiler_not_full(self):
        a = state()
        a[1]["compiler"]["status"] = "NOT_AVAILABLE"
        self.assertEqual(classify(*a), "COMPATIBILITY")

    def test_missing_renderer_not_full(self):
        a = state()
        a[3]["pdffonts"]["status"] = "NOT_AVAILABLE"
        self.assertEqual(classify(*a), "COMPATIBILITY")

    def test_unknown_optional_fonts_do_not_lower_tier(self):
        a = state()
        a[4]["status"] = "UNKNOWN"
        self.assertEqual(classify(*a), "FULL_PREREQUISITES")

    def test_missing_optional_fonts_do_not_lower_tier(self):
        a = state()
        a[4]["status"] = "ASK_CONSENT"
        self.assertEqual(classify(*a), "FULL_PREREQUISITES")

    def test_unverified_version_not_full(self):
        a = state()
        a[2]["CairoSVG"]["version_range"] = "NOT RUN"
        self.assertEqual(classify(*a), "COMPATIBILITY")

    def test_version_out_of_range_not_full(self):
        a = state()
        a[2]["PyMuPDF"]["version_range"] = "FAIL"
        self.assertEqual(classify(*a), "COMPATIBILITY")

    def test_invalid_package_overrides_all(self):
        a = state()
        a[0]["status"] = "FAIL"
        self.assertEqual(classify(*a), "PACKAGE_INVALID")

    def test_no_components(self):
        a = state()
        a[1].clear()
        self.assertEqual(classify(*a), "GUIDANCE_ONLY")

    def test_invalid_manifest_stops_before_imports(self):
        with patch("platform_probe.verify_package", return_value={"status": "FAIL"}), \
                patch("platform_probe.import_check") as imp:
            r = probe("codex")
            imp.assert_not_called()
            self.assertEqual(r["tier"], "PACKAGE_INVALID")

    def test_missing_manifest_is_invalid(self):
        with patch("platform_probe.verify_package", side_effect=FileNotFoundError):
            self.assertEqual(probe("codex")["tier"], "PACKAGE_INVALID")

    def test_stable_ranges_without_packaging(self):
        import builtins
        original = builtins.__import__
        def no_packaging(name, *args, **kwargs):
            if name.startswith("packaging"):
                raise ImportError(name)
            return original(name, *args, **kwargs)
        with patch("builtins.__import__", side_effect=no_packaging):
            self.assertEqual(version_range("python-pptx>=1.0,<2", "1.0.0"), "PASS")
            self.assertEqual(version_range("python-pptx>=1.0,<2", "0.9.9"), "FAIL")
            self.assertEqual(version_range("python-pptx>=1.0,<2", "2.0"), "FAIL")
            self.assertEqual(version_range("python-pptx>=1.0,<2", "1.2rc1"), "NOT RUN")

    def test_same_evidence_same_tier_and_no_gate_claim(self):
        a = state()
        with patch("platform_probe.verify_package", return_value=a[0]), \
                patch("platform_probe.import_check", return_value={"status": "IMPORT_OK"}), \
                patch("platform_probe.package_checks", return_value=a[2]), \
                patch("platform_probe.tool_checks", return_value=a[3]), \
                patch("platform_probe.font_check", return_value=a[4]):
            rs = [probe(t) for t in ("codex", "claude-code", "chatgpt", "claude", "claude-powerpoint")]
            for r in rs:
                self.assertEqual(r["tier"], "FULL_PREREQUISITES")
                self.assertEqual(set(r["gates"].values()), {"NOT RUN"})
                self.assertEqual(r["activation"], "NOT RUN")
                self.assertEqual(r["actual_build"], "NOT RUN")
                self.assertEqual(r["actual_render"], "NOT RUN")
            self.assertEqual(set(rs[-1]["addin_capabilities"].values()), {"UNKNOWN"})
            self.assertEqual(rs[-1]["target_config"]["native_adapter"], "powerpoint_adapter.py")


if __name__ == "__main__":
    unittest.main()
