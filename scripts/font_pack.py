"""Verify an extracted, independently versioned Font Pack; optionally install one family."""
import argparse
import json
from pathlib import Path
import re

from fontTools.ttLib import TTFont, TTLibError

from font_install import BASE, install, preflight, sha, validate_files

PROFILE = json.loads((BASE / "config/font-pack-profile.json").read_text(encoding="utf-8"))



def verify(root, expected_manifest=None):
    """Check pack consistency. The optional trusted hash pins the offline manifest."""
    manifest = root / "font-pack.json"
    if root.is_symlink() or manifest.is_symlink() or not manifest.is_file():
        raise ValueError("missing or unsafe pack manifest")
    digest = sha(manifest)
    if expected_manifest is not None and digest != expected_manifest:
        raise ValueError("pack manifest hash mismatch")
    data = json.loads(manifest.read_text(encoding="utf-8"))
    if type(data["schema_version"]) is not int or data["schema_version"] != PROFILE["schema_version"]:
        raise ValueError("unsupported Font Pack schema")
    if not re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", data["pack_version"]):
        raise ValueError("pack_version must be an independent X.Y.Z version")
    families = PROFILE["families"]
    if set(data["families"]) != set(families):
        raise ValueError("Font Pack requires all three named families")
    if {path.name for path in root.iterdir()} != {*families, manifest.name}:
        raise ValueError("unexpected Font Pack entries")
    results = {}
    for fid, profile in families.items():
        folder = root / fid
        staged = folder / "manifest.json"
        entry = data["families"][fid]
        if folder.is_symlink() or staged.is_symlink() or not staged.is_file():
            raise ValueError(f"missing or unsafe family manifest: {fid}")
        if sha(staged) != entry["manifest_sha256"]:
            raise ValueError(f"family manifest hash mismatch: {fid}")
        files, license_file, source = validate_files(fid, folder)
        if {p.name for p in folder.iterdir()} != {staged.name, license_file.name, *(p.name for p in files)}:
            raise ValueError(f"unexpected family files: {fid}")
        faces = dict(entry["faces"])
        if set(faces) != set(profile["faces"]) or sorted(faces.values()) != sorted(p.name for p in files):
            raise ValueError(f"incorrect face set: {fid}")
        for face, name in faces.items():
            path = folder / name
            if path.suffix.lower() != ".otf":
                raise ValueError(f"expected original static OTF: {name}")
            with TTFont(path, lazy=True) as font:
                names = font["name"]
                family = names.getDebugName(16) or names.getDebugName(1)
                version = names.getDebugName(5) or ""
                postscript = names.getDebugName(6) or ""
                if (family != profile["family"] or "fvar" in font or font.sfntVersion != "OTTO"
                        or not re.match(r"^Version " + re.escape(profile["version"]) + r"(?:[ ;]|$)", version)
                        or postscript.rsplit("-", 1)[-1].casefold() != face.casefold()):
                    raise ValueError(f"family, version or face metadata mismatch: {name}")
        results[fid] = {"count": len(files), "source_asset_url": source["source_asset_url"],
                        "manifest_sha256": entry["manifest_sha256"]}
    return {"status": "PASS", "scope": "offline content and metadata checks",
            "pack_version": data["pack_version"], "manifest_sha256": digest,
            "trusted_manifest_pinned": expected_manifest is not None,
            "upstream_authenticity": "UNKNOWN", "families": results}


def install_family(root, fid, expected_manifest, consent=False):
    if not consent:
        return {"status": "CONSENT_REQUIRED", "id": fid}
    if not expected_manifest:
        raise ValueError("trusted Font Pack manifest SHA-256 required for installation")
    verified = verify(root, expected_manifest)
    current = next((f["status"] for f in preflight().get("fonts", []) if f["id"] == fid), "UNKNOWN")
    if current != "MISSING":
        return {"status": "EXISTS_REVIEW" if current == "AVAILABLE" else "INVENTORY_REVIEW",
                "id": fid, "inventory": current}
    result = install(fid, root / fid, consent=True)
    return dict(result, font_pack=verified)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("command", choices=("verify", "install"))
    cli.add_argument("root", type=Path,
                     help="path to a separately obtained and licensed pack")
    cli.add_argument("--manifest-sha256")
    cli.add_argument("--family", choices=PROFILE["families"])
    cli.add_argument("--consent", action="store_true")
    args = cli.parse_args()
    try:
        if args.command == "install":
            if not args.family:
                cli.error("install requires --family")
            result = install_family(args.root, args.family, args.manifest_sha256, args.consent)
        else:
            result = verify(args.root, args.manifest_sha256)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, TTLibError) as exc:
        result = {"status": "FAIL", "detail": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 1 if result["status"] == "FAIL" else 0 if result["status"] in ("PASS", "INSTALLED_DETECTED") else 3


if __name__ == "__main__":
    raise SystemExit(main())
