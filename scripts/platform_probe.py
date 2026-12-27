"""Read-only capability probe for the same portable Personal Design Skill.
No installation, network, engine substitution, or G1–G4 acceptance.
"""
import argparse
import importlib.metadata as metadata
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

from workflow import verify_package

ROOT = Path(__file__).resolve().parents[1]
TARGET_CONFIG = ROOT / "config/platform-targets.json"
# Import the actual shared modules, not merely check package metadata.
COMPONENTS = {
    "editorial_text": "editorial_engine",
    "structural_pptx": "inspect_pptx",
    "source_spec": "spec_builder",
    "path_record": "production_path",
    "tokens": "token_engine",
    "geometry": "layout_engine",
    "typography": "typography_engine",
    "information": "information_engine",
    "assets": "asset_engine",
    "compiler": "pptx_compiler",
    "controlled_direct": "direct_production",
    "qa_engine": "qa_engine",
    "qa_review": "qa_review",
    "render": "render_deck",
    "render_font_evidence": "render_font_evidence",
    "media_conversion": "convert_media",
}
PACKAGES = {
    "python-pptx": "pptx", "Pillow": "PIL", "numpy": "numpy",
    "fonttools": "fontTools", "jsonschema": "jsonschema", "lxml": "lxml",
    "PyMuPDF": "fitz", "CairoSVG": "cairosvg", "defusedxml": "defusedxml",
}
TOOLS = ("libreoffice", "pdftoppm", "pdffonts")


def child(code, timeout=30):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    try:
        r = subprocess.run([sys.executable, "-B", "-c", code],
                           cwd=ROOT / "scripts", env=env, capture_output=True,
                           text=True, timeout=timeout)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.TimeoutExpired) as e:
        return None, "", type(e).__name__


def import_check(module):
    rc, _, err = child("import importlib; importlib.import_module(" + repr(module) + ")")
    if rc == 0:
        return {"status": "IMPORT_OK"}
    return {"status": "NOT_AVAILABLE", "detail": (err.strip().splitlines() or ["exit " + str(rc)])[-1][:500]}


def version_range(requirement, version):
    if version is None:
        return "NOT RUN"
    try:
        from packaging.requirements import Requirement
    except ImportError:
        # Shared requirements use two plain stable-release bounds. Support those
        # without an extra package; refuse nonnumeric versions/unknown syntax.
        m = re.fullmatch(r"[A-Za-z0-9_-]+>=(\d+(?:\.\d+)*),<(\d+(?:\.\d+)*)", requirement or "")
        if not m or not re.fullmatch(r"\d+(?:\.\d+)*", version):
            return "NOT RUN"
        parts = [tuple(map(int, x.split("."))) for x in (m[1], version, m[2])]
        width = max(map(len, parts))
        low, val, high = [x + (0,) * (width - len(x)) for x in parts]
        return "PASS" if low <= val < high else "FAIL"
    try:
        return "PASS" if Requirement(requirement).specifier.contains(version) else "FAIL"
    except Exception:
        return "NOT RUN"


def package_checks():
    # Range verification is separate from successful imports. No dependency on
    # packaging is assumed for minimal environments.
    requirements = {}
    for line in (ROOT / "requirements.txt").read_text().splitlines():
        if line.strip() and not line.startswith("#"):
            name = line.split(">=", 1)[0]
            requirements[name] = line
    out = {}
    for name, module in PACKAGES.items():
        try:
            version = metadata.version(name)
        except metadata.PackageNotFoundError:
            version = None
        r = import_check(module)
        match = version_range(requirements.get(name), version)
        out[name] = dict(r, version=version, requirement=requirements.get(name),
                         version_range=match)
    return out


def tool_checks():
    office = shutil.which("libreoffice") or shutil.which("soffice")
    mac = Path("/Applications/LibreOffice.app/Contents/MacOS/soffice")
    if not office and mac.is_file():
        office = str(mac)
    paths = {"libreoffice": office, **{n: shutil.which(n) for n in TOOLS[1:]}}
    return {name: {"status": "FOUND" if path else "NOT_AVAILABLE"}
            for name, path in paths.items()}


def font_check():
    rc, out, err = child("import json; from font_install import preflight; print(json.dumps(preflight()))", 90)
    if rc == 0:
        try:
            f = json.loads(out)
            return {"status": "INCOMPLETE" if f["status"] == "ASK_CONSENT" else f["status"], "missing": f.get("missing", []),
                    "families": [{"id": x["id"], "status": x["status"]} for x in f.get("fonts", [])]}
        except (ValueError, KeyError, TypeError):
            pass
    return {"status": "UNKNOWN", "detail": (err.strip().splitlines() or ["No valid preflight result"])[-1][:500]}


def classify(package, components, packages, tools, fonts):
    if package.get("status") != "PASS":
        return "PACKAGE_INVALID"
    core = all(components.get(n, {}).get("status") == "IMPORT_OK" for n in COMPONENTS)
    dependencies = all(packages.get(n, {}).get("status") == "IMPORT_OK" and
                       packages.get(n, {}).get("version_range") == "PASS" for n in PACKAGES)
    binaries = all(tools.get(n, {}).get("status") == "FOUND" for n in TOOLS)
    if core and dependencies and binaries:
        return "FULL_PREREQUISITES"
    if any(components.get(n, {}).get("status") == "IMPORT_OK" for n in COMPONENTS):
        return "COMPATIBILITY"
    return "GUIDANCE_ONLY"


def probe(target):
    try:
        package = verify_package()
    except (OSError, ValueError, TypeError, AttributeError) as e:
        package = {"status": "FAIL", "detail": type(e).__name__}
    result = {"target_label": target, "observed_platform": platform.system(),
              "python": platform.python_version(), "package": package,
              "activation": "NOT RUN", "actual_build": "NOT RUN",
              "actual_render": "NOT RUN", "office_playback": "NOT RUN",
              "gates": {f"g{i}": "NOT RUN" for i in range(1, 5)}}
    if package["status"] != "PASS":
        return dict(result, tier="PACKAGE_INVALID")
    targets = json.loads(TARGET_CONFIG.read_text(encoding="utf-8"))
    result["target_config"] = targets.get(target, targets["other"])
    if target == "claude-powerpoint":
        result["addin_capabilities"] = dict.fromkeys((
            "skill_listing", "skill_trigger", "native_create", "native_edit",
            "script_execution", "source_access", "font_inventory", "pdf_export",
        ), "UNKNOWN")
        result["probe_scope"] = "executing shell only; add-in evidence requires observation"
    components = {n: import_check(module) for n, module in COMPONENTS.items()}
    packages, tools, fonts = package_checks(), tool_checks(), font_check()
    return dict(result, components=components, packages=packages, tools=tools,
                optional_font_inventory=fonts, tier=classify(package, components, packages, tools, fonts),
                limitations=["Target label is a requested context, not proof of activation or access.",
                             "Imports and binary discovery are prerequisites, not execution evidence.",
                             "Native PPTX editorial extraction additionally requires python-pptx.",
                             "Unverified necessary gates remain NOT RUN; use real-artifact review.",
                             "No installation, automatic route change, or alternate-font approval."])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", choices=tuple(json.loads(TARGET_CONFIG.read_text(encoding="utf-8"))), required=True)
    p.add_argument("--out", type=Path, help="Optional new JSON file outside the skill folder")
    a = p.parse_args()
    if a.out and (a.out.resolve() == ROOT or ROOT in a.out.resolve().parents):
        p.error("Output must be outside the immutable Skill package")
    result = probe(a.target)
    raw = json.dumps(result, ensure_ascii=False, indent=2)
    if a.out:
        with a.out.open("x", encoding="utf-8") as f:
            f.write(raw + "\n")
    print(raw)
    sys.exit(1 if result["tier"] == "PACKAGE_INVALID" else 0 if result["tier"] == "FULL_PREREQUISITES" else 3)
