#!/usr/bin/env python3
"""Surgically replace text in one authorized PPTX shape while preserving run properties."""
import argparse
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from lxml import etree

from powerpoint_adapter import P, SHAPES, SLIDE, sha

A = "{http://schemas.openxmlformats.org/drawingml/2006/main}"


def edit_text(source, output, source_sha256, slide_part, shape_id, old, new, font=None):
    source, output = Path(source), Path(output)
    if source.resolve() == output.resolve() or output.exists():
        raise ValueError("use a new output path distinct from the source")
    if sha(source) != source_sha256:
        raise ValueError("frozen source hash mismatch")
    if not SLIDE.fullmatch(slide_part):
        raise ValueError(f"slide part {slide_part!r} is not valid; write it like ppt/slides/slide2.xml (no leading slash)")
    if not str(shape_id).isdigit():
        raise ValueError(f"shape ID {shape_id!r} must be the numeric id of the shape (python-pptx shape.shape_id)")
    if not old or old == new:
        raise ValueError("--old must be non-empty and different from --new")
    parser = etree.XMLParser(resolve_entities=False, no_network=True, remove_blank_text=False)
    with ZipFile(source) as before:
        if slide_part not in before.namelist():
            raise ValueError("slide part missing")
        root = etree.fromstring(before.read(slide_part), parser)
        tree = root.find(f"{P}cSld/{P}spTree")
        matches = []
        for shape in tree:
            props = shape.find(f"*/{P}cNvPr")
            if props is not None and props.get("id") == shape_id and shape.tag in {P + tag for tag in SHAPES}:
                matches.append(shape)
        if len(matches) != 1:
            raise ValueError("authorized shape missing or ambiguous")
        text_nodes = [node for node in matches[0].iter(A + "t") if node.text == old]
        if len(text_nodes) != 1:
            found = [node.text for node in matches[0].iter(A + "t") if node.text]
            raise ValueError(f"authorized text missing or ambiguous: --old must equal the complete text of exactly one text run in shape {shape_id}; "
                             f"{len(text_nodes)} runs match. Runs in this shape: {found!r}")
        text = text_nodes[0]
        text.text = new
        if font:
            run = text.getparent()
            if run.tag not in (A + "r", A + "fld"):
                raise ValueError("text is not in an editable run")
            rpr = run.find(A + "rPr")
            if rpr is None:
                rpr = etree.Element(A + "rPr")
                run.insert(0, rpr)
            for tag in ("latin", "ea", "cs"):
                node = rpr.find(A + tag)
                if node is None:
                    node = etree.SubElement(rpr, A + tag)
                node.set("typeface", font)
        changed = etree.tostring(root.getroottree(), encoding="UTF-8", xml_declaration=True, standalone=True)
        output.parent.mkdir(parents=True, exist_ok=True)
        with ZipFile(output, "w") as after:
            for info in before.infolist():
                after.writestr(info, changed if info.filename == slide_part else before.read(info.filename))
    if sha(source) != source_sha256:
        raise ValueError("source changed during edit")
    return {"status": "PASS", "source_sha256": source_sha256, "output_sha256": sha(output),
            "slide_part": slide_part, "shape_id": shape_id, "font": font,
            "scope": "single authorized text node; all other package parts copied unchanged"}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--source-sha256", required=True)
    cli.add_argument("--slide-part", required=True)
    cli.add_argument("--shape-id", required=True)
    cli.add_argument("--old", required=True)
    cli.add_argument("--new", required=True)
    cli.add_argument("--font")
    args = cli.parse_args()
    try:
        result = edit_text(args.source, args.output, args.source_sha256, args.slide_part,
                           args.shape_id, args.old, args.new, args.font)
    except (OSError, ValueError, BadZipFile, etree.LxmlError) as exc:
        result = {"status": "FAIL", "detail": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return int(result["status"] != "PASS")


if __name__ == "__main__":
    raise SystemExit(main())
