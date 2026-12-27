import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from font_install import LIB, SAMPLE, sha
from font_pack import PROFILE, install_family, verify


def synthetic_face(path, family, version, face):
    """Synthetic font used only to exercise metadata and hash checks."""
    builder = FontBuilder(1000, isTTF=False)
    builder.setupGlyphOrder([".notdef", "fixture"])
    builder.setupCharacterMap({ord(c): "fixture" for c in SAMPLE if not c.isspace()})
    ps_name = family.replace(" ", "") + "-" + face
    builder.setupNameTable({"familyName": family, "styleName": face,
                            "psName": ps_name, "version": "Version " + version})
    builder.setupCFF(ps_name, {"FullName": ps_name, "FamilyName": family},
                     {g: T2CharStringPen(500, None).getCharString() for g in builder.font.getGlyphOrder()}, {})
    builder.setupHorizontalMetrics({g: (500, 0) for g in builder.font.getGlyphOrder()})
    builder.setupHorizontalHeader(ascent=800, descent=-200)
    builder.setupOS2(sTypoAscender=800, sTypoDescender=-200, usWinAscent=800, usWinDescent=200)
    builder.setupPost()
    builder.save(path)


class FontPackTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.manifest = self.root / "font-pack.json"
        families = {}
        for fid, profile in PROFILE["families"].items():
            folder = self.root / fid
            folder.mkdir()
            faces = {face: face + ".otf" for face in profile["faces"]}
            for face, name in faces.items():
                synthetic_face(folder / name, profile["family"], profile["version"], face)
            license_file = folder / "TEST-FIXTURE.txt"
            license_file.write_text("Synthetic parser fixture: SIL Open Font License 1.1")
            release = LIB[fid]["reference_release_url"]
            staged = folder / "manifest.json"
            staged.write_text(json.dumps({
                "font_id": fid, "release_url": release,
                "source_asset_url": release.replace("/tag/", "/download/") + "/TEST-FIXTURE.zip",
                "license_file": license_file.name, "license_sha256": sha(license_file),
                "files": [{"name": name, "sha256": sha(folder / name)} for name in faces.values()],
            }))
            families[fid] = {"manifest_sha256": sha(staged), "faces": faces}
        self.manifest.write_text(json.dumps({"schema_version": 1, "pack_version": "0.0.1", "families": families}))

    def test_verified_metadata_and_pinned_hash(self):
        result = verify(self.root, sha(self.manifest))
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["upstream_authenticity"], "UNKNOWN")
        self.assertEqual(sum(x["count"] for x in result["families"].values()), 20)
        with self.assertRaisesRegex(ValueError, "pack manifest hash"):
            verify(self.root, "0" * 64)

    def test_modified_binary(self):
        (self.root / "gensen-tw" / "EL.otf").write_bytes(b"changed")
        with self.assertRaisesRegex(ValueError, "hash mismatch"):
            verify(self.root)

    def test_rejects_symlink_and_extra_entry(self):
        (self.root / "unexpected").symlink_to(self.manifest)
        with self.assertRaisesRegex(ValueError, "unexpected Font Pack"):
            verify(self.root)

    def test_install_requires_consent_and_pin(self):
        self.assertEqual(install_family(self.root, "gensen-tw", None)["status"], "CONSENT_REQUIRED")
        with self.assertRaisesRegex(ValueError, "trusted"):
            install_family(self.root, "gensen-tw", None, True)

    def test_install_blocks_available_or_uncertain_families(self):
        for status, expected in (("AVAILABLE", "EXISTS_REVIEW"), ("UNKNOWN", "INVENTORY_REVIEW"),
                                 ("MISSING", "INSTALLED_DETECTED")):
            with self.subTest(status=status), patch("font_pack.preflight", return_value={
                "fonts": [{"id": "gensen-tw", "status": status}]
            }), patch("font_pack.install", return_value={"status": "INSTALLED_DETECTED"}) as install:
                result = install_family(self.root, "gensen-tw", sha(self.manifest), True)
                self.assertEqual(result["status"], expected)
                self.assertEqual(install.called, status == "MISSING")
