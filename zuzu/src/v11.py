import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 25.6
R0 = [3.2, 9.7, 16.2]; OUT0 = 22.9
GRID = [(340, 570), (760, 570), (340, 960), (760, 960)]; GS = 1.2; RING = [170, 170, 120]
ODD = [3, 1, 2]
ANS = ['The red one!', 'The square!', 'The little star!']
YES = ['Yes! The red one!', 'Yes! The square!', 'Yes! The little star!']
HOME = (150, 1195, 95)
BG = vgrad((255, 232, 204), (255, 248, 238))
rr_ = random.Random(9)
for _ in range(26):
    x, y, r = rr_.uniform(40, 1040), rr_.uniform(60, 1500), rr_.uniform(10, 26)
    circ(BG, x, y, r, rr_.choice([(255, 220, 190), (255, 238, 196), (255, 214, 214), (228, 236, 255)]))
hills(BG, (255, 252, 244), (252, 244, 232))
VOICE = [(0.3, "Which one is different? Think!"), (R0[0] + 4.5, "Yes! The red one!"), (R0[1] + 0.3, "Which one is different? Think!"),
         (R0[1] + 4.5, "Yes! The square!"), (R0[2] + 0.3, "One more! Which one is different?"), (R0[2] + 4.5, "Yes! The little star! Great looking!")]
BLUEB = ((84, 146, 235), (30, 70, 150)); REDB = ((232, 66, 82), (150, 28, 44)); TEALB = ((38, 178, 168), (16, 104, 98))

def snowball(img, x, y, s, cd):
    circ(img, x, y, 120 * s, cd[1]); circ(img, x, y, 112 * s, cd[0])
    ell(img, x, y, 76 * s, 76 * s, 0, (255, 255, 255), max(2, int(11 * s)), 205, 265)

def tshape(img, x, y, s, square):
    c, d = TEALB
    if square:
        poly(img, [(x + px * s, y + py * s) for px, py in rr_pts(-108, -108, 216, 216, 24)], d); poly(img, [(x + px * s, y + py * s) for px, py in rr_pts(-100, -100, 200, 200, 20)], c)
        pline(img, [(x - 52 * s, y - 70 * s), (x - 70 * s, y - 70 * s), (x - 70 * s, y - 52 * s)], (255, 255, 255), max(2, 10 * s))
    else:
        circ(img, x, y, 118 * s, d); circ(img, x, y, 110 * s, c); ell(img, x, y, 76 * s, 76 * s, 0, (255, 255, 255), max(2, int(11 * s)), 205, 265)

def bigstar(img, x, y, s, R):
    rstar(img, x, y, R * s + 7, (196, 132, 20)); star_body(img, x, y, R * s, GOLD, GOLD2)

def item(img, rd, i, x, y, s):
    if s <= 0.02: return
    s *= GS; odd = i == ODD[rd]
    if rd == 0: snowball(img, x, y, s, REDB if odd else BLUEB)
    elif rd == 1: tshape(img, x, y, s, odd)
    else: bigstar(img, x, y, s, 70 if odd else 140)

def zstate(t):
    x, y, R, mood, wv, look, rot = HOME[0], HOME[1], HOME[2], 'happy', None, (0.7, -0.7), 0.0
    if t < 3.0: x, y, R, mood, wv, look = 540, 1050, 250, 'cheer', t * 9, (0, 0)
    else:
        k = eio(prog(t, 2.7, 0.8)); x, y, R = lerp(540, HOME[0], k), lerp(1050, HOME[1], k), lerp(250, HOME[2], k)
        mood, wv = ('cheer' if k < 0.5 else 'happy'), (t * 9 if k < 0.9 else None)
    for r0 in R0:
        if r0 + 4.5 <= t < r0 + 5.7: mood = 'cheer'; y += hop(t, r0 + 4.5, 60); look = (0, 0)
        if r0 + 1.6 <= t < r0 + 4.4: mood = 'wow' if False else 'happy'; look = (0.9, -0.8)
    if t >= OUT0:
        j = abs(math.sin((t - OUT0) * math.pi * 1.4)); mood, y, rot = 'cheer', y - 70 * j, 6 * math.sin((t - OUT0) * 8)
    return x, y, R, mood, wv, look, rot

def draw(t):
    img = BG.copy()
    rd = max([r for r in range(3) if t >= R0[r]], default=None)
    reveal = rd is not None and t >= R0[rd] + 4.5
    if rd is not None:
        rt = t - R0[rd]
        sc_out = 1.0 if (rd == 2 or rt < 6.0) else 1 - eio(prog(rt, 6.0, 0.4))
        pos = []
        for i in range(4):
            sc, al = pop(t, R0[rd] + 0.3 + 0.22 * i, 0.4)
            pos.append((GRID[i][0], GRID[i][1] + 5 * math.sin(t * 3 + i) * (0 if reveal else 1), sc * sc_out))
        for i in range(4):
            if i != ODD[rd]: item(img, rd, i, *pos[i])
        if reveal:
            a = 0.55 * min(1.0, (rt - 4.5) / 0.3) * (sc_out if rd < 2 else 1.0)
            img[:] = (img.astype(np.float32) * (1 - a) + 255 * a).astype(np.uint8)
        i = ODD[rd]; x, y, s = pos[i]
        if reveal:
            u = prog(t, R0[rd] + 4.5, 0.5); s *= 1 + 0.18 * eob(u)
            circ(img, x, y, RING[rd] * s * eoc(u), GOLD, 14)
            burst(img, t, R0[rd] + 4.5, x, y, 8, 220, 22)
        item(img, rd, i, x, y, s)
        # timer dots
        if 1.6 <= rt < 4.5 and rd is not None:
            for k in range(3):
                dx = 440 + 100 * k; filled = rt >= 2.0 + k
                circ(img, dx, 1250, 26, (232, 214, 196), 8)
                if filled: sc2, al = pop(t, R0[rd] + 2.0 + k, 0.3); circ(img, dx, 1250, 22 * sc2, ORG)
        # texts
        txt(img, 'Which one\nis different?', 88, 540, 270, t, R0[rd], R0[rd] + 4.5, sw=10)
        txt(img, 'Think!', 100, 540, 1385, t, R0[rd] + 1.6, R0[rd] + 4.4, col=PUR, stroke=(70, 40, 140), sw=10)
        if rd < 2 and rt >= 6.0: pass
        if t < (R0[rd] + 6.1 if rd < 2 else OUT0):
            txt(img, 'Yes!', 130, 540, 270, t, R0[rd] + 4.5, (R0[rd] + 6.1 if rd < 2 else OUT0), col=GRN, stroke=(24, 100, 56), sw=12)
            txt(img, ANS[rd], 80, 540, 1385, t, R0[rd] + 4.7, (R0[rd] + 6.1 if rd < 2 else OUT0), sw=9)
    txt(img, "Which one is\ndifferent? Think!", 100, 540, 470, t, 0.2, 2.9, sw=12)
    if t >= OUT0:
        txt(img, 'Great looking!', 96, 540, 270, t, OUT0 + 0.1, col=GRN, stroke=(24, 100, 56), sw=12)
        txt(img, 'Make your own game\nwith a grown-up!', 62, 540, 1385, t, OUT0 + 1.4, sw=8)
        burst(img, t, OUT0 + 0.1, 540, 780, 10, 380, 24)
    x, y, R, mood, wv, look, rot = zstate(t)
    zz(img, t, x, y, R, mood, rot, 1.0, look, wv, bob=False)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=96, seed=11, order=(0, 3, 2, 1), density=0.4), 0, 0.42)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45); A(whoosh(0.4, seed=2), 2.7)
    for r, r0 in enumerate(R0):
        for i in range(4): A(popfx(600 + 50 * i, 0.4), r0 + 0.3 + 0.22 * i)
        for k in range(3): A(tick(0.35), r0 + 2.0 + k); A(blip(520 + 60 * k, 0.12, 0.12), r0 + 2.0 + k)
        A(whoosh(0.4, 0.2, seed=50 + r), r0 + 4.4); A(tada(0.35), r0 + 4.5); A(sparkle(r, 7, 0.22), r0 + 4.55)
        if r < 2: A(whoosh(0.4, 0.15, seed=60 + r), r0 + 6.0)
    A(tada(), OUT0); A(sparkle(9, 8, 0.25), OUT0 + 0.1); A(sparkle(10, 6, 0.2), OUT0 + 1.0)
    A(whoosh(0.4, seed=70), OUT0 + 1.3); A(bell(midif(84), 1.2, 0.3, 3), OUT0 + 1.6)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v11', 'Zuzu-V11-find-the-different-one.mp4', [1.5, 5.0, 7.6, 8.4, 11.5, 15.0, 17.8, 21.0, 24.0], DUR, audio)
