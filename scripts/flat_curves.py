"""Curved, editable shapes: CurveDeck pages and the objects shared with the asset library."""
import math, re
from flat_objects import FlatDeck, Obj, UNIT, _style
from lxml import etree
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn


class CurveObj(Obj):
    edge = None          # outline colour a style puts around thick strokes (None: flat colour)
    bare = False         # True while the caller draws its own outlines

    def path(self, d, fill=None, line=None, line_width=2):
        if re.search(r'\d[eE]', d):
            raise ValueError('use fixed-point numbers in path data')
        tokens = re.findall(r'[MLCQZ]|-?\d+(?:\.\d+)?', d)
        cmds, i = [], 0
        need = {'M': 2, 'L': 2, 'C': 6, 'Q': 4, 'Z': 0}
        while i < len(tokens):
            c = tokens[i]; i += 1
            n = need[c]
            v = [float(t) for t in tokens[i:i + n]]; i += n
            cmds.append((c, [(v[k], v[k + 1]) for k in range(0, n, 2)]))
        pts = [p for _, ps in cmds for p in ps]
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        w = max(max(p[0] for p in pts) - x0, 1); h = max(max(p[1] for p in pts) - y0, 1)
        shape = self.group.shapes.add_shape(MSO_SHAPE.RECTANGLE, int(x0 * UNIT), int(y0 * UNIT), int(w * UNIT), int(h * UNIT))
        sp = shape._element.spPr
        prst = sp.find(qn('a:prstGeom'))
        geom = etree.Element(qn('a:custGeom'))
        for tag in ('a:avLst', 'a:gdLst', 'a:ahLst', 'a:cxnLst'):
            etree.SubElement(geom, qn(tag))
        etree.SubElement(geom, qn('a:rect'), l='0', t='0', r='r', b='b')
        path = etree.SubElement(etree.SubElement(geom, qn('a:pathLst')), qn('a:path'),
                                w=str(int(w * 100)), h=str(int(h * 100)))
        if not fill:
            path.set('fill', 'none')
        names = {'M': 'a:moveTo', 'L': 'a:lnTo', 'C': 'a:cubicBezTo', 'Q': 'a:quadBezTo', 'Z': 'a:close'}
        for c, ps in cmds:
            el = etree.SubElement(path, qn(names[c]))
            for px, py in ps:
                etree.SubElement(el, qn('a:pt'), x=str(int((px - x0) * 100)), y=str(int((py - y0) * 100)))
        prst.addprevious(geom); sp.remove(prst)
        _style(shape, fill, line=line, line_width=line_width)
        if line:
            ln = shape.line._get_or_add_ln()
            ln.set('cap', 'rnd')
            etree.SubElement(ln, qn('a:round'))
        return shape

    def smooth(self, points, fill=None, **style):
        """Closed curve through the points (Catmull-Rom)."""
        n = len(points)
        d = 'M %.1f %.1f ' % points[0]
        for i in range(n):
            p0, p1, p2, p3 = (points[(i + k - 1) % n] for k in range(4))
            d += 'C %.1f %.1f %.1f %.1f %.1f %.1f ' % (
                p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6,
                p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6, p2[0], p2[1])
        return self.path(d + 'Z', fill, **style)


class CurveDeck(FlatDeck):
    object_class = CurveObj


class _Local:
    """Draw in local coordinates: origin at (x, base), y negative upwards, optional mirror."""
    def __init__(self, o, x, base, s=1.0, flip=1):
        self.o, self.x, self.base, self.s, self.flip = o, x, base, s, flip

    def pt(self, a, b):
        return (self.x + a * self.s * self.flip, self.base + b * self.s)

    def path(self, d, fill=None, line=None, line_width=2):
        out, nums = [], []
        for t in re.findall(r'[MLCQZ]|-?\d+(?:\.\d+)?', d):
            if t.isalpha():
                out.append(t)
            else:
                nums.append(float(t))
                if len(nums) == 2:
                    out.append('%.1f %.1f' % self.pt(*nums)); nums = []
        return self.o.path(' '.join(out), fill, line=line, line_width=line_width)

    def smooth(self, pts, fill):
        return self.o.smooth([self.pt(*p) for p in pts], fill)

    def disc(self, a, b, r, fill):
        x, y = self.pt(a, b); r *= self.s
        return self.o.oval(x - r, y - r, 2 * r, 2 * r, fill)

    def limb(self, p0, p1, p2, w0, w2, fill):
        """Tapered bent limb from p0 to p2, bending towards p1 (the elbow or knee)."""
        c = (2 * p1[0] - (p0[0] + p2[0]) / 2, 2 * p1[1] - (p0[1] + p2[1]) / 2)
        left, right = [], []
        for i in range(9):
            t = i / 8
            x = (1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * c[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * t * (1 - t) * c[1] + t * t * p2[1]
            dx = 2 * (1 - t) * (c[0] - p0[0]) + 2 * t * (p2[0] - c[0])
            dy = 2 * (1 - t) * (c[1] - p0[1]) + 2 * t * (p2[1] - c[1])
            k = (w0 + (w2 - w0) * t) / 2 / (math.hypot(dx, dy) or 1)
            left.append((x - dy * k, y + dx * k)); right.append((x + dy * k, y - dx * k))
        self.disc(p0[0], p0[1], w0 / 2 - .5, fill)
        self.smooth(left + right[::-1], fill)


FACES = ('smile', 'grin', 'laugh', 'calm', 'think', 'surprise', 'worry')


def shade(colour, k=.78):
    return ''.join('%02X' % int(int(colour[i:i + 2], 16) * k) for i in (0, 2, 4))


HAIRS = ('short', 'side', 'buzz', 'curly', 'bob', 'long', 'ponytail', 'bun', 'braids', 'parted', 'mei', 'long_bangs', 'wavy', 'perm')


def plant(o, x, base, s=1.0, pot='9B3A1F', leaf='46582F', leaf2='6E7454'):
    g = _Local(o, x, base, s)
    for i, (tx, ty, w) in enumerate(((-58, -130, 20), (52, -140, 21), (-30, -175, 19), (24, -185, 20), (-66, -88, 16), (64, -92, 17), (-2, -150, 18))):
        c = leaf if i % 2 else leaf2
        mx, my = tx * .5, (ty - 60) * .5
        n = math.hypot(tx, ty + 60); nx, ny = -(ty + 60) / n * w, tx / n * w
        g.path(f'M 0 -60 Q {mx+nx} {my+ny} {tx} {ty} Q {mx-nx} {my-ny} 0 -60 Z', c)
        g.path(f'M 0 -60 Q {mx+nx*.15} {my+ny*.15} {tx*.82} {ty*.82-11}', line='FFFFFF', line_width=1)
    g.path('M -36 -62 L 36 -62 C 34 -30 28 -8 24 0 L -24 0 C -28 -8 -34 -30 -36 -62 Z', pot)
    g.path('M -40 -68 L 40 -68 L 38 -56 L -38 -56 Z', pot)


def cup(o, x, base, s=1.0, body='9B3A1F', steam='8A7C6E'):
    g = _Local(o, x, base, s)
    g.path('M 16 -30 C 36 -34 36 -8 14 -8', line=body, line_width=5)
    g.path('M -18 -36 L 18 -36 C 18 -10 10 0 0 0 C -10 0 -18 -10 -18 -36 Z', body)
    for a in (-7, 7):
        g.path(f'M {a} -44 C {a-10} -56 {a+10} -62 {a} -76', line=steam, line_width=2)


def armchair(o, x, base, s=1.0, body='1F4FB5', leg='29231F'):
    g = _Local(o, x, base, s)
    for a in (-72, 72):
        g.path(f'M {a-7} -40 L {a+7} -40 L {a+(3 if a>0 else -3)} 0 L {a-(3 if a<0 else -3)-4} 0 Z', leg)
    g.path('M -84 -96 C -100 -210 -84 -258 -36 -256 C -6 -254 4 -224 4 -96 Z', body)
    g.path('M -88 -104 L 92 -104 C 108 -104 108 -40 92 -40 L -88 -40 C -102 -40 -102 -104 -88 -104 Z', body)
    g.path('M -74 -100 L 84 -100', line='FFFFFF', line_width=2)


def lamp(o, x, base, s=1.0, shade='A24A2A', pole='29231F'):
    g = _Local(o, x, base, s)
    g.path('M 0 -4 L 0 -360 C 0 -410 50 -420 72 -386', line=pole, line_width=5)
    g.path('M -30 0 C -28 -12 28 -12 30 0 Z', pole)
    g.path('M 58 -398 C 82 -404 106 -382 112 -340 L 40 -356 C 40 -376 48 -392 58 -398 Z', shade)


def table(o, x, base, w=300, h=110, cloth='1F5C4C', trim='FFFFFF'):
    g = _Local(o, x, base)
    a = w / 2
    d = f'M {-a} {-h} L {a} {-h} L {a+14} -14 '
    step = (w + 28) / 6
    for i in range(6):
        x1 = a + 14 - step * i
        d += 'Q %.1f 8 %.1f -14 ' % (x1 - step / 2, x1 - step)
    g.path(d + 'Z', cloth)
    g.path(f'M {-a} {-h+12} L {a} {-h+12}', line=trim, line_width=2)


def bunting(o, x0, x1, y, sag, colours):
    mid = (x0 + x1) / 2
    o.path(f'M {x0} {y} Q {mid} {y+2*sag} {x1} {y}', line='29231F', line_width=1.5)
    n = int((x1 - x0) // 62)
    for i in range(n):
        t = (i + .5) / n
        px = x0 + (x1 - x0) * t; py = y + 4 * sag * t * (1 - t)
        o.path(f'M {px-18} {py-2} L {px+18} {py+2} Q {px+6} {py+22} {px} {py+40} Q {px-8} {py+20} {px-18} {py-2} Z', colours[i % len(colours)])


def _box(g, a, b, c, d, fill, r=8):
    """Rectangle with softly curved corners, from (a, b) to (c, d)."""
    g.path(f'M {a+r} {b} L {c-r} {b} Q {c} {b} {c} {b+r} L {c} {d-r} Q {c} {d} {c-r} {d} L {a+r} {d} Q {a} {d} {a} {d-r} L {a} {b+r} Q {a} {b} {a+r} {b} Z', fill)
