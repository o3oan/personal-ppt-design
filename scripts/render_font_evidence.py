#!/usr/bin/env python3
"""Collect actual PDF font names and span sizes from an existing locally rendered PDF. No font export."""
from presentation_defaults import ACTIVE
import argparse,json,re,subprocess,unicodedata
import pymupdf as fitz
from pptx import Presentation

def normalize_search_text(value):
    """Normalize PDF/PPTX text for searchability checks, including CJK compatibility forms."""
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', value or ''))

def extraction_mismatches(deck, pages):
    """Return visible PPTX text blocks that cannot be recovered from the matching PDF page."""
    prs=Presentation(deck);out=[]
    for page_no,slide in enumerate(prs.slides,1):
        actual=''.join(s.get('text','') for p in pages if p.get('page')==page_no for s in p.get('spans',[]))
        actual=normalize_search_text(actual)
        expected=[]
        def walk(shapes):
            for shape in shapes:
                if getattr(shape,'has_text_frame',False) and shape.has_text_frame and shape.text.strip():
                    expected.append(shape.text)
                if getattr(shape,'has_table',False) and shape.has_table:
                    expected.extend(cell.text for row in shape.table.rows for cell in row.cells if cell.text.strip())
                if getattr(shape,'shape_type',None)==6:
                    walk(shape.shapes)
        walk(slide.shapes)
        for text in expected:
            wanted=normalize_search_text(text)
            if wanted and wanted not in actual:
                out.append({'page':page_no,'expected':text[:160]})
    return out

def parse_pdffonts(raw):
    """Return full BaseFont names from Poppler output, without subset prefixes."""
    names=[]
    for line in raw.splitlines():
        if not line.strip() or line.startswith(('name ', '---')):
            continue
        name=line.split(None,1)[0]
        name=re.sub(r'^[A-Z]{6}\+', '', name)
        if name not in names:names.append(name)
    return names

def collect(pdf):
    with fitz.open(pdf) as doc:
        pages=[]
        for i,p in enumerate(doc,1):
            spans=[dict(font=s['font'],pt=round(s['size'],3),text=s['text']) for b in p.get_text('dict')['blocks'] if 'lines' in b for l in b['lines'] for s in l['spans'] if s['text'].strip()]
            pages.append(dict(page=i,spans=spans,below_minimum_candidates=[s for s in spans if s['pt']<ACTIVE['minimum_pt']-0.05]))
    raw=subprocess.check_output(['pdffonts',str(pdf)],text=True)
    return dict(pages=pages,pdffonts=raw,font_names=parse_pdffonts(raw),limitations=['PDF font names/sizes are renderer evidence; not complete mapping to PPTX objects or proof of regional glyph form.','Full BaseFont names come from Poppler because PyMuPDF may truncate long PostScript names.','PDF size comparisons allow 0.05 pt for export rounding.','Searchability comparison uses Unicode NFKC so compatible CJK glyph code points compare by intended character.','Text converted to outlines/images may be missing. No font binaries extracted.'])
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('pdf');a=p.parse_args();print(json.dumps(collect(a.pdf),ensure_ascii=False,indent=2))
