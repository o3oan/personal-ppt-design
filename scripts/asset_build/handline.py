"""Hand-drawn finish for saved decks: loose contours, deeper same-hue ink of varying width, light crayon grain.

Everything stays native, editable shapes. Usage: handline.apply(in.pptx, out.pptx)
"""
import copy, math, random
from pptx import Presentation
from pptx.enum.shapes import MSO_SHAPE_TYPE
from pptx.oxml.ns import qn
from lxml import etree

PX = 9525
GARMENTS = ('226452', 'A54B30', '344E73', '263340', '507780', '708E98', '495869', '2F3D4B')
# seen from behind, overlapping hair pieces and braid beads are one mass, not separately outlined shapes
HAIR = ('35252C', '694032', '28202A', '242330', '603632', '969798', '3C2A29')
SKIN = ('F5BE97', 'BF7854', 'F6CEAC')
LIGHT = ('FFFBED', 'FFFDF1', 'FFFFFF')
BACK_VIEW = ('聽眾', '學生')
MARK = 'handline'    # alt text of a group that has the hand-drawn finish


# shading, not objects: neck/face shadows, blush and hair shine stay as soft patches, with no ink or grain
SOFT = ('DE8D6B', '9E523F', 'DF9D79', 'EF987D', 'B65E48', 'F1AA8A', '6C4140', '484050', '96564B')


def A(tag, **kw):
    e = etree.Element(qn('a:' + tag))
    for k, v in kw.items():
        e.set(k, str(v))
    return e


def darker(c, k=.6):
    return ''.join('%02X' % int(int(c[i:i+2], 16) * k) for i in (0, 2, 4))


def lighter(c, k=.22):
    return ''.join('%02X' % int(int(c[i:i+2], 16) * (1-k) + 255 * k) for i in (0, 2, 4))


def noise(n, wave, rng, closed):
    m = max(3, round(n / wave)); v = [rng.uniform(-1, 1) for _ in range(m)]
    out = []
    for i in range(n):
        t = i / n * m if closed else i / max(1, n-1) * (m-1)
        a = int(t) % m; b = (a+1) % m if closed else min(a+1, m-1); f = (1 - math.cos((t - int(t)) * math.pi)) / 2
        out.append(v[a] * (1-f) + v[b] * f)
    return out


def flatten(cmds):
    pts, here = [], None
    for name, ps in cmds:
        if name == 'moveTo':
            here = ps[0]; pts = [here]
        elif name == 'close':
            break
        else:
            ctrl = [here] + ps
            for i in range(1, 25):
                t = i / 24; q = list(ctrl)
                while len(q) > 1:
                    q = [((1-t)*a[0] + t*b[0], (1-t)*a[1] + t*b[1]) for a, b in zip(q, q[1:])]
                pts.append(q[0])
            here = ps[-1]
    return pts


def resample(pts, step, closed):
    if closed:
        pts = pts + [pts[0]]
    L = [0]
    for a, b in zip(pts, pts[1:]):
        L.append(L[-1] + math.dist(a, b))
    total = L[-1]; n = max(8, int(total / step)); out = []; j = 0
    for i in range(n if closed else n+1):
        s = total * i / n
        while j < len(L)-2 and L[j+1] < s:
            j += 1
        f = (s - L[j]) / max(1e-9, L[j+1] - L[j]); a, b = pts[j], pts[j+1]
        out.append((a[0] + (b[0]-a[0]) * f, a[1] + (b[1]-a[1]) * f))
    return out


def normals(p, closed):
    n, out = len(p), []
    for i in range(n):
        a = p[(i-1) % n] if closed or i else p[i]; b = p[(i+1) % n] if closed or i < n-1 else p[i]
        dx, dy = b[0]-a[0], b[1]-a[1]; d = math.hypot(dx, dy) or 1
        out.append((-dy/d, dx/d))
    return out


def geometry(loops, flags, w, h):
    new = A('custGeom')
    for t in ('avLst', 'gdLst', 'ahLst', 'cxnLst'):
        new.append(A(t))
    new.append(A('rect', l=0, t=0, r='r', b='b')); pl = A('pathLst'); new.append(pl)
    path = A('path', w=max(1, round(w*1000)), h=max(1, round(h*1000))); pl.append(path)
    for loop, closed in zip(loops, flags):
        for i, (x, y) in enumerate(loop):
            e = A('moveTo' if i == 0 else 'lnTo'); e.append(A('pt', x=round(x*1000), y=round(y*1000))); path.append(e)
        if closed:
            path.append(A('close'))
    return new


def read(pr):
    """Size in px, sub-paths as command lists, and the geometry element to replace."""
    xf = pr.find(qn('a:xfrm'))
    w, h = [int(xf.find(qn('a:ext')).get(a)) / PX for a in ('cx', 'cy')]
    cust, prst = pr.find(qn('a:custGeom')), pr.find(qn('a:prstGeom'))
    subs = []
    if cust is not None:
        for p in cust.find(qn('a:pathLst')):
            W, H = int(p.get('w')) or 1, int(p.get('h')) or 1
            for o in p:
                name = etree.QName(o).localname
                if name == 'moveTo' or not subs:
                    subs.append([])
                subs[-1].append((name, [(int(t.get('x'))*w/W, int(t.get('y'))*h/H) for t in o]))
    elif prst is not None and prst.get('prst') == 'ellipse':
        ring = [(w/2 + w/2*math.cos(a*math.pi/18), h/2 + h/2*math.sin(a*math.pi/18)) for a in range(36)]
        subs = [[('moveTo', [ring[0]])] + [('lnTo', [p]) for p in ring[1:]] + [('close', [])]]
    elif prst is not None and prst.get('prst') in ('rect', 'roundRect'):
        subs = [[('moveTo', [(0, 0)]), ('lnTo', [(w, 0)]), ('lnTo', [(w, h)]), ('lnTo', [(0, h)]), ('close', [])]]
    return w, h, [s for s in subs if len(s) > 1], cust if cust is not None else prst


def off_root(loop, cmds):
    """Drop the closing edge of a hand, which sits inside the sleeve and must not be inked."""
    end, r1, r2, start = [c[1][-1] for c in (cmds[-4], cmds[-3], cmds[-2], cmds[0])]

    def near(p):
        for a, b in ((end, r1), (r1, r2), (r2, start)):
            dx, dy = b[0]-a[0], b[1]-a[1]
            f = max(0, min(1, ((p[0]-a[0])*dx + (p[1]-a[1])*dy) / (dx*dx + dy*dy or 1)))
            if math.dist(p, (a[0]+dx*f, a[1]+dy*f)) < 3.0:
                return True
        return False
    return open_where(loop, [near(p) for p in loop])


def open_where(loop, hidden):
    """Cut the hidden run out of a closed contour."""
    if not any(hidden) or all(hidden):
        return loop, True
    k = hidden.index(True)
    turned, flags = loop[k:] + loop[:k], hidden[k:] + hidden[:k]
    return [p for p, h in zip(turned, flags) if not h], False


def stroke(sp, pr, w, h, subs, rng):
    """Redraw a plain line (brow, mouth, seam) as a crayon stroke of uneven width."""
    ln = pr.find(qn('a:ln'))
    colour = None if ln is None else ln.find(qn('a:solidFill') + '/' + qn('a:srgbClr'))
    if colour is None:
        return
    width = int(ln.get('w', 12700)) / PX
    if width > 3.5:    # stems, legs, handles: keep the round-ended line and only bend it gently
        loops = [resample(flatten(c), 2.0, c[-1][0] == 'close') for c in subs]
        flags = [c[-1][0] == 'close' for c in subs]
        old = pr.find(qn('a:custGeom'))
        old = pr.find(qn('a:prstGeom')) if old is None else old
        old.addprevious(geometry(stray(loops, flags, .7, 18, rng), flags, w, h)); pr.remove(old)
        return
    if width > 2.2:    # heavy detail strokes (hems, collars) read as bars at full weight
        width *= .9
    parts = []
    for cmds in subs:
        closed = cmds[-1][0] == 'close'
        p = resample(flatten(cmds), 1.2, closed)
        if closed:
            p = p + p[:2]
        p = stray([p], [False], min(.8, .15 + width*.18), 7, rng)[0]
        nr = normals(p, False); n = len(p)
        sizes = [width * (1 + .45*v) * (.65 if i in (0, n-1) else 1) for i, v in enumerate(noise(n, 7, rng, False))]
        a = [(x+nx*d/2, y+ny*d/2) for (x, y), (nx, ny), d in zip(p, nr, sizes)]
        b = [(x-nx*d/2, y-ny*d/2) for (x, y), (nx, ny), d in zip(p, nr, sizes)]
        parts.append(a + b[::-1])
    sp.addprevious(plain_copy(sp, geometry(parts, [True]*len(parts), w, h), w, h, colour.get('val'), sp[0][0].get('name')))
    sp.getparent().remove(sp)


def outer_edge(loops, cmds, name):
    """Only the outer side of a bare arm, or the shoulder slopes of a neckline, takes ink."""
    keep = [flatten(cmds[:2])]
    if name == '胸口':
        keep.append(flatten([('moveTo', cmds[5][1]), cmds[6]]))
    parts = []
    for edge in keep:
        edge = resample(edge, 2.0, False)
        near = [min(math.dist(p, q) for q in edge) < 3.5 for p in loops[0]]
        inked, closed = open_where(loops[0], [not n for n in near])
        parts.append(inked)
    return parts, [False] * len(parts)


def plain_copy(sp, geom, w, h, colour, name, alpha=None):
    r = copy.deepcopy(sp); pr = r.find(qn('p:spPr'))
    for tag in ('a:custGeom', 'a:prstGeom', 'a:solidFill', 'a:noFill', 'a:ln'):
        for e in pr.findall(qn(tag)):
            pr.remove(e)
    pr.find(qn('a:xfrm')).addnext(geom)
    f = A('solidFill'); c = A('srgbClr', val=colour); f.append(c); pr.append(f)
    if alpha:
        c.append(A('alpha', val=alpha))
    ln = A('ln'); ln.append(A('noFill')); pr.append(ln)
    r[0][0].set('name', name)
    return r


def ribbon(sp, loops, flags, w, h, width, colour, rng):
    out = []
    for p, closed in zip(loops, flags):
        nr = normals(p, closed)
        widths = [width * (1 + .6*v) for v in noise(len(p), 22, rng, closed)]
        a = [(x+nx*d/2, y+ny*d/2) for (x, y), (nx, ny), d in zip(p, nr, widths)]
        b = [(x-nx*d/2, y-ny*d/2) for (x, y), (nx, ny), d in zip(p, nr, widths)]
        out += [a, b[::-1]] if closed else [a + b[::-1]]
    return plain_copy(sp, geometry(out, [True]*len(out), w, h), w, h, colour, '手繪線')


def grain(sp, loops, w, h, colour, rng):
    """Short slanted crayon marks clipped to the fill, all in one shape."""
    ca, sa = math.cos(-.55), math.sin(-.55)
    edges = []
    for p in loops:
        r = [(x*ca + y*sa, y*ca - x*sa) for x, y in p]
        edges += [(a, b) for a, b in zip(r, r[1:] + r[:1]) if abs(a[1]-b[1]) > 1e-6]
    if not edges:
        return None
    z, top = min(min(a[1], b[1]) for a, b in edges), max(max(a[1], b[1]) for a, b in edges)
    marks = []
    while z < top:
        z += rng.uniform(2.6, 5.5)
        xs = sorted(a[0] + (z-a[1])*(b[0]-a[0])/(b[1]-a[1]) for a, b in edges if min(a[1], b[1]) <= z < max(a[1], b[1]))
        for left, right in zip(xs[::2], xs[1::2]):
            t = left + rng.uniform(1, 9)
            while t < right - 3:
                stop = min(right - 1.5, t + rng.uniform(4, 16)); mid = (t+stop)/2; half = rng.uniform(.3, .8)
                quad = [(t, z), (mid, z-half), (stop, z + rng.uniform(-1, 1)), (mid, z+half)]
                marks.append([(x*ca - y*sa, x*sa + y*ca) for x, y in quad])
                t = stop + rng.uniform(5, 18)
    if not marks:
        return None
    return plain_copy(sp, geometry(marks, [True]*len(marks), w, h), w, h, lighter(colour), '蠟筆', alpha=55000)


# amp: how far a contour strays (px); wave: samples (2 px each) between bends;
# drift: how far the ink wanders off the colour
LEVELS = {
    'loose':  dict(cap=1.8, ratio=.028, wave=26, drift=2.4),
    'steady': dict(cap=1.0, ratio=.016, wave=34, drift=1.3),    # buildings and detailed garments
}


def stray(loops, flags, amp, wave, rng):
    out = []
    for p, closed in zip(loops, flags):
        nr = normals(p, closed)
        n = len(p); ease = [1.0] * n
        for i in range(n):
            a, b, c = p[(i-3) % n], p[i], p[(i+3) % n]
            if not closed and not 3 <= i < n-3:
                continue
            turn = abs(math.remainder(math.atan2(c[1]-b[1], c[0]-b[0]) - math.atan2(b[1]-a[1], b[0]-a[0]), 2*math.pi))
            if turn > 1.0:
                for j in range(-4, 5):
                    ease[(i+j) % n] = min(ease[(i+j) % n], .25 + abs(j) * .18)
        out.append([(x+nx*o*amp*e, y+ny*o*amp*e) for (x, y), (nx, ny), o, e in zip(p, nr, noise(n, wave, rng, closed), ease)])
    return out


def plan(group):
    """Decide where a drawn object (not a figure) takes ink: one outline per thing, none for its inner details.

    Returns (skip, plain, cluster): thin slivers such as leaf veins (no ink, no grain), shapes lying inside an
    earlier, larger shape of another colour (no ink), and overlapping shapes of like colour that share a silhouette.
    """
    found = []
    for sp in group.iter(qn('p:sp')):
        pr = sp.find(qn('p:spPr'))
        fill = pr.find(qn('a:solidFill') + '/' + qn('a:srgbClr'))
        if fill is None or pr.find(qn('a:xfrm')) is None:
            continue
        w, h, subs, _ = read(pr)
        if not subs:
            continue
        off = pr.find(qn('a:xfrm')).find(qn('a:off'))
        x, y = int(off.get('x')) / PX, int(off.get('y')) / PX
        area = edge = 0
        for cmds in subs:
            p = flatten(cmds)
            area += abs(sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(p, p[1:] + p[:1]))) / 2
            edge += sum(math.dist(a, b) for a, b in zip(p, p[1:] + p[:1]))
        rgb = tuple(int(fill.get('val')[i:i+2], 16) for i in (0, 2, 4))
        found.append((sp, (x, y, x + w, y + h), rgb, 2 * area / edge if edge else 0))
    skip = {sp for sp, box, rgb, thick in found if thick < 3}
    solid = [s for s in found if s[0] not in skip]
    plain = set()
    for i, (sp, b, rgb, _) in enumerate(solid):
        for _sp, a, other, _t in solid[:i]:
            inside = a[0] - 2 <= b[0] and a[1] - 2 <= b[1] and b[2] <= a[2] + 2 and b[3] <= a[3] + 2
            smaller = (b[2]-b[0]) * (b[3]-b[1]) < .95 * (a[2]-a[0]) * (a[3]-a[1])
            if inside and smaller and math.dist(rgb, other) >= 60:
                plain.add(sp)
                break
    rest = [s for s in solid if s[0] not in plain]
    root = list(range(len(rest)))

    def top(i):
        while root[i] != i:
            i = root[i]
        return i
    for i, (_, a, rgb, _t) in enumerate(rest):
        for j, (_s, b, other, _u) in enumerate(rest[:i]):
            if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3] and math.dist(rgb, other) < 60:
                root[top(i)] = top(j)
    groups = {}
    for i, s in enumerate(rest):
        groups.setdefault(top(i), []).append(s[0])
    cluster = {sp: members[0] for members in groups.values() if len(members) > 1 for sp in members}
    return skip, plain, cluster


def finish_group(group, rng, level='loose', tidy=False):
    style = LEVELS[level]
    shapes, outlines = [], {}
    figure = any(c.get('name') == '手掌與腕部' for c in group.iter(qn('p:cNvPr')))
    skip, plain, cluster = plan(group) if tidy and not figure else (set(), set(), {})
    # a group that already has the finish (from draw, place or an earlier run) is left alone: a second pass
    # would ink and grain the ink itself
    finished = {sp for done_group in group.iter(qn('p:grpSp')) if done_group[0][0].get('descr') == MARK
                for sp in done_group.iter(qn('p:sp'))}
    if group[0][0].get('descr') == MARK:
        return
    for sp in list(group.iter(qn('p:sp'))):
        if sp in finished:
            continue
        pr = sp.find(qn('p:spPr'))
        if pr.find(qn('a:xfrm')) is None or sp.find(qn('p:txBody')) is not None and sp.find('.//' + qn('a:t')) is not None:
            continue
        w, h, subs, old = read(pr)
        if not subs:
            continue
        fill = pr.find(qn('a:solidFill') + '/' + qn('a:srgbClr'))
        size, small = max(w, h), min(w, h)
        if fill is not None and fill.get('val') in SOFT:
            continue
        if fill is None:
            stroke(sp, pr, w, h, subs, rng)
            continue
        if sp in skip:    # a vein or crease keeps its clean shape
            continue
        if small < 9:    # eyes, buttons: an uneven crayon dab, no outline
            if size >= 5:
                loops = [stray([resample(flatten(c), 1.0, True)], [True], .55, 4, rng)[0] for c in subs]
                old.addprevious(geometry(loops, [True]*len(loops), w, h)); pr.remove(old)
            continue
        loops, flags = [], []
        for cmds in subs:
            closed = cmds[-1][0] == 'close' or fill is not None
            p = resample(flatten(cmds), 2.0, closed)
            amp = min(style['cap'], size*style['ratio'])
            if size < 70:    # faces and fingers stay readable
                amp *= .6
            loop = stray([p], [closed], amp, style['wave'], rng)[0]
            # the colour trembles with the ink, so no gap can open between them
            k = max(.35, min(1, size/150))
            loop = stray(stray([loop], [closed], 1.5*k, 9, rng), [closed], .8*k, 3, rng)[0]
            loops.append(loop)
            flags.append(closed)
        if fill is not None and sp[0][0].get('name') == '袖口接合':    # cover the trembling wrist root
            cx, cy = w/2, h/2
            loops = [[(x + 2.5*(x-cx)/(math.hypot(x-cx, y-cy) or 1), y + 2.5*(y-cy)/(math.hypot(x-cx, y-cy) or 1))
                      for x, y in p] for p in loops]
        old.addprevious(geometry(loops, flags, w, h)); pr.remove(old)
        if fill is not None and sp[0][0].get('name') == '手掌與腕部' and len(subs[0]) > 5:
            inked, closed = off_root(loops[0], subs[0])
            loops, flags = [inked], [closed]
        name = sp[0][0].get('name') or ''
        if name == '裸臂手':    # the top of the arm is under the sleeve
            cut = [open_where(p, [y < h * .1 for x, y in p]) for p in loops]
            loops, flags = [c[0] for c in cut], [c[1] for c in cut]
        if name in ('裸臂', '胸口'):
            loops, flags = outer_edge(loops, subs[0], name)
        if name.startswith('耳朵'):    # no line between the ear and the face
            left = name.endswith('左')
            cut = [open_where(p, [(x > w*.5) if left else (x < w*.5) for x, y in p]) for p in loops]
            loops, flags = [c[0] for c in cut], [c[1] for c in cut]
        ln = pr.find(qn('a:ln'))
        own = None    # a rim or frame drawn as the shape's outline keeps its colour and weight
        if ln is not None:
            colour = ln.find(qn('a:solidFill') + '/' + qn('a:srgbClr'))
            if colour is not None:
                own = colour.get('val'), int(ln.get('w', 12700)) / PX
            pr.remove(ln)
        ln = A('ln'); ln.append(A('noFill')); pr.append(ln)
        shapes.append((sp, loops, flags, w, h, fill.get('val'), 1.18 if small < 26 else 1.85))
        if own:
            outlines[sp] = own
    # one silhouette per garment, so a sleeve does not look stuck on
    def ink(loops, flags, size, width, under=False):
        """The trembling ink path. It may leave the colour by under 1 px, so no white rim shows."""
        k = max(.35, min(1, size/150))
        half = width / 2
        # ink drawn beneath the colour (garment silhouettes) must also stay partly outside it
        # the thinnest point of a ribbon is .3 of its width, so this much outward still touches the colour
        thin = .2 * width
        lo, hi = (-.3, thin) if under else (-(half + .8), thin)
        out = []
        for p, closed in zip(loops, flags):
            area = sum(a[0]*b[1] - b[0]*a[1] for a, b in zip(p, p[1:] + p[:1]))
            sign = -1 if area > 0 else 1    # normals() points inward when the area is positive
            drift = noise(len(p), 30, rng, closed); tremor = noise(len(p), 4, rng, closed)
            off = [max(lo, min(hi, (d*style['drift'] + e*.8) * k)) for d, e in zip(drift, tremor)]
            out.append([(x+nx*o*sign, y+ny*o*sign) for (x, y), (nx, ny), o in zip(p, normals(p, closed), off)])
        return out
    if figure:    # a head of curls is one mass, not a string of outlined beads
        hair = [s[5] for s in shapes if s[5] in HAIR]
        curls = tuple(c for c in dict.fromkeys(hair) if hair.count(c) >= 5)
    else:
        curls = ()
    back = any(word in (group.find('.//' + qn('p:cNvPr')).get('name') or '') for word in BACK_VIEW)
    merged = GARMENTS + (HAIR if back else curls)
    if figure:
        # a figure: every clothing colour is one silhouette, so no sleeve is wrapped up at the shoulder
        merged = tuple(dict.fromkeys(merged + tuple(
            s[5] for s in shapes if s[5] not in SKIN + LIGHT + HAIR)))
    merged = merged if figure or not tidy else ()
    anchors = {}
    for sp, *_ in shapes:    # ink goes under the lowest member that is inked at all
        if sp in cluster:
            anchors.setdefault(cluster[sp], sp)
    for sp, loops, flags, w, h, fill, width in shapes:    # one silhouette under each cluster
        first = cluster.get(sp)
        if first is not None:
            anchors[first].addprevious(ribbon(sp, ink(loops, flags, max(w, h), width*2, True), flags, w, h, width*2, darker(fill), rng))
    for colour in merged:
        pieces = [s for s in shapes if s[5] == colour]
        for sp, loops, flags, w, h, fill, width in pieces:
            pieces[0][0].addprevious(ribbon(sp, ink(loops, flags, max(w, h), width*2, True), flags, w, h, width*2, darker(fill), rng))
    for sp, loops, flags, w, h, fill, width in shapes:
        after = sp
        if w*h > 500:
            g = grain(sp, loops, w, h, fill, rng)
            if g is not None:
                after.addnext(g); after = g
        if sp in outlines or fill not in merged and sp not in cluster and sp not in plain:
            colour, width = outlines.get(sp, (darker(fill), width))
            line = ribbon(sp, ink(loops, flags, max(w, h), width), flags, w, h, width, colour, rng)
            after.addnext(line); after = line
    group[0][0].set('descr', MARK)


def thin(points, tolerance=.25):
    """Indexes of the points that keep a polyline within `tolerance` px (Ramer-Douglas-Peucker)."""
    keep, todo = {0, len(points)-1}, [(0, len(points)-1)]
    while todo:
        a, b = todo.pop()
        (ax, ay), (bx, by) = points[a], points[b]
        dx, dy = bx-ax, by-ay
        length = dx*dx + dy*dy
        far, best = None, tolerance
        for i in range(a+1, b):
            x, y = points[i]
            f = max(0, min(1, ((x-ax)*dx + (y-ay)*dy) / length)) if length else 0
            d = math.hypot(x - ax - dx*f, y - ay - dy*f)
            if d > best:
                far, best = i, d
        if far is not None:
            keep.add(far); todo += [(a, far), (far, b)]
    return sorted(keep)


def compact(paths):
    """Drop points and decimals nobody can see, so the file stays small and quick to edit.

    Runs last, so it cannot change which random wobble a shape gets. Each path may go through it only once: it
    rewrites the units, so a second pass would shrink the drawing."""
    for path in paths:
        if any(e.tag in (qn('a:cubicBezTo'), qn('a:quadBezTo'), qn('a:arcTo')) for e in path):
            continue
        run = []
        def flush():
            if len(run) > 4:
                pts = [(int(e[0].get('x'))/1000, int(e[0].get('y'))/1000) for e in run]
                kept = set(thin(pts))
                for i, e in enumerate(run):
                    if i not in kept:
                        path.remove(e)
            run.clear()
        for e in list(path):
            if e.tag == qn('a:moveTo'):
                flush()
            if e.tag == qn('a:close'):
                flush()
            else:
                run.append(e)
        flush()
        for pt in path.iter(qn('a:pt')):    # tenths of a pixel
            for axis in 'xy':
                pt.set(axis, str(round(int(pt.get(axis)) / 100)))
        for side in 'wh':
            path.set(side, str(max(1, round(int(path.get(side)) / 100))))


def apply(source, out, seed=5, level='loose', tidy=False):
    """level is a name in LEVELS, or a function from a group's name to one."""
    prs = Presentation(source)
    rng = random.Random(seed)
    every = lambda: [path for slide in prs.slides for path in slide._element.iter(qn('a:path'))]
    before = set(every())    # only the geometry made below is compacted
    for slide in prs.slides:
        for shape in slide.shapes:
            if shape.shape_type == MSO_SHAPE_TYPE.GROUP:
                finish_group(shape._element, rng, level(shape.name) if callable(level) else level, tidy)
    uid = 1
    for slide in prs.slides:
        for e in slide._element.iter(qn('p:cNvPr')):
            uid += 1; e.set('id', str(uid))
    compact([path for path in every() if path not in before])
    prs.save(out)
