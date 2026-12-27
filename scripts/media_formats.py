"""Bounded local media inspection. Previews are derivatives, never replacements for originals."""
import io, re, math
from pathlib import Path
from PIL import Image, ImageOps
from defusedxml import ElementTree as ET
MAX_BYTES=32*1024*1024
MAX_PIXELS=24_000_000
MAX_FRAMES=240
MAX_TOTAL_PIXELS=80_000_000
SVG_NS='http://www.w3.org/2000/svg'
TAGS=set('svg g defs path rect circle ellipse line polyline polygon linearGradient radialGradient stop clipPath mask title desc use'.split())
ATTRS=set('id x y x1 y1 x2 y2 cx cy r rx ry width height viewBox preserveAspectRatio d points transform fill fill-opacity fill-rule stroke stroke-width stroke-opacity stroke-linecap stroke-linejoin stroke-dasharray stroke-dashoffset stroke-miterlimit opacity offset stop-color stop-opacity gradientUnits gradientTransform spreadMethod fx fy fr clip-path clip-rule clipPathUnits mask maskUnits maskContentUnits href'.split())
def rgb(im):
    im=im.convert('RGBA'); bg=Image.new('RGBA',im.size,'white');bg.alpha_composite(im);return bg.convert('RGB')
def bound(w,h):
    if not (0<w and 0<h and w*h<=MAX_PIXELS):raise ValueError('media pixel budget exceeded')
def svg_preview(path):
    import cairosvg
    data=path.read_bytes(); root=ET.fromstring(data,forbid_dtd=True,forbid_entities=True,forbid_external=True)
    if root.tag!='{'+SVG_NS+'}svg':raise ValueError('not namespaced SVG')
    nodes=list(root.iter()); ids=set(); refs=[]
    if len(nodes)>2000:raise ValueError('SVG complexity budget exceeded')
    for el in nodes:
        if not el.tag.startswith('{'+SVG_NS+'}') or el.tag.split('}')[-1] not in TAGS:raise ValueError('unsupported SVG element')
        for key,val in el.attrib.items():
            k=key.split('}')[-1]
            if k not in ATTRS or (key.startswith('{') and key!='{http://www.w3.org/1999/xlink}href'):raise ValueError('unsupported SVG attribute')
            if k=='id':
                if val in ids:raise ValueError('duplicate SVG id')
                ids.add(val)
            if k=='href' or 'url(' in val.lower():
                m=re.fullmatch(r'#([\w.-]+)' if k=='href' else r'url\(#([\w.-]+)\)',val)
                if not m:raise ValueError('external or unsupported SVG reference')
                refs.append(m[1])
    if not set(refs)<=ids:raise ValueError('unresolved SVG reference')
    # Avoid recursive reference expansion; use is intentionally not supported in this subset.
    if any(el.tag.endswith('}use') or 'href' in el.attrib or '{http://www.w3.org/1999/xlink}href' in el.attrib for el in nodes):raise ValueError('SVG reference expansion unsupported')
    # Allow gradients only; clip/mask references can create recursive render graphs.
    if any(el.tag.endswith(('}clipPath','}mask')) or any(k in el.attrib for k in ('clip-path','mask')) for el in nodes):raise ValueError('SVG clip/mask unsupported')
    vb=root.get('viewBox')
    if vb:
        v=[float(x) for x in re.split(r'[\s,]+',vb.strip())];
        if len(v)!=4 or not all(math.isfinite(x) for x in v):raise ValueError('invalid viewBox')
        w,h=v[2:]
    else:
        def dim(k):
            m=re.fullmatch(r'(\d+(?:\.\d+)?)(?:px)?',root.get(k,''));
            if not m:raise ValueError('SVG needs viewBox or px dimensions')
            return float(m[1])
        w,h=dim('width'),dim('height')
    if not (0<w<=1e6 and 0<h<=1e6 and 1/100<=w/h<=100):raise ValueError('invalid SVG viewport')
    # Explicit viewport dimensions override viewBox aspect for layout when supplied in px.
    if vb and root.get('width') and root.get('height'):
        def px(v):
            m=re.fullmatch(r'(\d+(?:\.\d+)?)(?:px)?',v)
            if not m:raise ValueError('unsupported SVG viewport units')
            return float(m[1])
        w,h=px(root.get('width')),px(root.get('height'))
        if not (0<w<=1e6 and 0<h<=1e6 and 1/100<=w/h<=100):raise ValueError('invalid SVG viewport')
    pw,ph=max(1,round(1024*w/max(w,h))),max(1,round(1024*h/max(w,h)))
    with Image.open(io.BytesIO(cairosvg.svg2png(bytestring=data,output_width=pw,output_height=ph,unsafe=False))) as im: preview=rgb(im)
    return preview,{'format':'SVG','kind':'vector','geometry_size':[w,h],'pixels':None,'preview_pixels':[pw,ph],'preserve_original':True,'embedding':'native_svg_candidate','editable_paths':False,'review':'restricted SVG subset; verify Office render'}
def pdf_preview(path):
    import fitz
    # Trusted local inputs only; PDF parsing is not a sandbox.
    with fitz.open(path) as doc:
        if not doc.is_pdf or doc.needs_pass or len(doc)!=1:raise ValueError('vector PDF must be unencrypted single page')
        p=doc[0]; w,h=p.rect.width,p.rect.height
        if not(0<w<=1e5 and 0<h<=1e5 and 1/100<=w/h<=100):raise ValueError('invalid PDF viewport')
        if p.get_images(full=True) or any(b['type']==1 for b in p.get_text('dict',flags=fitz.TEXT_PRESERVE_IMAGES)['blocks']):raise ValueError('mixed/raster PDF requires separate raster-quality review')
        if p.get_text().strip():raise ValueError('PDF text requires separate typography audit; outline or use native text only when authorized')
        if not p.get_drawings():raise ValueError('no verified vector paths')
        pix=p.get_pixmap(matrix=fitz.Matrix(1024/max(w,h),1024/max(w,h)),alpha=False); im=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
    return im,{'format':'PDF','kind':'vector','geometry_size':[w,h],'pixels':None,'preview_pixels':list(im.size),'preserve_original':True,'embedding':'vector_conversion_required','editable_paths':False,'review':'trusted single-page path-only PDF; verify conversion fidelity'}
def inspect(path,poster=None):
    path=Path(path)
    if path.stat().st_size>MAX_BYTES:raise ValueError('media file budget exceeded')
    if path.suffix.lower()=='.svg':
        im,m=svg_preview(path);return im,m,[im]
    if path.suffix.lower()=='.pdf':
        im,m=pdf_preview(path);return im,m,[im]
    with Image.open(path) as raw:
        fmt=raw.format; n=getattr(raw,'n_frames',1);bound(*raw.size)
        if fmt not in ('PNG','JPEG','WEBP','GIF'):raise ValueError('unsupported raster format')
        if n>MAX_FRAMES or n*raw.width*raw.height>MAX_TOTAL_PIXELS:raise ValueError('animation budget exceeded')
        if n==1:
            if poster is not None:raise ValueError('poster only for animation')
            im=rgb(ImageOps.exif_transpose(raw));return im,{'format':fmt,'kind':'raster','geometry_size':list(im.size),'pixels':list(im.size),'preserve_original':True,'embedding':'native_raster'},[im]
        default=bool(raw.info.get('default_image',False)); start=int(default); loop=raw.info.get('loop'); index=start if poster is None else poster
        if not start<=index<n:raise ValueError('invalid animation poster frame')
        frames=[]; durations=[]; preview=None
        for i in range(n):
            raw.seek(i); raw.load()
            if i<start:continue
            d=raw.info.get('duration'); durations.append(d if isinstance(d,(int,float)) and math.isfinite(d) and d>=0 else None)
            im=rgb(ImageOps.exif_transpose(raw))
            if i==index:preview=im.copy()
            im.thumbnail((512,512)); frames.append(im)
        return preview,{'format':'APNG' if fmt=='PNG' else fmt,'kind':'animation','geometry_size':list(preview.size),'pixels':list(preview.size),'frame_count':n-start,'durations_ms':durations,'duration_ms':sum(durations) if None not in durations else None,'loop_raw':loop,'apng_default_image':default,'poster_frame':index,'poster_explicit':poster is not None,'preserve_original':True,'embedding':'native_gif_candidate' if fmt=='GIF' else 'motion_conversion_required','review':'verify timing, motion, loop and platform playback; no silent flattening'},frames
