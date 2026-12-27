"""Check native chart data and embedded Excel workbooks across a PPTX round trip."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from zipfile import BadZipFile, ZipFile

from lxml import etree
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.exc import PackageNotFoundError
from pptx.opc.constants import CONTENT_TYPE, RELATIONSHIP_TYPE
from pptx.oxml.ns import qn

DATA = {"tx", "cat", "val", "xVal", "yVal", "bubbleSize"}


def workbook_parts(blob):
    with ZipFile(BytesIO(blob)) as book:
        names = [entry.filename for entry in book.infolist() if not entry.is_dir()]
        if len(names) != len(set(names)) or not {"[Content_Types].xml", "xl/workbook.xml"} <= set(names):
            raise ValueError("invalid embedded Excel workbook inventory")
        return {name: sha256(book.read(name)).hexdigest() for name in sorted(names)}


def snapshot(path):
    result = {}
    def walk(shapes, prefix):
        for shape in shapes:
            address = f"{prefix}/{shape.shape_id}"
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                walk(shape.shapes, address)
            if not shape.has_chart:
                continue
            chart = shape.chart
            cache = [
                [etree.tostring(child, method="c14n", exclusive=True).decode("utf-8")
                 for child in series if etree.QName(child).localname in DATA]
                for series in chart._chartSpace.iter(qn("c:ser"))
            ]
            workbook = None
            external = chart._chartSpace.externalData
            if external is not None:
                rel = chart.part.rels[external.get(qn("r:id"))]
                if (rel.is_external or rel.reltype != RELATIONSHIP_TYPE.PACKAGE
                        or rel.target_part.content_type != CONTENT_TYPE.SML_SHEET):
                    raise ValueError(f"unsupported workbook relationship for chart {address}")
                workbook = workbook_parts(rel.target_part.blob)
            result[address] = {"cache": cache, "workbook_parts": workbook}

    for i, slide in enumerate(Presentation(path).slides, 1):
        walk(slide.shapes, str(i))
    return result


def compare(before, after, chart_map=None):
    original, revised = snapshot(before), snapshot(after)
    if not original:
        return {"status": "N/A", "reason": "Source has no native charts"}
    chart_map = {} if chart_map is None else chart_map
    if not isinstance(chart_map, dict) or any(k not in original or v not in revised for k, v in chart_map.items()):
        raise ValueError("chart map must reference existing source and revised chart addresses")
    addresses = {address: chart_map.get(address, address) for address in original}
    if len(set(addresses.values())) != len(addresses):
        raise ValueError("chart map must be one-to-one")
    findings = [{"chart": address, "rule": "unexpected_chart"}
                for address in sorted(revised.keys() - set(addresses.values()))]
    for address, revised_address in sorted(addresses.items()):
        a, b = original[address], revised.get(revised_address)
        if b is None:
            findings.append({"chart": address, "rule": "missing_chart"})
            continue
        old_book, new_book = a["workbook_parts"], b["workbook_parts"]
        if old_book and not new_book:
            findings.append({"chart": address, "rule": "embedded_workbook_missing"})
        elif old_book != new_book:
            a_parts, b_parts = old_book or {}, new_book or {}
            changed = sorted(name for name in a_parts.keys() | b_parts.keys()
                             if a_parts.get(name) != b_parts.get(name))
            findings.append({"chart": address, "rule": "embedded_workbook_changed", "parts": changed})
        if a["cache"] != b["cache"]:
            findings.append({"chart": address, "rule": "chart_data_xml_changed"})
    return {"status": "FAIL" if findings else "PASS", "findings": findings,
            "chart_counts": [len(original), len(revised)], "chart_map": chart_map, "scope": "native chart data and workbook parts"}


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("before", type=Path)
    cli.add_argument("after", type=Path)
    cli.add_argument("--chart-map", type=Path, help="JSON mapping of reviewed source to revised slide/shape addresses")
    args = cli.parse_args()
    try:
        mapping = json.loads(args.chart_map.read_text(encoding="utf-8")) if args.chart_map else None
        report = compare(args.before, args.after, mapping)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, PackageNotFoundError, etree.LxmlError) as exc:
        report = {"status": "FAIL", "detail": str(exc)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 1 if report["status"] == "FAIL" else 0


if __name__ == "__main__":
    raise SystemExit(main())
