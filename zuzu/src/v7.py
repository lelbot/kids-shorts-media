import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 25.6
R0 = [3.0, 8.8, 14.6]; FIN = 20.8
CEN = (540, 790)
KIND = [dict(name='Circle', col=(255, 120, 132), dk=(160, 46, 70), cap='A circle!\nRound and round!'),
        dict(name='Square', col=(80, 176, 255), dk=(24, 88, 168), cap='A square!\nFour sides, all the same!'),
        dict(name='Triangle', col=(100, 196, 116), dk=(30, 116, 58), cap='A triangle!\n3 sides and 3 corners!')]
TRAY = [(400, 1150), (560, 1150), (720, 1150)]; FINX = [190, 520, 830]; FINY = 760
HOME = (150, 1195, 95)
BG = vgrad((186, 234, 232), (236, 250, 246))
for cx, cy, sc_ in ((190, 330, 1.0), (890, 560, 0.8), (140, 1000, 0.7), (940, 980, 0.9)):
    for dx, dy, r in ((-60, 10, 44), (-10, -14, 58), (50, 4, 48), (100, 14, 34)):
        circ(BG, cx + dx * sc_, cy + dy * sc_, r * sc_, (228, 246, 244))
hills(BG, (240, 252, 250), (226, 246, 242))
SN = Snow(34, seed=33, col=(255, 255, 255), rmin=3, rmax=7)
VOICE = [(0.3, "Three shapes, three snowflakes!"), (R0[0] + 0.5, "A circle! It goes round and round."), (R0[1] + 0.5, "A square! Four sides, all the same."),
         (R0[2] + 0.5, "A triangle! Three sides and three corners."), (FIN + 0.3, "Circle, square, triangle. Great shapes!")]

def ngon(cx, cy, r, ang, n): return [(cx + r * math.cos(math.radians(ang + 360.0 * i / n)), cy + r * math.sin(math.radians(ang + 360.0 * i / n))) for i in range(n)]

def corners(k, x, y, s, rot):
    if k == 1: return xf([(x + px * s, y + py * s) for px, py in ((-170, -170), (170, -170), (170, 170), (-170, 170))], x, y, rot)
    return xf([(x + px * s, y + py * s) for px, py in ngon(0, 0, 230, -90, 3)], x, y, rot)

def shape(img, k, x, y, s, rot):
    if s <= 0.02: return
    c, d = KIND[k]['col'], KIND[k]['dk']
    if k == 0:
        circ(img, x, y, 190 * s, c); circ(img, x, y, 190 * s, d, max(2, int(9 * s)))
        ell(img, x, y, 140 * s, 140 * s, 0, (255, 255, 255), max(2, int(12 * s)), 200, 250)
    elif k == 1:
        pts = xf(rr_pts(x - 170 * s, y - 170 * s, 340 * s, 340 * s, 10 * s), x, y, rot)
        poly(img, pts, c); pline(img, pts, d, max(2, 9 * s), True)
    else:
        pts = corners(2, x, y, s, rot); poly(img, pts, c); pline(img, pts, d, max(2, 10 * s), True)

def flake(img, k, x, y, s, ra, col, dk):
    if s <= 0.04: return
    segs, discs, polys = [], [], []
    def arm(ang, L):
        d = (math.cos(math.radians(ang)), math.sin(math.radians(ang))); e = (x + d[0] * L * s, y + d[1] * L * s); segs.append(((x, y), e)); return d, e
    if k == 0:
        for a in range(6):
            d, e = arm(ra + 60 * a - 90, 190); discs += [(e[0], e[1], 28 * s), (x + d[0] * 100 * s, y + d[1] * 100 * s, 13 * s)]
        discs.append((x, y, 36 * s))
    elif k == 1:
        for a in range(4): d, e = arm(ra + 90 * a, 190); polys.append(ngon(e[0], e[1], 46 * s, ra + 90 * a + 45, 4))
        for a in range(4): d, e = arm(ra + 45 + 90 * a, 125); polys.append(ngon(e[0], e[1], 30 * s, ra + 45 + 90 * a + 45, 4))
        polys.append(ngon(x, y, 54 * s, ra + 45, 4))
    else:
        for a in range(3):
            ang = ra - 90 + 120 * a; d, e = arm(ang, 190); polys.append(ngon(e[0] + d[0] * 12 * s, e[1] + d[1] * 12 * s, 56 * s, ang + 180, 3))
        for a in range(3):
            ang = ra - 30 + 120 * a; d, e = arm(ang, 120); polys.append(ngon(e[0] + d[0] * 6 * s, e[1] + d[1] * 6 * s, 34 * s, ang, 3))
        polys.append(ngon(x, y, 62 * s, ra - 90, 3))
    for a, b in segs: line(img, a, b, dk, 24 * s)
    for cx, cy, r in discs: circ(img, cx, cy, r + 6 * s, dk)
    for p in polys: poly(img, p, dk); pline(img, p, dk, 12 * s, True)
    for a, b in segs: line(img, a, b, WHITE, 12 * s)
    for cx, cy, r in discs: circ(img, cx, cy, r, WHITE)
    for p in polys: poly(img, p, WHITE)
    if k == 0: circ(img, x, y, 16 * s, col)
    elif k == 1: poly(img, ngon(x, y, 28 * s, ra + 45, 4), col)
    else: poly(img, ngon(x, y, 32 * s, ra - 90, 3), col)

def flake_state(i, t):
    rt = t - R0[i]
    if rt < 3.8: return None
    s = eob(prog(rt, 3.8, 0.6)); x, y = CEN; ra = 18 * (t - R0[i])
    if rt >= 5.3:
        u = eio(prog(rt, 5.3, 0.7)); x = lerp(CEN[0], TRAY[i][0], u); y = lerp(CEN[1], TRAY[i][1], u) - 160 * math.sin(math.pi * u); s = lerp(s, 0.34, u)
        if t >= FIN + 0.15 * i:
            v = eio(prog(t, FIN + 0.15 * i, 0.7)); x = lerp(TRAY[i][0], FINX[i], v); y = lerp(TRAY[i][1], FINY, v); s = lerp(0.34, 0.66, v)
            y += hop(t, FIN + 1.1 + 0.4 * i, 55)
    return x, y, s, ra

def zstate(t):
    x, y, R, mood, wv, look, rot = HOME[0], HOME[1], HOME[2], 'happy', None, (0.8, -0.6), 0.0
    if t < 3.0: x, y, R, mood, wv, look = 540, 1050, 250, 'cheer', t * 9, (0, 0)
    else:
        k = eio(prog(t, 2.6, 0.8)); x, y, R = lerp(540, HOME[0], k), lerp(1050, HOME[1], k), lerp(250, HOME[2], k)
        mood, wv = ('cheer' if k < 0.5 else 'happy'), (t * 9 if k < 0.9 else None)
    for r0 in R0:
        if r0 + 3.7 <= t < r0 + 4.7: mood = 'wow'
    if t >= FIN:
        j = abs(math.sin((t - FIN) * math.pi * 1.4)); mood, y, rot = 'cheer', y - 70 * j, 6 * math.sin((t - FIN) * 8)
    return x, y, R, mood, wv, look, rot

def draw(t):
    img = BG.copy(); SN.draw(img, t)
    if R0[0] + 5.6 <= t < FIN: rrect(img, 330, 1212, 460, 14, 7, (196, 226, 222))
    for i in range(3):
        st = flake_state(i, t)
        if st and t >= R0[i] + 5.3: flake(img, i, st[0], st[1], st[2], st[3], KIND[i]['col'], KIND[i]['dk'])
    for i in range(3):
        rt = t - R0[i]; K = KIND[i]
        if not (0 <= rt < 5.4): continue
        x, y = CEN[0], CEN[1] + (50 if i == 2 else 0)
        if rt >= 0.3 and rt < 4.4:
            sc = eob(prog(rt, 0.3, 0.5)) * (1 - eio(prog(rt, 3.6, 0.6)))
            rot = 360 * eoc(prog(rt, 0.3, 0.9)) if i > 0 else 0
            shape(img, i, x, y, sc, rot)
            if sc > 0.9 and rt < 3.7:
                if i == 0:
                    ang = -90 + 360 * eio(prog(rt, 1.3, 2.0))
                    if ang > -89: ell(img, x, y, 190, 190, 0, WHITE, 16, -90, ang)
                    spark(img, x + 190 * math.cos(math.radians(ang)), y + 190 * math.sin(math.radians(ang)), 34, WHITE, t * 120)
                else:
                    cs = corners(i, x, y, 1.0, rot); n = 4 if i == 1 else 3
                    for e in range(n):
                        te = 1.3 + 0.5 * e; u = eoc(prog(rt, te, 0.3))
                        if u <= 0: continue
                        a, b = cs[e], cs[(e + 1) % n]; line(img, a, (lerp(a[0], b[0], u), lerp(a[1], b[1], u)), WHITE, 18)
                        mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2; dx, dy = mx - x, my - (y if i == 1 else y + 0); L = math.hypot(dx, dy) or 1
                        txt(img, str(e + 1), 80, mx + dx / L * 85, my + dy / L * 85, t, R0[i] + te, col=K['col'], stroke=K['dk'], sw=8)
                    if i == 2:
                        for e in range(3):
                            tc = 2.9 + 0.28 * e; sc2, al = pop(t, R0[i] + tc, 0.3)
                            if al > 0: circ(img, cs[e][0], cs[e][1], 24 * sc2, WHITE); circ(img, cs[e][0], cs[e][1], 24 * sc2, K['dk'], 5)
        if rt >= 3.8 and rt < 5.3:
            st = flake_state(i, t); flake(img, i, st[0], st[1], st[2], st[3], K['col'], K['dk']); burst(img, t, R0[i] + 3.8, CEN[0], CEN[1], 10, 300, 22)
        if rt < 3.7:
            txt(img, K['name'], 130, 540, 260, t, R0[i], R0[i] + 3.7, col=K['col'], stroke=K['dk'], sw=12)
            txt(img, K['cap'], 66, 540, 1385, t, R0[i] + 1.0, R0[i] + 3.7, sw=8)
        elif rt < 5.3:
            txt(img, 'Snowflake time!', 100, 540, 260, t, R0[i] + 3.75, R0[i] + 5.3, col=WHITE, stroke=K['dk'], sw=10)
            txt(img, 'A %s snowflake!' % K['name'].lower(), 66, 540, 1385, t, R0[i] + 3.95, R0[i] + 5.3, sw=8)
    txt(img, "Three shapes,\nthree snowflakes!", 108, 540, 470, t, 0.2, 2.9, sw=12)
    if t >= FIN:
        for i in range(3): txt(img, KIND[i]['name'], 64, FINX[i], 960, t, FIN + 0.5 + 0.35 * i, col=KIND[i]['col'], stroke=KIND[i]['dk'], sw=10)
        txt(img, 'Circle, square, triangle.\nGreat shapes!', 62, 540, 1385, t, FIN + 1.8, sw=8)
        burst(img, t, FIN + 0.1, 540, FINY, 10, 360, 24)
    x, y, R, mood, wv, look, rot = zstate(t)
    zz(img, t, x, y, R, mood, rot, 1.0, look, wv, bob=False)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=112, seed=7, order=(3, 0, 1, 2), density=0.5), 0, 0.5)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45); A(whoosh(0.4, seed=2), 2.6)
    for i in range(3):
        r = R0[i]
        A(whoosh(0.4, 0.2, seed=10 + i), r); A(popfx(640, 0.5), r + 0.3); A(thump(), r + 0.75)
        n = 4 if i == 1 else (3 if i == 2 else 0)
        for e in range(n): A(bell(midif(72 + 2 * e), 0.6, 0.35, 5), r + 1.3 + 0.5 * e)
        if i == 0:
            for q in range(10): A(blip(900 + 60 * q, 0.07, 0.14), r + 1.4 + 0.2 * q)
        if i == 2:
            for e in range(3): A(tick(0.3), r + 2.9 + 0.28 * e); A(popfx(700 + 40 * e, 0.3), r + 2.9 + 0.28 * e)
        A(whoosh(0.5, 0.25, seed=20 + i), r + 3.6); A(tada(0.3), r + 3.8); A(sparkle(i, 7, 0.22), r + 3.85)
        A(whoosh(0.5, 0.16, seed=30 + i), r + 5.3); A(plop(0.35), r + 6.0)
    A(tada(), FIN); A(sparkle(7, 8, 0.25), FIN + 0.1); A(sparkle(8, 6, 0.2), FIN + 1.0)
    for i in range(3): A(popfx(600 + 80 * i, 0.4), FIN + 1.1 + 0.4 * i)
    A(whoosh(0.4, seed=40), FIN + 1.7); A(bell(midif(84), 1.2, 0.3, 3), FIN + 2.0)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v7', 'Zuzu-V7-shape-snowflakes.mp4', [4.5, 11.3, 12.8, 16.2, 18.2, 19.6, 22.6, 25.0], DUR, audio)
