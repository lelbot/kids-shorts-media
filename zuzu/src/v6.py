import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 22.0
LENS = (540, 770); LR = 200
TRAY = [(400, 1150), (560, 1150), (720, 1150)]
FINX = [230, 540, 850]; FINY = 740
FIN = 18.4
HOME = (150, 1195, 95)
RND = [dict(name='Red', col=RED, dk=(130, 22, 40), t0=3.6, side=(1400, 600), cap='A red mitten!'),
       dict(name='Blue', col=(60, 110, 235), dk=(20, 40, 130), t0=8.6, side=(-300, 640), cap='A blue hat!'),
       dict(name='Yellow', col=GOLD, dk=(150, 96, 0), t0=13.6, side=(540, -300), cap="Yellow!\nThat's me!")]
BG = vgrad((196, 228, 250), (246, 250, 255))
for cx, cy, sc_ in ((200, 330, 1.0), (880, 520, 0.8), (150, 980, 0.7), (930, 1010, 0.9)):
    for dx, dy, r in ((-60, 10, 44), (-10, -14, 58), (50, 4, 48), (100, 14, 34)):
        circ(BG, cx + dx * sc_, cy + dy * sc_, r * sc_, (236, 245, 254))
hills(BG, (244, 249, 255), (232, 242, 254))
SN = Snow(34, seed=21, col=(255, 255, 255), rmin=3, rmax=7)

VOICE = [(0.3, "Let's go on a color hunt!"), (3.7, "I see something red!"), (5.0, "Red! A red mitten!"), (8.7, "I see something blue!"),
         (10.0, "Blue! A blue hat!"), (13.7, "I see something yellow!"), (15.1, "Yellow! That's me!"), (19.0, "Go on your own color hunt with a grown-up!")]

def S(pts, x, y, s): return [(x + px * s, y + py * s) for px, py in pts]

def mitten(img, x, y, s, col, dk):
    poly(img, S(rr_pts(-72, -104, 144, 196, 64), x, y, s), dk); poly(img, S(rr_pts(-65, -97, 130, 182, 58), x, y, s), col)
    ell(img, x - 84 * s, y + 6 * s, 38 * s, 60 * s, -26, dk); ell(img, x - 82 * s, y + 6 * s, 31 * s, 53 * s, -26, col)
    poly(img, S(rr_pts(-80, 62, 160, 64, 18), x, y, s), (208, 218, 236)); poly(img, S(rr_pts(-74, 66, 148, 54, 14), x, y, s), (250, 251, 255))
    for k in range(4): poly(img, S(rr_pts(-56 + 34 * k, 70, 14, 46, 5), x, y, s), (236, 240, 250))
    spark(img, x + 4 * s, y - 28 * s, 34 * s, WHITE, 0)

def beanie(img, x, y, s, col, dk):
    ell(img, x, y + 14 * s, 124 * s, 124 * s, 0, dk, -1, 180, 360); ell(img, x, y + 14 * s, 112 * s, 112 * s, 0, col, -1, 180, 360)
    for k in (-1, 0, 1): pline(img, [(x + k * 44 * s + 8 * s * math.sin(a), y + 14 * s - a * 36 * s) for a in np.linspace(0, 2.7, 10)], (140, 176, 250), max(3, 8 * s))
    poly(img, S(rr_pts(-134, 8, 268, 78, 26), x, y, s), dk); poly(img, S(rr_pts(-126, 14, 252, 66, 22), x, y, s), (120, 156, 245))
    circ(img, x, y - 112 * s, 42 * s, (205, 216, 236)); circ(img, x, y - 112 * s, 38 * s, WHITE)

def lens_back(img, x, y, r): circ(img, x, y, r, WHITE)

def lens_ring(img, x, y, r):
    a = math.radians(36); c, sn = math.cos(a), math.sin(a)
    line(img, (x + (r - 6) * c, y + (r - 6) * sn), (x + (r + 150 * r / LR) * c, y + (r + 150 * r / LR) * sn), (96, 66, 46), max(3, 40 * r / LR))
    line(img, (x + (r - 6) * c, y + (r - 6) * sn), (x + (r + 150 * r / LR) * c, y + (r + 150 * r / LR) * sn), (160, 112, 78), max(2, 26 * r / LR))
    circ(img, x, y, r, (96, 110, 150), max(3, int(26 * r / LR)))
    circ(img, x, y, r - 8 * r / LR, (200, 214, 240), max(2, int(8 * r / LR)))
    ell(img, x, y, r * 0.74, r * 0.74, 0, WHITE, max(2, int(9 * r / LR)), 195, 245)

def item(img, i, x, y, s):
    if s <= 0.02: return
    if i == 0: mitten(img, x, y, s, RND[0]['col'], RND[0]['dk'])
    elif i == 1: beanie(img, x, y + 20 * s, s, RND[1]['col'], RND[1]['dk'])
    else: star_body(img, x, y, 118 * s, GOLD, GOLD2)

def lens_state(i, t):
    r = RND[i]; rt = t - r['t0']
    u = eio(prog(rt, 0.3, 0.8)); sx, sy = r['side']
    s = 1.0 - eio(prog(rt, 3.7, 0.5))
    return lerp(sx, LENS[0], u) + 4 * math.sin(t * 3) * u, lerp(sy, LENS[1], u), s

def item_state(i, t):
    rt = t - RND[i]['t0']
    sc, al = pop(t, RND[i]['t0'] + 1.4, 0.42)
    x, y, s = LENS[0], LENS[1], sc
    if rt >= 3.8:
        u = eio(prog(rt, 3.8, 0.8)); x = lerp(LENS[0], TRAY[i][0], u); y = lerp(LENS[1], TRAY[i][1], u) - 150 * math.sin(math.pi * u); s = lerp(1.0, 0.42, u)
        if t >= FIN + 0.15 * i:
            v = eio(prog(t, FIN + 0.15 * i, 0.7)); x = lerp(TRAY[i][0], FINX[i], v); y = lerp(TRAY[i][1], FINY, v); s = lerp(0.42, 0.78, v)
            y += hop(t, FIN + 1.1 + 0.4 * i, 55)
    return x, y, s, al

def zstate(t):
    x, y, R, mood, wv, look, rot = HOME[0], HOME[1], HOME[2], 'happy', None, (0.8, -0.6), 0.0
    if t < 3.0: x, y, R, mood, wv, look = 540, 1050, 250, 'cheer', t * 9, (0, 0)
    else:
        k = eio(prog(t, 3.0, 0.8)); x, y, R = lerp(540, HOME[0], k), lerp(1050, HOME[1], k), lerp(250, HOME[2], k)
        mood, wv = ('cheer' if k < 0.5 else 'happy'), (t * 9 if k < 0.9 else None)
    for i in (0, 1):
        rt = t - RND[i]['t0']
        if 1.4 <= rt < 2.6: mood = 'wow'
    rt = t - RND[2]['t0']; inlens = False
    if 0.2 <= rt < 4.0:
        a = eio(prog(rt, 0.2, 0.9)) * (1 - eio(prog(rt, 3.3, 0.7)))
        x, y, R = lerp(x, LENS[0], a), lerp(y, LENS[1], a), lerp(R, 150, a); look = (0, 0); inlens = a > 0.5
        mood = 'wow' if rt < 1.8 else 'cheer'
        if 1.8 <= rt < 3.3: rot = 5 * math.sin((rt - 1.8) * 7)
    if t >= FIN:
        j = abs(math.sin((t - FIN) * math.pi * 1.4)); mood, y, rot = 'cheer', y - 70 * j, 6 * math.sin((t - FIN) * 8)
    return x, y, R, mood, wv, look, rot, inlens

def draw(t):
    img = BG.copy(); SN.draw(img, t)
    x, y, R, mood, wv, look, rot, inlens = zstate(t)
    def drawz(): zz(img, t, x, y, R, mood, rot, 1.0, look, wv, bob=False)
    if RND[0]['t0'] + 3.6 <= t < FIN: rrect(img, 330, 1212, 460, 14, 7, (206, 218, 238))
    for i in range(3):
        if t >= RND[i]['t0'] + 3.8:
            ix, iy, s, al = item_state(i, t); item(img, i, ix, iy, s)
    for i in range(3):
        rt = t - RND[i]['t0']
        if 0 <= rt < 4.4:
            lx, ly, ls = lens_state(i, t)
            if ls > 0.03:
                lens_back(img, lx, ly, LR * ls)
                if rt < 3.8 and rt >= 1.4:
                    ix, iy, s, al = item_state(i, t)
                    if i < 2: item(img, i, lx, ly, s * ls)
                if i == 2 and inlens: drawz()
                lens_ring(img, lx, ly, LR * ls)
    for i in range(3):
        r = RND[i]; rt = t - r['t0']
        if 0 <= rt < 3.9:
            txt(img, 'I see something...', 66, 540, 215, t, r['t0'], r['t0'] + 3.9, sw=8)
            txt(img, r['name'] + '!', 150, 540, 365, t, r['t0'] + 1.8, r['t0'] + 3.9, col=r['col'], stroke=r['dk'], sw=14)
            txt(img, r['cap'], 76 if i < 2 else 66, 540, 1385, t, r['t0'] + 2.0, r['t0'] + 3.9, sw=9)
        burst(img, t, r['t0'] + 1.4, LENS[0], LENS[1], 8, 230, 20)
    txt(img, "Let's go on a\ncolor hunt!", 110, 540, 470, t, 0.2, 3.2, sw=12)
    if t >= FIN:
        for i in range(3):
            txt(img, RND[i]['name'], 84, FINX[i], 930, t, FIN + 0.5 + 0.35 * i, col=RND[i]['col'], stroke=RND[i]['dk'], sw=10)
        txt(img, 'Go on your own color hunt\nwith a grown-up!', 58, 540, 1385, t, FIN + 1.8, sw=8)
        burst(img, t, FIN + 0.1, 540, 740, 10, 360, 24)
    if not (RND[2]['t0'] + 0.2 <= t - 0 < RND[2]['t0'] + 4.0 and inlens): drawz()
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=104, seed=6, order=(1, 2, 3, 0), density=0.5), 0, 0.5)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45); A(whoosh(0.4, seed=2), 2.8)
    for i, (n, nt) in enumerate(((72, 'a'), (76, 'b'), (79, 'c'))):
        t0 = RND[i]['t0']
        A(whoosh(0.7, 0.2, seed=20 + i), t0 + 0.2); A(blip(900, 0.09, 0.25), t0 + 0.05)
        A(popfx(700, 0.5), t0 + 1.4); A(bell(midif(n), 1.1, 0.45, 3.2), t0 + 1.45); A(sparkle(i, 5, 0.2), t0 + 1.5)
        A(whoosh(0.5, 0.18, seed=30 + i), t0 + 3.8); A(plop(0.35), t0 + 4.55)
    A(boing(0.3), RND[2]['t0'] + 1.9)
    A(tada(), FIN); A(sparkle(7, 8, 0.25), FIN + 0.1); A(sparkle(8, 6, 0.2), FIN + 1.0)
    for i in range(3): A(popfx(600 + 80 * i, 0.4), FIN + 1.1 + 0.4 * i)
    A(whoosh(0.4, seed=40), FIN + 1.7); A(bell(midif(84), 1.2, 0.3, 3), FIN + 2.0)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v6', 'Zuzu-V6-color-hunt.mp4', [1.5, 4.6, 6.4, 7.9, 9.6, 11.0, 12.5, 14.6, 16.0, 17.6, 19.6, 21.2], DUR, audio)
