"""Icon library for the Rayzie shorts: simple sticker-style pictures drawn in code (no outside art).

    icon(img, 'gift:red', x, y, r)      draw one; r is about half the picture's width
    silhouette(img, 'tree', x, y, r, col)   the same shape as a flat one-colour shadow
    python3 -I icons.py                 writes a contact sheet of every icon to $ZUZU_OUT/icons.png
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

COLORS = {  # name: (main, dark outline)
    'red': ((232, 66, 82), (150, 28, 44)), 'blue': ((84, 146, 235), (30, 70, 150)), 'green': ((66, 184, 120), (24, 110, 66)),
    'yellow': ((255, 205, 70), (196, 132, 20)), 'orange': ((255, 150, 40), (170, 80, 10)), 'purple': ((150, 100, 226), (80, 44, 150)),
    'pink': ((255, 128, 176), (170, 50, 100)), 'teal': ((38, 178, 168), (16, 104, 98)), 'white': ((250, 252, 255), (140, 164, 200)),
    'brown': ((160, 112, 70), (92, 58, 32))}
WORD = {'circle': 'circle', 'square': 'square', 'triangle': 'triangle', 'diamond': 'diamond', 'hexagon': 'hexagon', 'oval': 'oval',
        'star': 'star', 'heart': 'heart', 'ball': 'ornament', 'gift': 'gift', 'tree': 'tree', 'snowflake': 'snowflake',
        'mitten': 'mitten', 'bell': 'bell', 'candycane': 'candy cane', 'snowman': 'snowman', 'hat': 'hat', 'mug': 'mug',
        'sun': 'sun', 'cloud': 'cloud', 'flower': 'flower', 'apple': 'apple', 'fish': 'fish', 'balloon': 'balloon',
        'car': 'car', 'boat': 'boat', 'rocket': 'rocket'}
PLURAL_ODD = {'snowman': 'snowmen', 'fish': 'fish'}
DEFAULT_COLOR = {'tree': 'green', 'snowman': 'red', 'bell': 'yellow', 'candycane': 'red', 'mug': 'red', 'sun': 'yellow', 'cloud': 'white',
                 'rocket': 'red', 'snowflake': 'blue', 'star': 'yellow', 'heart': 'red', 'gift': 'red', 'ball': 'red', 'mitten': 'blue',
                 'hat': 'blue', 'balloon': 'red', 'apple': 'red', 'flower': 'pink', 'fish': 'orange', 'car': 'red', 'boat': 'blue',
                 'circle': 'blue', 'square': 'blue', 'triangle': 'green', 'diamond': 'red', 'hexagon': 'purple', 'oval': 'orange'}
COLORABLE = {'circle', 'square', 'triangle', 'diamond', 'hexagon', 'oval', 'star', 'heart', 'ball', 'gift', 'mitten', 'hat',
             'flower', 'balloon', 'apple', 'fish', 'car', 'boat', 'snowflake'}

_FLAT = [None]
def F(c): return c if _FLAT[0] is None else _FLAT[0]
def lite(c, k=0.5): return tuple(int(v + (255 - v) * k) for v in c)
WH = (255, 255, 255)

def parse(s):
    """'gift:red' -> ('gift', 'red'); 'tree' -> ('tree', 'green')."""
    n, _, c = s.partition(':')
    assert n in WORD, f'unknown icon {n!r}'
    c = c or DEFAULT_COLOR.get(n, 'red')
    assert c in COLORS, f'unknown color {c!r}'
    return n, c

def article(w): return 'an' if w[:1] in 'aeiou' else 'a'

def phrase(spec):
    """'ball:blue' -> 'blue ornament'; 'tree' -> 'tree' (the colour is named only when the spec names it)."""
    n, _, c = spec.partition(':')
    assert n in WORD, f'unknown icon {n!r}'
    return f'{c} {WORD[n]}' if c and n in COLORABLE else WORD[n]

def noun(n, plural=False):
    w = WORD[n]
    if not plural: return w
    return PLURAL_ODD.get(n, w + 's')

def rpoly(img, pts, col, w):
    poly(img, pts, col); pline(img, pts, col, w, True)

# ---------------------------------------------------------------- shapes
def i_circle(img, x, y, r, c):
    m, d = c
    circ(img, x, y, r, F(d)); circ(img, x, y, r * .93, F(m))
    ell(img, x, y, r * .63, r * .63, 0, F(WH), max(2, int(r * .09)), 205, 265)

def i_square(img, x, y, r, c):
    m, d = c; a = r * .88
    poly(img, rr_pts(x - a, y - a, 2 * a, 2 * a, r * .22), F(d))
    b = a * .91; poly(img, rr_pts(x - b, y - b, 2 * b, 2 * b, r * .18), F(m))
    pline(img, [(x - r * .45, y - r * .62), (x - r * .62, y - r * .62), (x - r * .62, y - r * .45)], F(WH), max(2, r * .08))

def i_triangle(img, x, y, r, c):
    m, d = c
    def tri(k): return [(x + k * r * math.cos(math.radians(a)), y + .14 * r + k * r * math.sin(math.radians(a))) for a in (-90, 30, 150)]
    rpoly(img, tri(.84), F(d), r * .24); rpoly(img, tri(.68), F(m), r * .22)
    pline(img, [(x - r * .2, y - r * .22), (x - r * .46, y + r * .24)], F(WH), max(2, r * .08))

def i_diamond(img, x, y, r, c):
    m, d = c
    def dm(k): return [(x, y - k * r), (x + .8 * k * r, y), (x, y + k * r), (x - .8 * k * r, y)]
    rpoly(img, dm(.84), F(d), r * .22); rpoly(img, dm(.68), F(m), r * .2)
    pline(img, [(x - r * .32, y - r * .12), (x - r * .05, y - r * .42)], F(WH), max(2, r * .08))

def i_hexagon(img, x, y, r, c):
    m, d = c
    def hx(k): return [(x + k * r * math.cos(math.radians(60 * i)), y + k * r * math.sin(math.radians(60 * i))) for i in range(6)]
    rpoly(img, hx(.86), F(d), r * .2); rpoly(img, hx(.72), F(m), r * .18)
    pline(img, [(x - r * .5, y - r * .1), (x - r * .25, y - r * .52)], F(WH), max(2, r * .08))

def i_oval(img, x, y, r, c):
    m, d = c
    ell(img, x, y, r, r * .72, 0, F(d)); ell(img, x, y, r * .93, r * .65, 0, F(m))
    ell(img, x, y, r * .62, r * .42, 0, F(WH), max(2, int(r * .08)), 195, 250)

def i_star(img, x, y, r, c):
    m, d = c
    rstar(img, x, y, r * 1.04, F(d)); star_body(img, x, y, r * .94, F(m), F(lite(m, .55)))

def i_heart(img, x, y, r, c):
    m, d = c
    def hp(k): return [(x + 16 * math.sin(t) ** 3 * k * r / 17, y - (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * k * r / 17 - .12 * r)
                       for t in (2 * math.pi * i / 56 for i in range(56))]
    poly(img, hp(1.04), F(d)); poly(img, hp(.92), F(m))
    circ(img, x - r * .42, y - r * .42, r * .1, F(WH))

# ---------------------------------------------------------------- things
def i_ball(img, x, y, r, c):
    m, d = c; cy = y + .12 * r; br = .86 * r; gold = (214, 170, 60)
    circ(img, x, y - .95 * r, .17 * r, F(gold), max(2, int(.05 * r)))
    poly(img, rr_pts(x - .24 * r, y - .86 * r, .48 * r, .3 * r, .06 * r), F(gold))
    circ(img, x, cy, br, F(d)); circ(img, x, cy, br * .93, F(m))
    ell(img, x, cy + .06 * br, br * .86, br * .3, 0, F(lite(m, .5)), max(2, int(.09 * r)), 0, 180)
    ell(img, x, cy, br * .63, br * .63, 0, F(WH), max(2, int(.08 * r)), 205, 265)

def i_gift(img, x, y, r, c):
    m, d = c; rib = (255, 232, 150); ribd = (214, 170, 60); bw = .8 * r; y = y + .06 * r
    poly(img, rr_pts(x - bw, y - .26 * r, 2 * bw, 1.14 * r, .1 * r), F(d)); poly(img, rr_pts(x - bw + .06 * r, y - .2 * r, 2 * bw - .12 * r, 1.02 * r, .08 * r), F(m))
    poly(img, rr_pts(x - bw - .1 * r, y - .6 * r, 2 * bw + .2 * r, .42 * r, .08 * r), F(d)); poly(img, rr_pts(x - bw - .04 * r, y - .54 * r, 2 * bw + .08 * r, .3 * r, .06 * r), F(lite(m, .22)))
    poly(img, rr_pts(x - .15 * r, y - .6 * r, .3 * r, 1.46 * r, .03 * r), F(rib))
    ell(img, x - .3 * r, y - .78 * r, .32 * r, .2 * r, -30, F(ribd)); ell(img, x - .3 * r, y - .78 * r, .26 * r, .15 * r, -30, F(rib))
    ell(img, x + .3 * r, y - .78 * r, .32 * r, .2 * r, 30, F(ribd)); ell(img, x + .3 * r, y - .78 * r, .26 * r, .15 * r, 30, F(rib))
    circ(img, x, y - .66 * r, .13 * r, F(ribd))

def i_tree(img, x, y, r, c):
    m, d = c; g1, g2 = (46, 160, 96), (24, 104, 62)
    poly(img, rr_pts(x - .15 * r, y + .62 * r, .3 * r, .36 * r, .04 * r), F((122, 84, 52)))
    for yb, hw, ya in ((.74, .9, -.02), (.3, .72, -.5), (-.14, .54, -.9)):
        tri = [(x - hw * r, y + yb * r), (x + hw * r, y + yb * r), (x, y + ya * r)]
        rpoly(img, tri, F(g2), .12 * r)
        rpoly(img, [(x - (hw - .12) * r, y + (yb - .03) * r), (x + (hw - .12) * r, y + (yb - .03) * r), (x, y + (ya + .13) * r)], F(g1), .1 * r)
    for dx, dy, col in ((-.3, .5, m), (.34, .22, (255, 214, 90)), (-.12, -.04, (90, 160, 255)), (.14, -.42, m), (.0, .6, (255, 214, 90))):
        circ(img, x + dx * r, y + dy * r, .08 * r, F(col))
    star_body(img, x, y - .95 * r, .24 * r, F((255, 205, 70)), F((255, 236, 150)))

def i_snowflake(img, x, y, r, c):
    m, d = c
    for col, w in ((d, .22 * r), (m, .12 * r)):
        for k in range(6):
            a = math.radians(60 * k - 90); ca, sa = math.cos(a), math.sin(a)
            line(img, (x, y), (x + .96 * r * ca, y + .96 * r * sa), F(col), w)
            for f in (.42, .7):
                bx, by = x + .96 * r * f * ca, y + .96 * r * f * sa
                for s in (-1, 1):
                    b = a + s * math.radians(52); L = .3 * r * (1.25 - f * .55)
                    line(img, (bx, by), (bx + L * math.cos(b), by + L * math.sin(b)), F(col), w * .85)
        circ(img, x, y, w * .9, F(col))

def i_mitten(img, x, y, r, c):
    m, d = c; cuff = (232, 240, 252)
    ell(img, x - .6 * r, y + .02 * r, .31 * r, .47 * r, -28, F(d)); ell(img, x - .6 * r, y + .02 * r, .25 * r, .41 * r, -28, F(m))
    poly(img, rr_pts(x - .52 * r, y - .98 * r, 1.04 * r, 1.58 * r, .5 * r), F(d)); poly(img, rr_pts(x - .45 * r, y - .91 * r, .9 * r, 1.44 * r, .44 * r), F(m))
    poly(img, rr_pts(x - .6 * r, y + .5 * r, 1.2 * r, .46 * r, .1 * r), F((150, 176, 214))); poly(img, rr_pts(x - .55 * r, y + .54 * r, 1.1 * r, .38 * r, .08 * r), F(cuff))
    for dy in (-.5, -.2):
        for dx in (-.15, .15): circ(img, x + dx * r, y + (dy + (.14 if dx > 0 else 0)) * r, .05 * r, F(WH))

def i_bell(img, x, y, r, c):
    m, d = c
    circ(img, x, y - .92 * r, .13 * r, F(d))
    for k, col in ((1.0, d), (.9, m)):
        circ(img, x, y - .14 * r, .72 * r * k, F(col))
        poly(img, [(x - .72 * r * k, y - .14 * r), (x + .72 * r * k, y - .14 * r), (x + .98 * r * k, y + .56 * r), (x - .98 * r * k, y + .56 * r)], F(col))
        ell(img, x, y + .56 * r, 1.0 * r * k, .17 * r * k, 0, F(col))
    ell(img, x, y + .58 * r, .98 * r, .15 * r, 0, F(lite(m, .35)))
    circ(img, x, y + .78 * r, .2 * r, F(d)); circ(img, x, y + .78 * r, .15 * r, F(lite(m, .3)))
    ell(img, x, y - .14 * r, .5 * r, .5 * r, 0, F(WH), max(2, int(.07 * r)), 200, 260)

def i_candycane(img, x, y, r, c):
    m, d = c; pts = []
    for i in range(11): pts.append((x + .44 * r, y + .95 * r - i * .13 * r))
    for i in range(1, 15):
        a = math.radians(i * 180 / 14); pts.append((x + .44 * r * math.cos(a) - 0 * r, y - .38 * r - .44 * r * math.sin(a)))
    for i in range(1, 4): pts.append((x - .44 * r, y - .38 * r + i * .1 * r))
    for col, rad in ((d, .21 * r), (WH, .16 * r)):
        for p in pts: circ(img, p[0], p[1], rad, F(col))
    for i, p in enumerate(pts):
        if (i // 3) % 2 == 0: circ(img, p[0], p[1], .16 * r, F(m))

def i_snowman(img, x, y, r, c):
    m, d = c; ol = (150, 176, 214)
    circ(img, x, y + .5 * r, .56 * r, F(ol)); circ(img, x, y + .5 * r, .52 * r, F(WH))
    circ(img, x, y - .36 * r, .42 * r, F(ol)); circ(img, x, y - .36 * r, .39 * r, F(WH))
    for sg in (-1, 1): line(img, (x + sg * .5 * r, y + .35 * r), (x + sg * .98 * r, y + .02 * r), F((122, 84, 52)), .07 * r)
    poly(img, rr_pts(x - .4 * r, y - .74 * r, .8 * r, .1 * r, .04 * r), F((40, 40, 60))); poly(img, rr_pts(x - .26 * r, y - 1.0 * r, .52 * r, .3 * r, .04 * r), F((40, 40, 60)))
    poly(img, [(x - .06 * r, y - .38 * r), (x + .46 * r, y - .3 * r), (x - .06 * r, y - .22 * r)], F((255, 150, 40)))
    for sg in (-1, 1): circ(img, x + sg * .16 * r, y - .5 * r, .05 * r, F((40, 40, 60)))
    poly(img, rr_pts(x - .42 * r, y - .06 * r, .84 * r, .15 * r, .06 * r), F(m)); poly(img, rr_pts(x + .12 * r, y - .02 * r, .14 * r, .4 * r, .05 * r), F(m))
    for dy in (.38, .62): circ(img, x, y + dy * r, .045 * r, F((40, 40, 60)))

def i_hat(img, x, y, r, c):
    m, d = c; y = y + .1 * r
    ell(img, x, y + .1 * r, .74 * r, .74 * r, 0, F(d), -1, 180, 360); ell(img, x, y + .1 * r, .67 * r, .67 * r, 0, F(m), -1, 180, 360)
    poly(img, rr_pts(x - .8 * r, y + .08 * r, 1.6 * r, .42 * r, .14 * r), F(d)); poly(img, rr_pts(x - .74 * r, y + .13 * r, 1.48 * r, .32 * r, .1 * r), F(lite(m, .55)))
    for k in range(-3, 4): line(img, (x + k * .2 * r, y + .15 * r), (x + k * .2 * r, y + .45 * r), F(lite(m, .25)), .05 * r)
    circ(img, x, y - .66 * r, .24 * r, F((140, 164, 200))); circ(img, x, y - .66 * r, .2 * r, F(WH))

def i_mug(img, x, y, r, c):
    m, d = c
    ell(img, x + .62 * r, y + .14 * r, .34 * r, .4 * r, 0, F(d), max(2, int(.16 * r))); ell(img, x + .62 * r, y + .14 * r, .34 * r, .4 * r, 0, F(m), max(2, int(.09 * r)))
    poly(img, rr_pts(x - .62 * r, y - .42 * r, 1.24 * r, 1.2 * r, .22 * r), F(d)); poly(img, rr_pts(x - .56 * r, y - .36 * r, 1.12 * r, 1.08 * r, .18 * r), F(m))
    ell(img, x, y - .42 * r, .62 * r, .15 * r, 0, F((92, 58, 32))); ell(img, x - .2 * r, y - .44 * r, .13 * r, .08 * r, 0, F(WH)); ell(img, x + .14 * r, y - .42 * r, .12 * r, .08 * r, 0, F(WH))
    for dx in (-.2, .2):
        pts = [(x + dx * r + .08 * r * math.sin(i * .9), y - .62 * r - i * .1 * r) for i in range(7)]
        pline(img, pts, F((200, 214, 232)), .06 * r)
    line(img, (x - .4 * r, y - .02 * r), (x - .4 * r, y + .42 * r), F(lite(m, .55)), .08 * r)

def i_sun(img, x, y, r, c):
    m, d = c
    for k in range(8):
        a = math.radians(45 * k); ca, sa = math.cos(a), math.sin(a); pa, pb = -sa, ca
        rpoly(img, [(x + .7 * r * ca + .14 * r * pa, y + .7 * r * sa + .14 * r * pb), (x + .7 * r * ca - .14 * r * pa, y + .7 * r * sa - .14 * r * pb), (x + .98 * r * ca, y + .98 * r * sa)], F(d), .06 * r)
    circ(img, x, y, .62 * r, F(d)); circ(img, x, y, .56 * r, F(m)); circ(img, x - .18 * r, y - .2 * r, .08 * r, F(lite(m, .7)))

def i_cloud(img, x, y, r, c):
    m, d = c
    for k, col in ((1.0, d), (.92, m)):
        for cx, cy, rad in ((-.5, .12, .42), (-.1, -.2, .56), (.42, .02, .46)): circ(img, x + cx * r, y + cy * r + .1 * r, rad * r * k, F(col))
        poly(img, rr_pts(x - .9 * r * k, y + .14 * r, 1.8 * r * k, .46 * r * k, .23 * r * k), F(col))

def i_flower(img, x, y, r, c):
    m, d = c
    poly(img, rr_pts(x - .05 * r, y + .3 * r, .1 * r, .7 * r, .03 * r), F((46, 150, 90))); ell(img, x + .22 * r, y + .72 * r, .22 * r, .1 * r, -30, F((66, 184, 120)))
    for col, k in ((d, 1.0), (m, .88)):
        for i in range(6):
            a = math.radians(60 * i - 90); circ(img, x + .5 * r * math.cos(a), y - .1 * r + .5 * r * math.sin(a), .36 * r * k, F(col))
    circ(img, x, y - .1 * r, .3 * r, F((196, 132, 20))); circ(img, x, y - .1 * r, .25 * r, F((255, 214, 90)))

def i_apple(img, x, y, r, c):
    m, d = c
    for k, col in ((1.0, d), (.92, m)):
        for dx in (-.3, .3): circ(img, x + dx * r, y + .0 * r, .62 * r * k, F(col))
        circ(img, x, y + .22 * r, .66 * r * k, F(col))
    line(img, (x, y - .38 * r), (x + .08 * r, y - .78 * r), F((110, 70, 40)), .09 * r)
    ell(img, x + .3 * r, y - .66 * r, .26 * r, .13 * r, -30, F((66, 184, 120)))
    ell(img, x - .4 * r, y - .12 * r, .2 * r, .26 * r, 25, F(lite(m, .55)), -1, 200, 320)

def i_fish(img, x, y, r, c):
    m, d = c
    poly(img, [(x + .5 * r, y), (x + 1.0 * r, y - .46 * r), (x + .94 * r, y), (x + 1.0 * r, y + .46 * r)], F(d)); poly(img, [(x + .52 * r, y), (x + .9 * r, y - .34 * r), (x + .85 * r, y), (x + .9 * r, y + .34 * r)], F(m))
    poly(img, [(x - .2 * r, y - .5 * r), (x + .2 * r, y - .78 * r), (x + .3 * r, y - .42 * r)], F(d))
    ell(img, x - .1 * r, y, .78 * r, .56 * r, 0, F(d)); ell(img, x - .1 * r, y, .7 * r, .49 * r, 0, F(m))
    ell(img, x + .22 * r, y, .1 * r, .42 * r, 0, F(lite(m, .5)), max(2, int(.07 * r)), 100, 260)
    circ(img, x - .46 * r, y - .1 * r, .12 * r, F(WH)); circ(img, x - .48 * r, y - .1 * r, .06 * r, F((40, 40, 60)))

def i_balloon(img, x, y, r, c):
    m, d = c
    pline(img, [(x, y + .62 * r), (x - .14 * r, y + .8 * r), (x + .12 * r, y + .96 * r), (x - .06 * r, y + 1.08 * r)], F((150, 150, 170)), .04 * r)
    poly(img, [(x - .1 * r, y + .74 * r), (x + .1 * r, y + .74 * r), (x, y + .6 * r)], F(d))
    ell(img, x, y - .22 * r, .72 * r, .86 * r, 0, F(d)); ell(img, x, y - .22 * r, .66 * r, .8 * r, 0, F(m))
    ell(img, x - .06 * r, y - .24 * r, .46 * r, .6 * r, 0, F(WH), max(2, int(.07 * r)), 205, 265)

def i_car(img, x, y, r, c):
    m, d = c; y = y + .05 * r
    poly(img, [(x - .52 * r, y - .12 * r), (x - .3 * r, y - .6 * r), (x + .36 * r, y - .6 * r), (x + .66 * r, y - .12 * r)], F(d))
    poly(img, [(x - .44 * r, y - .14 * r), (x - .26 * r, y - .52 * r), (x + .3 * r, y - .52 * r), (x + .54 * r, y - .14 * r)], F((190, 226, 250)))
    line(img, (x + .04 * r, y - .52 * r), (x + .04 * r, y - .14 * r), F(d), .06 * r)
    poly(img, rr_pts(x - .98 * r, y - .16 * r, 1.96 * r, .66 * r, .24 * r), F(d)); poly(img, rr_pts(x - .92 * r, y - .1 * r, 1.84 * r, .54 * r, .2 * r), F(m))
    circ(img, x + .82 * r, y + .14 * r, .09 * r, F((255, 236, 150)))
    for dx in (-.56, .56):
        circ(img, x + dx * r, y + .5 * r, .3 * r, F((50, 52, 70))); circ(img, x + dx * r, y + .5 * r, .13 * r, F((200, 208, 224)))

def i_boat(img, x, y, r, c):
    m, d = c
    line(img, (x, y - .92 * r), (x, y + .24 * r), F((92, 58, 32)), .06 * r)
    rpoly(img, [(x + .06 * r, y - .86 * r), (x + .06 * r, y + .14 * r), (x + .78 * r, y + .14 * r)], F((150, 176, 214)), .05 * r)
    rpoly(img, [(x + .06 * r, y - .82 * r), (x + .06 * r, y + .1 * r), (x + .7 * r, y + .1 * r)], F(WH), .02 * r)
    rpoly(img, [(x - .06 * r, y - .6 * r), (x - .06 * r, y + .1 * r), (x - .54 * r, y + .1 * r)], F(d), .05 * r)
    rpoly(img, [(x - .06 * r, y - .56 * r), (x - .06 * r, y + .08 * r), (x - .48 * r, y + .08 * r)], F(m), .02 * r)
    poly(img, [(x - 1.0 * r, y + .24 * r), (x + 1.0 * r, y + .24 * r), (x + .68 * r, y + .78 * r), (x - .68 * r, y + .78 * r)], F(d))
    poly(img, [(x - .9 * r, y + .3 * r), (x + .9 * r, y + .3 * r), (x + .62 * r, y + .7 * r), (x - .62 * r, y + .7 * r)], F(m))
    for dx in (-.4, 0, .4): circ(img, x + dx * r, y + .5 * r, .07 * r, F(WH))

def i_rocket(img, x, y, r, c):
    m, d = c
    poly(img, [(x - .18 * r, y + .62 * r), (x + .18 * r, y + .62 * r), (x, y + 1.05 * r)], F((255, 190, 60))); poly(img, [(x - .1 * r, y + .62 * r), (x + .1 * r, y + .62 * r), (x, y + .88 * r)], F((255, 236, 150)))
    for sg in (-1, 1): poly(img, [(x + sg * .36 * r, y + .1 * r), (x + sg * .74 * r, y + .62 * r), (x + sg * .36 * r, y + .5 * r)], F(d))
    ell(img, x, y - .05 * r, .42 * r, .98 * r, 0, F((150, 176, 214))); ell(img, x, y - .05 * r, .37 * r, .93 * r, 0, F((246, 250, 255)))
    ell(img, x, y - .05 * r, .37 * r, .93 * r, 0, F(m), -1, 180, 360) if False else None
    poly(img, [(x - .36 * r, y - .44 * r), (x, y - 1.04 * r), (x + .36 * r, y - .44 * r)], F(d)); poly(img, [(x - .3 * r, y - .46 * r), (x, y - .98 * r), (x + .3 * r, y - .46 * r)], F(m))
    circ(img, x, y - .05 * r, .2 * r, F((150, 176, 214))); circ(img, x, y - .05 * r, .15 * r, F((120, 190, 250)))

ICONS = {n[2:]: f for n, f in globals().items() if n.startswith('i_')}

def icon(img, spec, x, y, r, col=None):
    n, cn = parse(spec) if isinstance(spec, str) else spec
    if col is not None: cn = col
    ICONS[n](img, x, y, r, COLORS[cn])

def silhouette(img, spec, x, y, r, col=(40, 56, 108)):
    """The icon as a flat one-colour shadow. Draws on a small scratch picture so soft edges blend properly."""
    n, cn = parse(spec) if isinstance(spec, str) else spec
    pad = int(r * 1.25) + 8; S = 2 * pad
    ox, oy = int(round(x)) - pad, int(round(y)) - pad
    X0, Y0, X1, Y1 = max(ox, 0), max(oy, 0), min(ox + S, img.shape[1]), min(oy + S, img.shape[0])
    if X0 >= X1 or Y0 >= Y1: return
    key = (255, 0, 255); tmp = np.empty((S, S, 3), np.uint8); tmp[:] = key
    _FLAT[0] = col
    try: ICONS[n](tmp, pad + (x - int(round(x))), pad + (y - int(round(y))), r, COLORS[cn])
    finally: _FLAT[0] = None
    a = np.clip(tmp[..., 1].astype(np.float32) / max(col[1], 1), 0, 1)[..., None]
    roi = img[Y0:Y1, X0:X1]; a = a[Y0 - oy:Y1 - oy, X0 - ox:X1 - ox]
    roi[:] = (roi.astype(np.float32) * (1 - a) + np.array(col, np.float32) * a).astype(np.uint8)

if __name__ == '__main__':
    cols = 7; names = sorted(ICONS); rows = (len(names) + cols - 1) // cols
    img = np.full((rows * 250 + 40, cols * 250 + 40, 3), (255, 240, 224), np.uint8)
    for i, n in enumerate(names):
        cx, cy = 145 + (i % cols) * 250, 145 + (i // cols) * 250
        icon(img, n + (':' + ('red' if n in COLORABLE and i % 3 == 0 else 'blue' if i % 3 == 1 else 'green') if n in COLORABLE else ''), cx, cy, 90)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(img).save(f'{OUT}/icons.png')
    sil = np.full_like(img, (255, 240, 224))
    for i, n in enumerate(names):
        silhouette(sil, n, 145 + (i % cols) * 250, 145 + (i // cols) * 250, 90)
    Image.fromarray(sil).save(f'{OUT}/icons_sil.png'); print(len(names), 'icons', names)
