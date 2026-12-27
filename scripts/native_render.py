"""Import an observed target-app PDF into the existing QA pipeline.

Hash binding is integrity evidence, not independent proof of export origin.
No file or source-deck overwrite; QA and human review remain mandatory.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile

import fitz
from pptx import Presentation
from qa_engine import audit, sha
from render_deck import pagefiles, run


def import_pdf(deck, pdf, out, expected_deck_sha256, renderer, observed_export, dpi=96):
    deck, pdf, out = (Path(p).resolve() for p in (deck, pdf, out))
    if out.exists():
        raise FileExistsError("Use a new evidence directory")
    if not renderer.strip() or not observed_export.strip():
        raise ValueError("Identify target renderer and attest observed export")
    if not 36 <= dpi <= 300:
        raise ValueError("dpi must be 36–300")
    if deck.suffix.lower() != ".pptx" or pdf.suffix.lower() != ".pdf":
        raise ValueError("Expected PPTX and PDF")
    if sha(deck) != expected_deck_sha256:
        raise ValueError("Source differs from recorded pre-export SHA-256")
    pdf_hash = sha(pdf)
    presentation = Presentation(deck)
    count = len(presentation.slides)
    with fitz.open(pdf) as doc:
        if not count or len(doc) != count:
            raise ValueError("Source slide and PDF page counts differ")
        if any(abs((page.rect.width / page.rect.height) / (presentation.slide_width / presentation.slide_height) - 1) > .01 for page in doc):
            raise ValueError("PDF page aspect ratio differs; export slides, not handouts")
        producer = (doc.metadata or {}).get("producer")
    if not shutil.which("pdftoppm"):
        raise RuntimeError("Missing pdftoppm")
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as staging:
        stage = Path(staging)
        copied = stage / "native-export.pdf"
        shutil.copyfile(pdf, copied)
        run(["pdftoppm", "-r", str(dpi), "-png", str(copied), str(stage / "page")])
        pages = pagefiles(stage)
        if [int(p.stem.split("-")[-1]) for p in pages] != list(range(1, count + 1)):
            raise ValueError("Raster page sequence differs")
        if sha(deck) != expected_deck_sha256 or sha(copied) != pdf_hash or sha(pdf) != pdf_hash:
            raise ValueError("Source or PDF changed during import")
        binding = {
            "deck_sha256": expected_deck_sha256, "pdf_sha256": pdf_hash,
            "pages": {p.name: sha(p) for p in pages}, "dpi": dpi,
            "renderer": renderer, "pdf_producer_metadata": producer,
            "provenance": "ATTESTED_EXTERNAL_EXPORT", "observed_export": observed_export,
            "limitation": "Hashes establish integrity, not independent proof of PDF origin, slide order or content. Inspect every page against the source.",
        }
        (stage / "binding.json").write_text(json.dumps(binding, ensure_ascii=False, indent=2))
        out.mkdir(exist_ok=False)
        for p in stage.iterdir():
            shutil.move(str(p), out / p.name)
    return binding, out / "native-export.pdf"


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("deck")
    p.add_argument("pdf")
    p.add_argument("out", help="New evidence directory")
    p.add_argument("--expected-deck-sha256", required=True)
    p.add_argument("--renderer", required=True)
    p.add_argument("--observed-export", required=True)
    p.add_argument("--dpi", type=int, default=96)
    p.add_argument("--spec")
    p.add_argument("--compile-report")
    a = p.parse_args()
    read = lambda f: json.loads(Path(f).read_text()) if f else None
    binding, pdf = import_pdf(a.deck, a.pdf, a.out, a.expected_deck_sha256, a.renderer, a.observed_export, a.dpi)
    report = audit(a.deck, a.out, read(a.spec), read(a.compile_report), pdf, binding)
    report["external_export_evidence"] = binding
    (Path(a.out) / "qa.json").write_text(json.dumps(report, ensure_ascii=False, indent=2))
    print(json.dumps({"status": report["status"], "render_check": report["render_check"], "evidence_directory": a.out}, ensure_ascii=False))
    return 1 if report["status"] == "FAIL" else 3


if __name__ == "__main__":
    raise SystemExit(main())
