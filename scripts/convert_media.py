"""Explicit, limited compatible derivative export. Never install or download; no silent flattening."""
import argparse,io,json,os,tempfile,hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from media_formats import inspect
from asset_engine import sha
from defusedxml import ElementTree as ET

def require(ok,msg):
    if not ok:raise ValueError(msg)
def pixel_error(a,b):
    a=np.asarray(a.convert('RGB').resize((256,256)),dtype=float);b=np.asarray(b.convert('RGB').resize((256,256)),dtype=float);return float(np.abs(a-b).mean()/255)
def convert(source,dest,*,consent=False,reason='',gif_loop=None):
    source,dest=Path(source).resolve(),Path(dest).resolve()
    require(consent and reason.strip(),'explicit conversion consent and reason required');require(source!=dest and not dest.exists(),'refuse overwrite');original_hash=sha(source);preview,m,frames=inspect(source);dest.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as td:
        q=Path(td)/('derivative'+dest.suffix.lower());fmt=m['format'];errors=[]
        if fmt=='PDF' and q.suffix=='.svg':
            import fitz
            with fitz.open(source) as doc: svg=doc[0].get_svg_image(text_as_path=True)
            # PyMuPDF emits root version; remove that metadata, retain paths. Run restricted parser again.
            from lxml import etree as E
            el=E.fromstring(svg.encode(),parser=E.XMLParser(resolve_entities=False,no_network=True));el.attrib.pop('version',None);q.write_bytes(E.tostring(el,encoding='UTF-8'))
            pv,meta,seq=inspect(q);require(meta['kind']=='vector','vector conversion lost paths');errors=[pixel_error(preview,pv)]
        elif fmt in ('APNG','WEBP') and m['kind']=='animation' and q.suffix=='.gif':
            require(type(gif_loop)==int and 0<=gif_loop<=65535,'explicit target GIF loop semantics required (0 = infinite)');ds=m['durations_ms'];require(all(d is not None and d>0 and d<=655350 and d%10==0 for d in ds),'GIF timing cannot represent source exactly');ims=[]
            with Image.open(source) as raw:
                for i in range(int(m['apng_default_image']),raw.n_frames):
                    raw.seek(i);im=ImageOps.exif_transpose(raw).convert('RGBA');require(im.getchannel('A').getextrema()==(255,255),'animated transparency conversion unsupported');ims.append(im.convert('RGB'))
            ims[0].save(q,save_all=True,append_images=ims[1:],duration=ds,loop=gif_loop,disposal=2,optimize=False)
            pv,meta,seq=inspect(q,0);require(meta.get('frame_count')==m['frame_count'] and meta.get('durations_ms')==ds and meta.get('loop_raw')==gif_loop,'animation frame/timing changed');errors=[pixel_error(a,b) for a,b in zip(frames,seq,strict=True)]
        elif fmt=='WEBP' and m['kind']=='raster' and q.suffix=='.png':
            with Image.open(source) as im:ImageOps.exif_transpose(im).save(q,format='PNG')
            pv,meta,seq=inspect(q);errors=[pixel_error(preview,pv)]
        else:raise ValueError('unsupported conversion; no automatic static fallback')
        # Approximate normalized pixel difference is a conservative review signal only.
        require(max(errors,default=0)<=.03,'derivative pixel difference exceeds trial review threshold; request alternative');require(sha(source)==original_hash,'source changed during conversion');data=q.read_bytes()
        with dest.open('xb') as f:f.write(data)
    return {'status':'REVIEW_REQUIRED','source':str(source),'source_sha256':original_hash,'derivative':str(dest),'derivative_sha256':sha(dest),'source_media':m,'derivative_media':meta,'normalized_preview_mae':errors,'consent':True,'reason':reason,'warning':'Derivative must be registered separately with original provenance and rights. Inspect vector fidelity, frame colors, loop semantics and actual target playback; no automatic acceptance.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('source');p.add_argument('dest');p.add_argument('--consent',action='store_true');p.add_argument('--reason',default='');p.add_argument('--gif-loop',type=int);a=p.parse_args();print(json.dumps(convert(a.source,a.dest,consent=a.consent,reason=a.reason,gif_loop=a.gif_loop),ensure_ascii=False,indent=2))
