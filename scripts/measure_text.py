#!/usr/bin/env python3
"""Estimate explicit-line text dimensions with a supplied font face. Not PPTX layout."""
import argparse,json,math
from pathlib import Path
from PIL import ImageFont

def measure(text,font,pt,width,height,dpi=144,index=0,leading=1.2):
    if not all(math.isfinite(v) and v>0 for v in [pt,width,height,dpi,leading]): raise ValueError('Positive finite dimensions required')
    if not Path(font).is_file(): raise ValueError('Supply an existing font file')
    face=ImageFont.truetype(font,round(pt*dpi/72),index=index)
    lines=text.split('\n'); widths=[face.getlength(x)/dpi for x in lines]; asc,desc=face.getmetrics()
    line_height=max((asc+desc)/dpi,pt/72*leading); needed=line_height*len(lines)
    return {'lines':len(lines),'max_width_inches':max(widths,default=0),'estimated_height_inches':needed,'width_inches':width,'height_inches':height,'width_overflow_candidate':max(widths,default=0)>width,'height_overflow_candidate':needed>height,'note':'Explicit lines only; no wrapping, glyph fallback, mixed runs, text box margins or Office font metrics. Supply available inner dimensions. Inspect actual render.'}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('text_file',help='UTF-8 plain text');p.add_argument('--font',required=True);p.add_argument('--pt',type=float,required=True);p.add_argument('--width',type=float,required=True);p.add_argument('--height',type=float,required=True);p.add_argument('--index',type=int,default=0);a=p.parse_args();print(json.dumps(measure(Path(a.text_file).read_text(encoding='utf-8'),a.font,a.pt,a.width,a.height,index=a.index),indent=2))
