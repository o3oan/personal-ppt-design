#!/usr/bin/env python3
"""Read-only editorial candidate lint and explicit protected-text comparison.

No AI detection, automatic editing, or external service. JSON text view is the
shared interface. Optional extract uses existing python-pptx dependency.
"""
import os
import argparse
import hashlib
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RULES = ROOT / "config/editorial-rules.json"
LIMITS = [
    "All lint findings are candidates, not confirmed defects or AI authorship.",
    "Semantic fidelity, argument depth, medium suitability and title rules require review.",
    "Text density metrics are descriptive, not pass/fail thresholds.",
    "No automatic text changes, including protected copy.",
]
ROLES = {"title", "body", "label", "caption", "table", "figure", "note", "source", "unknown"}
SKIP = {"title", "source", "unknown"}

def sha_bytes(data):
    return hashlib.sha256(data).hexdigest()

def digest(data):
    return sha_bytes(json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode())

def validate(view):
    if not isinstance(view, dict) or view.get("authority") not in ("A", "B", "C"):
        raise ValueError("explicit existing A/B/C authority required")
    if not isinstance(view.get("blocks"), list) or not view["blocks"]:
        raise ValueError("nonempty blocks required")
    ids = set()
    for b in view["blocks"]:
        if not isinstance(b, dict) or not isinstance(b.get("id"), str) or not b["id"].strip():
            raise ValueError("each block requires a nonempty id")
        if b["id"] in ids:
            raise ValueError("duplicate block id: " + b["id"])
        ids.add(b["id"])
        if not isinstance(b.get("text"), str) or type(b.get("locked")) is not bool:
            raise ValueError("each block requires text and explicit locked boolean")
        if b.get("role") not in ROLES or not isinstance(b.get("page_id"), str) or not b["page_id"]:
            raise ValueError("each block requires role and page_id")
        if not isinstance(b.get("source_ids", []), list) or not all(isinstance(x, str) for x in b.get("source_ids", [])):
            raise ValueError("source_ids must be a list of strings")
    return view

def permission(view, block):
    return "REVIEW_ONLY" if view["authority"] == "A" or block["locked"] else "PROPOSAL_ONLY"

def lint(view, rules=None):
    validate(view)
    if rules is None:
        rules = json.loads(RULES.read_text(encoding="utf-8"))
    findings, metrics = [], []
    exact, prefixes = defaultdict(list), defaultdict(list)
    h = rules["review_heuristics"]
    def flag(b, rule, kind, start, end, reason, **kw):
        f = {"rule_id": rule, "signal": kind, "page_id": b["page_id"],
             "block_id": b["id"], "object_id": b.get("object_id"),
             "span": [start, end], "span_unit": "unicode-codepoints-half-open",
             "excerpt": b["text"][start:end], "status": "CANDIDATE",
             "severity": "INFO", "reason": reason, "permission": permission(view, b),
             "source_ids": b.get("source_ids", []), "requires_context_review": True, **kw}
        f["id"] = "ED-" + digest(f)[:16]
        findings.append(f)
    for b in view["blocks"]:
        t = b["text"]
        metrics.append({"block_id": b["id"], "page_id": b["page_id"],
                        "characters": len(t), "nonwhitespace_characters": sum(not c.isspace() for c in t),
                        "lines": len(t.splitlines()) if t else 0, "role": b["role"]})
        # This is not an automated title wording check. Unknown roles remain
        # excluded from phrase scanning until author/agent assigns a role.
        if b["role"] in SKIP:
            continue
        for entry in (rules["candidate_patterns"] if view.get("locale", os.environ.get("PERSONAL_DESIGN_LOCALE")) == "zh-TW" else []):
            for pattern in entry["patterns"]:
                for m in re.finditer(pattern, t):
                    flag(b, entry["rule_id"], entry["id"], *m.span(), entry["reason"])
        for entry in (rules["term_suggestions"] if view.get("locale", os.environ.get("PERSONAL_DESIGN_LOCALE")) == "zh-TW" else []):
            for m in re.finditer(re.escape(entry["pattern"]), t):
                flag(b, "E05", "regional_term", *m.span(),
                     "核對適用的台灣用語、正式名稱及專業語境。", suggestion=entry["suggestion"])
        # Only exact normalized blocks and prefixes. No fuzzy-semantic claim.
        norm = re.sub(r"\s+", "", t)
        if len(norm) >= h["minimum_duplicate_chars"]:
            exact[norm].append(b)
        for m in re.finditer(r"[^。！？\n]+", t):
            line = m.group().strip()
            if len(line) >= h["minimum_prefix_chars"]:
                start = m.start() + len(m.group()) - len(m.group().lstrip())
                n = h["prefix_chars"]
                prefixes[line[:n]].append((b, start, start+n, line))
    for group in exact.values():
        if len(group) > 1:
            for b in group:
                peers = [p["id"] for p in group if p["id"] != b["id"]]
                flag(b, "E08", "exact_normalized_block", 0, len(b["text"]),
                     "檢查是否為必要重述、術語或重複命題。", related_block_ids=peers)
    for group in prefixes.values():
        if len({line for _, _, _, line in group}) > 1:
            for b, start, end, line in group:
                peers = sorted({p["id"] for p, _, _, other in group if other != line})
                if peers:
                    flag(b, "E04", "shared_prefix", start, end,
                         "相同開頭出現在不同句子，檢查是否為制式句型。", related_block_ids=peers)
    return {"version": "editorial-report-1", "status": "REVIEW_REQUIRED",
            "content_sha256": digest(view), "artifact_sha256": view.get("artifact_sha256"),
            "rule_version": rules["version"], "rules_sha256": digest(rules),
            "profile_version": rules["profile_version"], "reviewer_type": "DETERMINISTIC",
            "findings": findings, "metrics": metrics,
            "not_run": [{"check": c, "reason": reason} for c, reason in [
                ("semantic_fidelity", "requires source-aware review"),
                ("argument_depth", "requires editorial judgement"),
                ("medium_adaptation", "metrics alone do not validate presentation fit"),
                ("protected_text_comparison", "separate compare command requires baseline and final views"),
                ("title_wording", "manual editorial review by context"),
                ("numeric_and_qualification_fidelity", "requires source units, scope, and approved claim map"),
                ("artifact_readback", "lint validates the provided view only"),
            ]] + ([{"check": "unclassified_block_phrase_scan",
                    "reason": "classify custom text roles before screening",
                    "block_ids": [b["id"] for b in view["blocks"] if b["role"] == "unknown"]}]
                  if any(b["role"] == "unknown" for b in view["blocks"]) else []),
            "limitations": LIMITS}

def compare(before, after):
    """Compare only explicitly protected IDs; exact text, no normalized matching."""
    validate(before); validate(after)
    if before["authority"] != after["authority"]:
        raise ValueError("authority mismatch: establish a new approved baseline before comparison")
    new = {b["id"]: b for b in after["blocks"]}
    protected = [b for b in before["blocks"] if before["authority"] == "A" or b["locked"]]
    changes = []
    for b in protected:
        a = new.get(b["id"])
        issues = []
        if a is None:
            issues.append("missing_protected_block")
        else:
            if a["text"] != b["text"]:
                issues.append("protected_text_changed")
            if a["page_id"] != b["page_id"]:
                issues.append("protected_page_changed")
        if issues:
            changes.append({"rule_id": "E16", "block_id": b["id"],
                            "page_id": b["page_id"], "status": "CONFIRMED",
                            "issues": issues, "before_text_sha256": sha_bytes(b["text"].encode()),
                            "after_text_sha256": sha_bytes(a["text"].encode()) if a else None})
    # Relative ordering is checked in the supplied view, not inferred from
    # visual reading order. Broader A-mode additions must also be rejected.
    old_order = [b["id"] for b in protected if b["id"] in new]
    protected_ids = {b["id"] for b in protected}
    new_order = [b["id"] for b in after["blocks"] if b["id"] in protected_ids]
    if old_order != new_order:
        changes.append({"rule_id": "E16", "status": "CONFIRMED", "issues": ["protected_relative_order_changed"]})
    if before["authority"] == "A":
        added = sorted(set(new) - {b["id"] for b in before["blocks"]})
        if added:
            changes.append({"rule_id": "E16", "status": "CONFIRMED", "issues": ["unauthorized_added_blocks"], "block_ids": added})
    return {"version": "editorial-compare-1", "before_content_sha256": digest(before),
            "after_content_sha256": digest(after), "before_artifact_sha256": before.get("artifact_sha256"),
            "after_artifact_sha256": after.get("artifact_sha256"),
            "protected_count": len(protected), "findings": changes,
            "status": "FAIL" if changes else ("LOCAL_TEXT_MATCH" if protected else "NOT RUN"),
            "limitations": ["Only supplied stable block IDs, text, page and relative order compared. No XML, dependency, geometry, reading-order or semantic certification.",
                            "A-mode protection applies to all supplied blocks. Use existing protected-slide and dependency QA as well."]}

def extract(deck, authority):
    """Extract native text/table blocks with existing python-pptx; conservative roles."""
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE, PP_PLACEHOLDER
    p = Path(deck)
    initial = sha_bytes(p.read_bytes())
    prs = Presentation(str(p)); blocks = []
    for i, slide in enumerate(prs.slides, 1):
        page = f"p{i}"
        def add(oid, text, role):
            if not text.strip():
                return
            blocks.append({"id": f"{page}:{oid}", "page_id": page, "object_id": oid,
                           "role": role, "text": text, "locked": authority == "A", "source_ids": []})
        def walk(shapes, prefix=""):
            for s in shapes:
                oid = prefix + str(s.shape_id)
                if s.shape_type == MSO_SHAPE_TYPE.GROUP:
                    walk(s.shapes, oid + "/")
                if s.has_text_frame:
                    # Custom non-placeholder text boxes do not reliably declare
                    # title/body roles; author must assign roles before lint.
                    role = "unknown"
                    if s.is_placeholder:
                        t = s.placeholder_format.type
                        if t in (PP_PLACEHOLDER.TITLE, PP_PLACEHOLDER.CENTER_TITLE, PP_PLACEHOLDER.VERTICAL_TITLE):
                            role = "title"
                        elif t in (PP_PLACEHOLDER.BODY, PP_PLACEHOLDER.OBJECT, PP_PLACEHOLDER.VERTICAL_BODY):
                            role = "body"
                    add(oid, s.text, role)
                if s.has_table:
                    for ri, row in enumerate(s.table.rows):
                        for ci, cell in enumerate(row.cells):
                            if not cell.is_spanned:
                                add(f"{oid}/r{ri}c{ci}", cell.text, "table")
        walk(slide.shapes)
    if sha_bytes(p.read_bytes()) != initial:
        raise ValueError("artifact changed during extraction")
    return {"version": "editorial-view-1", "authority": authority, "medium": "presentation",
            "artifact_sha256": initial, "blocks": blocks,
            "extraction_limits": ["Native slide text and non-spanned table cells only.",
                                  "Charts, SmartArt, notes, masters, images and reading order not verified.",
                                  "Non-placeholder text has unknown role; assign roles in a separate reviewed view.",
                                  "B/C does not infer item locks; bind explicit protected IDs from task contract."]}

def write_new(path, obj):
    with Path(path).open("x", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
        f.write("\n")

def main():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("lint"); a.add_argument("--input", required=True); a.add_argument("--out", required=True)
    a = sub.add_parser("compare"); a.add_argument("--before", required=True); a.add_argument("--after", required=True); a.add_argument("--out", required=True)
    a = sub.add_parser("extract"); a.add_argument("--deck", required=True); a.add_argument("--authority", choices=["A","B","C"], required=True); a.add_argument("--out", required=True)
    args = p.parse_args()
    def read(f): return json.loads(Path(f).read_text(encoding="utf-8"))
    try:
        if args.cmd == "lint":
            r = lint(read(args.input))
        elif args.cmd == "compare":
            r = compare(read(args.before), read(args.after))
        else:
            r = extract(args.deck, args.authority)
        write_new(args.out, r)
    except (OSError, ValueError, KeyError, TypeError, ImportError) as e:
        p.exit(2, f"Editorial error: {e}\n")
    return 1 if r.get("status") == "FAIL" else 3 if r.get("status") in ("REVIEW_REQUIRED","NOT RUN") else 0

if __name__ == "__main__":
    raise SystemExit(main())
