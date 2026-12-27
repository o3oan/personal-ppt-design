"""Reshape the standard standing figure into other body types."""
from pptx.oxml.ns import qn
import handline as H

# How wide each body type is compared with the standard one, from crown (y=140px) to feet.
BODIES = {
    '寬肩': [(140, 1), (232, 1.04), (252, 1.34), (270, 1.36), (340, 1.16), (385, 1.0), (600, .98)],
    '圓潤': [(140, 1.06), (180, 1.1), (210, 1.28), (232, 1.34), (262, 1.34), (305, 1.54), (355, 1.7),
           (395, 1.66), (450, 1.44), (520, 1.25), (600, 1.12)],
}


def factor(profile, y):
    for (a, f), (b, g) in zip(profile, profile[1:]):
        if y <= b:
            return f + (g-f) * max(0, min(1, (y-a) / (b-a)))
    return profile[-1][1]


ARM = 41 * 1.28    # distance from the body's middle to the middle of a hanging arm, on the library page (px)
# A heavier figure has thicker arms that taper down into bigger hands, not sleeves that balloon.
LIMBS = {'圓潤': dict(shift=[(240, 1.18), (300, 1.36), (340, 1.46), (400, 1.5)], thick=1.3, hand=1.36)}


def box(s):
    return s.left / H.PX, s.top / H.PX, (s.left+s.width) / H.PX, (s.top+s.height) / H.PX


def reshape(group, profile, limbs=None):
    centre = (group.left + group.width/2) / H.PX
    hands = [box(s) for s in group.shapes if s.name == '手掌與腕部'] if limbs else []
    wrist = None
    for s in group.shapes:    # short-sleeved arm and hand in one piece: its lower end grows like a hand
        if limbs and s.name == '裸臂手':
            x0, y0, x1, y1 = box(s)
            wrist = y0 + (y1-y0) * (196-112) / (228-112)
            hands.append((x0, wrist, x1, y1))
    for shape in list(group.shapes):
        sp = shape._element; pr = sp.find(qn('p:spPr'))
        w, h, subs, old = H.read(pr)
        if not subs:
            continue
        x0, y0 = shape.left / H.PX, shape.top / H.PX
        loops = [H.resample(H.flatten(c), 2.0, c[-1][0] == 'close') if len(c) > 1 else [] for c in subs]
        flags = [c[-1][0] == 'close' for c in subs]
        left_, top_, right_, bottom_ = box(shape)
        hand = next((b for b in hands if left_ >= b[0]-3 and right_ <= b[2]+3 and top_ >= b[1]-3 and bottom_ <= b[3]+3), None)
        one_side = right_ < centre-8 or left_ > centre+8
        if limbs and shape.name == '裸臂手':
            axis = centre + (ARM if left_ > centre else -ARM)
            moved = centre + (axis-centre) * factor(limbs['shift'], wrist)
            k = limbs['hand']
            new = [[(moved + (x0+x-axis)*k, wrist + (y0+y-wrist)*k) if y0+y > wrist else
                    (axis + (axis-centre) * (factor(limbs['shift'], y0+y)-1) + (x0+x-axis)*limbs['thick'], y0+y)
                    for x, y in p] for p in loops]
        elif hand:    # the hand and its finger creases grow together, from the wrist
            mid = (hand[0]+hand[2]) / 2
            moved = centre + (mid-centre) * factor(limbs['shift'], hand[1])
            k = limbs['hand']
            new = [[(moved + (x0+x-mid)*k, hand[1] + (y0+y-hand[1])*k) for x, y in p] for p in loops]
        elif limbs and shape.name == '袖口接合':
            mid = x0 + w/2
            moved = centre + (mid-centre) * factor(limbs['shift'], y0)
            new = [[(moved + (x0+x-mid)*limbs['thick'], y0+y) for x, y in p] for p in loops]
        elif limbs and one_side and top_ < 300 and 280 < bottom_ < 425:    # sleeves (long or short) and their seams
            axis = centre + (ARM if left_ > centre else -ARM)
            new = [[(axis + (axis-centre) * (factor(limbs['shift'], y0+y)-1) + (x0+x-axis)*limbs['thick'], y0+y)
                    for x, y in p] for p in loops]
        elif shape.name in ('手掌與腕部', '袖口接合'):    # hands move out with the arm but stay hand-sized
            mid, cy = x0 + w/2, y0 + h/2
            moved = centre + (mid-centre) * factor(profile, cy)
            grow = 1 + (factor(profile, cy) - 1) * .3
            new = [[(moved + (x0+x-mid)*grow, y0+y) for x, y in p] for p in loops]
        else:
            new = [[(centre + (x0+x-centre) * factor(profile, y0+y), y0+y) for x, y in p] for p in loops]
        xs = [x for p in new for x, y in p]; ys = [y for p in new for x, y in p]
        left, width = min(xs), max(1, max(xs) - min(xs))
        top, height = min(ys), max(1, max(ys) - min(ys))
        local = [[(x-left, y-top) for x, y in p] for p in new]
        shape.left, shape.width = int(left*H.PX), int(width*H.PX)
        shape.top, shape.height = int(top*H.PX), int(height*H.PX)
        old.addprevious(H.geometry(local, flags, width, height)); pr.remove(old)
    group._element.recalculate_extents()
