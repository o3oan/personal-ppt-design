"""Validate a saved PowerPoint copy against explicit slide-part and shape-ID scope.

Conservative OOXML comparison for existing-deck edits. Human source,
visual and Office review still use the shared production-path and QA tools.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
from zipfile import BadZipFile, ZipFile

from lxml import etree

P = "{http://schemas.openxmlformats.org/presentationml/2006/main}"
A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"
SHAPES = {"sp", "pic", "graphicFrame", "cxnSp"}
SLIDE = re.compile(r"ppt/slides/slide[1-9][0-9]*\.xml")


def sha(path):
    with path.open("rb") as stream:
        digest = hashlib.sha256()
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
        return digest.hexdigest()


def slide_snapshots(raw, allowed):
    parser = etree.XMLParser(resolve_entities=False, no_network=True, remove_blank_text=False)
    root = etree.fromstring(raw, parser)
    if root.getroottree().docinfo.doctype or root.tag != P + "sld":
        raise ValueError("unexpected slide XML")
    full = etree.tostring(root.getroottree(), method="c14n", with_comments=True)
    tree = root.find(f"{P}cSld/{P}spTree")
    if tree is None:
        raise ValueError("missing shape tree")
    found = set()
    for shape in tree:
        props = shape.find(f"*/{P}cNvPr")
        shape_id = props.get("id") if props is not None else None
        if shape_id not in allowed:
            continue
        if shape_id in found or shape.tag not in {P + tag for tag in SHAPES}:
            raise ValueError("ambiguous shape ID or unsupported shape type")
        found.add(shape_id)
        marker = etree.Element("authorized-shape", id=shape_id, type=shape.tag)
        marker.tail = shape.tail
        tree.replace(shape, marker)
    if found != allowed:
        raise ValueError("authorized shape missing from slide")
    protected = etree.tostring(root.getroottree(), method="c14n", with_comments=True)
    return full, protected


def office_slide_snapshot(raw, allowed):
    """Semantic slide snapshot tolerant only of PowerPoint's zero group transform."""
    parser = etree.XMLParser(resolve_entities=False, no_network=True, remove_blank_text=False)
    root = etree.fromstring(raw, parser)
    if root.getroottree().docinfo.doctype or root.tag != P + "sld":
        raise ValueError("unexpected slide XML")
    tree = root.find(f"{P}cSld/{P}spTree")
    if tree is None:
        raise ValueError("missing shape tree")
    found = set()
    for shape in list(tree):
        props = shape.find(f"*/{P}cNvPr")
        shape_id = props.get("id") if props is not None else None
        if shape_id not in allowed:
            continue
        if shape_id in found or shape.tag not in {P + tag for tag in SHAPES}:
            raise ValueError("ambiguous shape ID or unsupported shape type")
        found.add(shape_id)
        marker = etree.Element("authorized-shape", id=shape_id, type=shape.tag)
        tree.replace(shape, marker)
    if found != allowed:
        raise ValueError("authorized shape missing from slide")
    group = tree.find(P + "grpSpPr")
    xfrm = group.find(A + "xfrm") if group is not None else None
    expected = (A + "off", A + "ext", A + "chOff", A + "chExt")
    if xfrm is not None and tuple(child.tag for child in xfrm) == expected and all(
            set(child.attrib.values()) <= {"0"} for child in xfrm):
        group.remove(xfrm)
    def semantic(node):
        return (node.tag, tuple(sorted(node.attrib.items())), (node.text or "").strip(),
                tuple(semantic(child) for child in node))
    return semantic(root)


def compare_office_roundtrip(source, edited, scope):
    """Check protected slide semantics after an Office save; retain strict limitations."""
    expected_hash = scope["source_sha256"]
    slides = scope["slides"]
    if source.samefile(edited) or sha(source) != expected_hash:
        raise ValueError("a distinct copy and matching frozen source hash are required")
    edited_hash = sha(edited)
    with ZipFile(source) as before, ZipFile(edited) as after:
        before_names, after_names = set(before.namelist()), set(after.namelist())
        missing, extra = before_names - after_names, after_names - before_names
        if any(not name.startswith("ppt/printerSettings/") for name in missing | extra):
            raise ValueError("unexpected package parts changed, duplicated, or missing")
        protected_slides = sorted(name for name in before_names & after_names if SLIDE.fullmatch(name))
        changed_slides = []
        for part in protected_slides:
            allowed = set(slides.get(part, []))
            if office_slide_snapshot(before.read(part), allowed) != office_slide_snapshot(after.read(part), allowed):
                raise ValueError(f"protected slide content changed: {part}")
            if office_slide_snapshot(before.read(part), set()) != office_slide_snapshot(after.read(part), set()):
                changed_slides.append(part)
        derived_binary = {"docProps/thumbnail.jpeg"}
        binary_changes = sorted(name for name in before_names & after_names
                                if not name.endswith((".xml", ".rels")) and name not in derived_binary
                                and before.read(name) != after.read(name))
        if binary_changes:
            raise ValueError("protected binary dependency changed: " + ", ".join(binary_changes))
        rewritten = sorted(name for name in before_names & after_names if before.read(name) != after.read(name))
    if sha(source) != expected_hash or sha(edited) != edited_hash:
        raise ValueError("files changed during comparison")
    return {"status": "REVIEW_REQUIRED", "mode": "OFFICE_ROUNDTRIP",
            "structural_protection": "PASS", "strict_package_preservation": "FAIL",
            "source_sha256": expected_hash, "edited_sha256": edited_hash,
            "authorized_slide_changes": changed_slides, "office_rewritten_parts": rewritten,
            "removed_or_added_printer_settings": sorted(missing | extra),
            "office_render": "NOT RUN", "gates": dict.fromkeys(("g1", "g2", "g3", "g4"), "NOT RUN"),
            "limitations": ["This mode does not claim byte-identical package preservation.",
                            "PowerPoint may rewrite masters, layouts and metadata; inspect native renders and protected regions before acceptance."]}


def compare(source, edited, scope, mode="strict"):
    if mode == "office-roundtrip":
        return compare_office_roundtrip(source, edited, scope)
    if mode != "strict":
        raise ValueError("unsupported comparison mode")
    expected_hash = scope["source_sha256"]
    slides = scope["slides"]
    if not isinstance(slides, dict) or not slides:
        raise ValueError("explicit slide-part and shape-ID scope required")
    for part, ids in slides.items():
        if (not SLIDE.fullmatch(part) or not isinstance(ids, list) or not ids
                or any(not isinstance(i, str) or not re.fullmatch(r"[1-9][0-9]*", i) for i in ids)
                or len(set(ids)) != len(ids)):
            raise ValueError("invalid slide-part or shape-ID scope")
    if source.samefile(edited) or sha(source) != expected_hash:
        raise ValueError("a distinct copy and matching frozen source hash are required")
    edited_hash = sha(edited)
    changed = []
    with ZipFile(source) as before, ZipFile(edited) as after:
        names = set(before.namelist())
        if (len(names) != len(before.namelist()) or len(set(after.namelist())) != len(after.namelist())
                or names != set(after.namelist()) or not slides.keys() <= names
                or not {"[Content_Types].xml", "ppt/presentation.xml"} <= names):
            raise ValueError("package parts changed, duplicated, or missing")
        for part in sorted(names):
            a, b = before.read(part), after.read(part)
            if part not in slides:
                if a != b:
                    raise ValueError(f"protected part changed: {part}")
                continue
            ids = set(slides[part])
            before_slide, before_protected = slide_snapshots(a, ids)
            after_slide, after_protected = slide_snapshots(b, ids)
            if before_protected != after_protected:
                raise ValueError(f"protected slide content changed: {part}")
            if before_slide != after_slide:
                changed.append(part)
    if sha(source) != expected_hash or sha(edited) != edited_hash:
        raise ValueError("files changed during comparison")
    if not changed:
        raise ValueError("copy has no observed slide changes")
    return {"status": "PASS", "scope": "structural preservation only",
            "source_sha256": expected_hash, "edited_sha256": edited_hash,
            "changed_parts": changed, "office_render": "NOT RUN",
            "gates": dict.fromkeys(("g1", "g2", "g3", "g4"), "NOT RUN")}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source", "edited", "scope"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--mode", choices=("strict", "office-roundtrip"), default="strict")
    args = parser.parse_args()
    try:
        result = compare(args.source, args.edited, json.loads(args.scope.read_text(encoding="utf-8")), args.mode)
    except (OSError, ValueError, KeyError, TypeError, BadZipFile, etree.LxmlError) as exc:
        result = {"status": "FAIL", "detail": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["status"] == "PASS" else 3 if result["status"] == "REVIEW_REQUIRED" else 1


if __name__ == "__main__":
    raise SystemExit(main())
