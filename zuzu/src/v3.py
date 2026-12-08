import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

DUR = 31.0
S1, S2, S3, S4, DN, EN = 3.6, 9.6, 14.0, 19.5, 25.0, 28.0
# Narration cues for the optional voice track: (start second, line). Lines match voiceover-pack v3-01 to v3-07.
VOICE = [(0.3, "Let's build a snowman out of paper!"),
         (S1 + 0.1, "First, you need three white circles. A big one, a middle one, and a small one."),
         (S2 + 0.1, "Ask a grown-up to help with the scissors and the glue."),
         (S3 + 0.1, "Stack the circles, big on the bottom, small on top, and glue them in place."),
         (S4 + 0.1, "Now add a bright paper scarf, a carrot nose, and three round buttons."),
         (DN + 0.1, "Ta-da! Our paper snowman is done!"),
         (EN + 0.1, "Ask a grown-up to help you try it!")]
NAVY = (34, 52, 120); BLUE = (52, 96, 214); RED = (226, 62, 76); ORG = (255, 150, 40); STEEL = (206, 216, 234)
BG = vgrad((166, 207, 245), (210, 228, 252))

def _deco(img):
    rnd = random.Random(7)
    for _ in range(16):
        x, y, r = rnd.uniform(60, 1020), rnd.uniform(80, 1500), rnd.uniform(26, 58)
        for k in range(3):
            a = math.radians(k * 60)
            line(img, (x - r * math.cos(a), y - r * math.sin(a)), (x + r * math.cos(a), y + r * math.sin(a)), (192, 220, 249), 5)
    ell(img, 260, 2010, 900, 430, 0, (232, 244, 255))
    ell(img, 900, 2050, 900, 400, 0, (222, 238, 254))
_deco(BG)
SN = Snow(46, seed=11, col=(238, 246, 255))
CF = Confetti(90, seed=3, t0=DN)

R_BIG, R_MID, R_SM = 168, 126, 92
ROW = {'big': (288, 700), 'mid': (616, 700), 'sm': (868, 700)}
STK = {'big': (540, 952), 'mid': (540, 682), 'sm': (540, 484)}
RAD = {'big': R_BIG, 'mid': R_MID, 'sm': R_SM}
MOVE = {'big': (S3 + 0.4, S3 + 1.2), 'mid': (S3 + 1.5, S3 + 2.3), 'sm': (S3 + 2.6, S3 + 3.4)}
APPEAR = {'big': S1 + 0.5, 'mid': S1 + 1.7, 'sm': S1 + 2.9}
PIV = (540, 1120)

def circ_pos(nm, t):
    a, b = ROW[nm], STK[nm]; t0, t1 = MOVE[nm]
    u = eio(prog(t, t0, t1 - t0))
    return lerp(a[0], b[0], u), lerp(a[1], b[1], u) - 150 * math.sin(math.pi * u), u

def burst(img, t, t0, x, y, n=6, rad=70, size=18):
    u = (t - t0) / 0.6
    if u < 0 or u > 1: return
    for i in range(n):
        a = i * 2 * math.pi / n + 0.4; d = rad * eoc(u)
        spark(img, x + d * math.cos(a), y + d * math.sin(a), size * math.sin(math.pi * u) + 2,
              (255, 255, 255) if i % 2 else (255, 214, 90), 20 * u)

def paper_circle(img, x, y, r):
    circ(img, x + 9, y + 14, r, (146, 182, 224))
    circ(img, x, y, r + 3, (205, 222, 244))
    circ(img, x, y, r, (255, 255, 255))

def scissors(img, x, y, s):
    for sg, col in ((-1, ORG), (1, BLUE)):
        ang = sg * 13
        hx, hy = xf([(x, y + 112 * s)], x, y, ang)[0]
        line(img, (x, y), (hx, hy), col, max(2, 17 * s))
        blade = xf([(x - 26 * s, y + 10 * s), (x + 26 * s, y + 10 * s), (x + sg * 6 * s, y - 160 * s)], x, y, ang)
        poly(img, blade, (196, 207, 228)); pline(img, blade, (96, 112, 150), max(3, 6 * s), True)
        circ(img, hx, hy + 26 * s, 40 * s, col, max(3, int(17 * s)))
    circ(img, x, y, 12 * s, (110, 122, 156))

def glue(img, x, y, s):
    rrect(img, x - 60 * s, y - 40 * s, 120 * s, 170 * s, 30 * s, (250, 250, 255))
    rrect(img, x - 60 * s, y - 40 * s, 120 * s, 170 * s, 30 * s, (250, 250, 255))
    rrect(img, x - 50 * s, y + 20 * s, 100 * s, 80 * s, 16 * s, BLUE)
    circ(img, x, y + 60 * s, 16 * s, (255, 255, 255))
    rrect(img, x - 30 * s, y - 82 * s, 60 * s, 46 * s, 12 * s, ORG)
    poly(img, [(x - 16 * s, y - 80 * s), (x + 16 * s, y - 80 * s), (x, y - 124 * s)], ORG)

def snowman_details(img, t, Rt):
    hx, hy = STK['sm']; mx, my = STK['mid']; ny = hy + R_SM - 8
    if t >= S4 + 0.4:  # scarf
        u = eoc(prog(t, S4 + 0.4, 0.5)); ox = lerp(-360, 0, u)
        poly(img, [Rt(*p) for p in rr_pts(425 + ox, ny - 29, 230, 58, 29)], RED)
        for k in range(3):
            poly(img, [Rt(*p) for p in rr_pts(474 + k * 64 + ox, ny - 27, 15, 54, 6)], (255, 228, 232))
        poly(img, [Rt(*p) for p in xf(rr_pts(588 + ox, ny + 6, 50, 136, 15), 613 + ox, ny + 6, 8)], RED)
        for yy in (ny + 44, ny + 88):
            poly(img, [Rt(*p) for p in xf(rr_pts(591 + ox, yy, 44, 13, 5), 613 + ox, ny + 6, 8)], (255, 228, 232))
    if t >= S4 + 1.5:  # carrot nose
        s = eob(prog(t, S4 + 1.5, 0.3))
        poly(img, [Rt(hx + px * s, hy + 6 + py * s) for px, py in ((0, -17), (0, 17), (96, 3))], ORG)
        poly(img, [Rt(hx + px * s, hy + 6 + py * s) for px, py in ((10, -7), (58, -2), (10, 5))], (235, 110, 20))
    if t >= S4 + 2.2:  # eyes
        s = eob(prog(t, S4 + 2.2, 0.3))
        for ex in (hx - 30, hx + 30):
            x, y = Rt(ex, hy - 28); circ(img, x, y, 12 * s, (40, 44, 80))
    for tb, by in ((S4 + 3.0, my - 56), (S4 + 3.6, my), (S4 + 4.2, my + 56)):  # buttons
        if t >= tb:
            s = eob(prog(t, tb, 0.3)); x, y = Rt(mx, by)
            circ(img, x, y, 15 * s, (46, 56, 100)); circ(img, x - 4 * s, y - 4 * s, 4.5 * s, (140, 160, 220))
    if t >= S4 + 4.5:  # stick arms
        u = eoc(prog(t, S4 + 4.5, 0.5))
        for sg in (-1, 1):
            a = Rt(mx + sg * 118, my + 6); b = Rt(mx + sg * (118 + 108 * u), my + 6 - 96 * u)
            line(img, a, b, (122, 84, 52), 13)
            if u > 0.6:
                m = Rt(mx + sg * (118 + 66 * u), my + 6 - 58 * u)
                line(img, m, (m[0] + sg * 26, m[1] - 38), (122, 84, 52), 9)

def zstate(t):
    if t < S1:
        k = eio(prog(t, S1 - 0.8, 0.8))
        x, y, R = lerp(540, 160, k), lerp(940, 1200, k), lerp(250, 95, k)
        mood, wv, look, sq, rot = ('cheer' if k < 0.5 else 'happy'), (t * 9 if k < 0.9 else None), (0, 0), 1.0, 4 * math.sin(t * 5)
    else:
        x, y, R = 160, 1200, 95
        mood, wv, look, sq, rot = 'happy', None, (0.6, -0.3), 1.0, 0.0
        if S2 <= t < S3: mood, look = 'wow', (0.9, 0.3)
        if DN <= t < EN:
            ph = (t - DN) * math.pi * 1.4; j = abs(math.sin(ph))
            mood, look, y, sq, rot = 'cheer', (0, 0), y - 150 * j, 1 + 0.12 * (j - 0.3), 6 * math.sin(ph * 2)
        if t >= EN: mood, wv, look = 'happy', t * 9, (0, 0)
    y -= 5 * math.sin(t * 4)
    return x, y, R, mood, wv, look, sq, rot

HDR = [(S1, 'STEP 1', 'Three white circles'), (S2, 'STEP 2', 'Grown-up helper time!'),
       (S3, 'STEP 3', 'Stack and glue'), (S4, 'STEP 4', 'Add the details'), (DN, None, 'Ta-da!'),
       (EN, None, 'Try it with\na grown-up!')]
CAP = [(S1, 'A big one, a middle one,\nand a small one'), (S2, 'Ask a grown-up to help with\nthe scissors and the glue'),
       (S3, 'Big on the bottom,\nsmall on top'), (S4, 'A bright scarf, a carrot nose,\nand three round buttons'),
       (DN, 'Our paper snowman is done!')]

def draw(t):
    img = BG.copy()
    SN.draw(img, t)
    wig = 0.0
    if DN <= t < EN: wig = 4.0 * math.sin((t - DN) * 8) * math.exp(-(t - DN) * 0.6)
    a = math.radians(wig)
    def Rt(x, y):
        dx, dy = x - PIV[0], y - PIV[1]
        return (PIV[0] + dx * math.cos(a) - dy * math.sin(a), PIV[1] + dx * math.sin(a) + dy * math.cos(a))
    if t >= S1 + 0.5:
        for nm in ('big', 'mid', 'sm'):
            sc, al = pop(t, APPEAR[nm], 0.4)
            if al <= 0: continue
            x, y, u = circ_pos(nm, t)
            if u >= 1: x, y = Rt(x, y)
            paper_circle(img, x, y, RAD[nm] * sc)
    if S1 <= t < S2:  # labels
        for nm, lab in (('big', 'Big'), ('mid', 'Medium'), ('sm', 'Small')):
            sc, al = pop(t, APPEAR[nm] + 0.25)
            blit(img, text_rgba(lab, 52), ROW[nm][0], 940, sc, al)
    if S2 <= t < S3 + 0.5:  # icons
        out = 1 - eio(prog(t, S3, 0.4))
        for (cx, cy, fn, t0) in ((340, 1090, scissors, S2 + 0.3), (770, 1090, glue, S2 + 0.9)):
            sc, al = pop(t, t0, 0.45)
            if al > 0: fn(img, cx, cy, 1.05 * sc * out)
    snowman_details(img, t, Rt)
    burst(img, t, S4 + 0.8, 640, 570, 6, 80); burst(img, t, S4 + 1.9, 625, 495, 5, 60, 14)
    burst(img, t, S4 + 4.3, 540, 700, 8, 150, 20)
    if DN <= t < DN + 1.0: burst(img, t, DN + 0.05, 540, 700, 10, 330, 26)
    CF.draw(img, t)
    if t < S1:
        sc, al = pop(t, 0.2, 0.5)
        blit(img, text_rgba("Let's build a\nsnowman out\nof paper!", 104, sw=10), 540, 450, sc, al * (1 - eio(prog(t, S1 - 0.4, 0.4))))
    else:
        h = [x for x in HDR if t >= x[0]][-1]
        if h[1]:
            sc, al = pop(t, h[0] + 0.05); blit(img, text_rgba(h[1], 50, (255, 255, 255), BLUE, 8, False), 540, 204, sc, al)
            sc, al = pop(t, h[0] + 0.15); blit(img, text_rgba(h[2], 72 if len(h[2]) > 18 else 80), 540, 306, sc, al)
        else:
            sc, al = pop(t, h[0] + 0.05)
            blit(img, text_rgba(h[2], 96 if h[2] == 'Ta-da!' else 76), 540, 306 if h[2] == 'Ta-da!' else 240, sc, al)
        c = [x for x in CAP if t >= x[0]]
        if c and t < EN:
            sc, al = pop(t, c[-1][0] + 0.4); blit(img, text_rgba(c[-1][1], 54), 540, 1375, sc, al)
    x, y, R, mood, wv, look, sq, rot = zstate(t)
    zuzu(img, x, y, R, rot, sq, mood, blink_at(t), look, wv)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=108, seed=3), 0, 0.55)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45)
    A(whoosh(0.4, seed=2), S1 - 0.1); A(blip(900), S1 + 0.05)
    for i, tt in enumerate((S1 + 0.5, S1 + 1.7, S1 + 2.9)): A(popfx(700 - i * 70), tt)
    A(whoosh(0.4, seed=3), S2 - 0.1); A(blip(780), S2 + 0.05); A(popfx(620), S2 + 0.5); A(popfx(560), S2 + 1.1)
    A(whoosh(0.4, seed=4), S3 - 0.1); A(blip(820), S3 + 0.05)
    for tt in (S3 + 1.2, S3 + 2.3, S3 + 3.4): A(thump(), tt); A(plop(0.3), tt + 0.02)
    A(whoosh(0.4, seed=5), S4 - 0.1); A(blip(860), S4 + 0.05)
    A(whoosh(0.5, seed=6), S4 + 0.4); A(sparkle(1), S4 + 0.9)
    A(popfx(740), S4 + 1.5); A(popfx(700), S4 + 2.2)
    for k, tt in enumerate((S4 + 3.0, S4 + 3.6, S4 + 4.2)): A(popfx(640 - 40 * k), tt)
    A(whoosh(0.5, seed=7), S4 + 4.5); A(sparkle(4), S4 + 4.8)
    A(tada(), DN); A(sparkle(2, 8, 0.25), DN + 0.1); A(sparkle(3, 6, 0.2), DN + 0.8)
    A(whoosh(0.4, seed=8), EN - 0.1); A(blip(900), EN + 0.05); A(bell(midif(84), 1.2, 0.3, 3), EN + 0.5)
    return m.b

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'sheet':
        sheet(draw, [1.6, 3.3, 6.0, 8.8, 11.2, 15.0, 17.2, 19.0, 21.0, 23.5, 26.0, 29.5], f'{OUT}/v3_sheet.png', cols=4, scale=0.26)
    elif len(sys.argv) > 1 and sys.argv[1] == 'frame':
        Image.fromarray(draw(float(sys.argv[2]))).save(f'{OUT}/v3_f{sys.argv[2]}.png')
    else:
        write_wav(f'{OUT}/v3.wav', audio(), DUR)
        print(render(draw, DUR, 'v3', f'{OUT}/v3.wav', f'{OUT}/Zuzu-V3-paper-snowman.mp4'))
