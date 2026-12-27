from presentation_defaults import ACTIVE
import json, re, math
from pathlib import Path

def contrast(a,b):
    def l(c):
        if not re.fullmatch(r'[0-9a-fA-F]{6}',c): raise ValueError('invalid RGB')
        v=[int(c[i:i+2],16)/255 for i in (0,2,4)];v=[x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4 for x in v];return sum(x*y for x,y in zip(v,(.2126,.7152,.0722)))
    x,y=sorted([l(a),l(b)]);return (y+.05)/(x+.05)
def validate(spec):
    sizes=spec['sizes'];fonts=spec['fonts'];colors=spec['colors']; findings=[]
    for k,v in sizes.items():
        if isinstance(v,bool) or not isinstance(v,(float,int)) or not math.isfinite(v) or v<ACTIVE['minimum_pt']: raise ValueError(f'{k}: below active minimum')
    if len(set(sizes.values()))>ACTIVE["preferred_size_count"]: findings.append('REVIEW: size count exceeds the active preset')
    if any(not isinstance(f,str) or not f.strip() for f in fonts.values()): raise ValueError('invalid font role')
    if len({f.casefold().strip() for f in fonts.values()})>ACTIVE["maximum_family_count"]: findings.append('UNKNOWN: resolve actual family aliases before gate')
    for c in colors.values(): contrast(c,c)
    ratio=contrast(colors['text'],colors['background'])
    if ratio<4.5: findings.append('REVIEW: text/background contrast below trial 4.5')
    return {'findings':findings,'contrast':ratio,'status':'REVIEW' if findings else 'PASS_TOKEN_CHECKS'}
