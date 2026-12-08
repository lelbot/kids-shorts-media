import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 24.2
T_CD = [3.2, 4.1, 5.0]; T_BIG, T_SMALL, T_THINK = 6.0, 6.9, 7.8; DOTS = [8.2, 8.8, 9.4]; T_REV = 10.2
T_SB = [14.4 + k for k in range(5)]; T_FIN = 19.7; T_CTA = 21.4
BOXP = (540, 1080); BSC = 1.4; PSC = 1.3
SLOTS = [(290 + 135 * k, 1090) for k in range(5)]
WORDS = ['One', 'Two', 'Three', 'Four', 'Five']
HOME = (150, 1215, 95)
BG = vgrad((22, 30, 92), (74, 62, 150))
yy, xx = np.mgrid[0:H, 0:W]
g = (np.exp(-(((xx - 540) ** 2 + (yy - 860) ** 2).astype(np.float32)) / (2 * 300.0 ** 2)) * 0.55)[..., None]
BG = (BG.astype(np.float32) * (1 - g) + np.array((255, 232, 160), np.float32) * g).astype(np.uint8)
dots(BG, 80, 4, (200, 210, 255), 1.5, 3.2, 0, 1500)
hills(BG, (196, 208, 246), (176, 188, 236))
SN = Snow(36, seed=5, col=(235, 242, 255), rmin=3, rmax=7)
CF = Confetti(80, seed=9, t0=T_FIN)
VOICE = [(0.3, "Can you guess what's hiding in the box?"), (T_CD[0], "Three..."), (T_CD[1], "Two..."), (T_CD[2], "One!"), (T_BIG, "Is it big?"), (T_SMALL, "Is it small?"),
         (T_THINK, "Think!"), (T_REV + 0.2, "Surprise! A baby penguin!"), (T_REV + 2.35, "Let's count the snowballs!")] + \
        [(T_SB[k] + 0.05, WORDS[k] + ('!' if k == 4 else '')) for k in range(5)] + [(T_CTA, "See you next time!")]

def tf(pts, s, rot): 
    a = math.radians(rot); c, sn = math.cos(a), math.sin(a)
    return [(BOXP[0] + s * BSC * (x * c - y * sn), BOXP[1] + s * BSC * (x * sn + y * c)) for x, y in pts]

def ept(cx, cy, rx, ry, ang, n=24):
    a = math.radians(ang)
    return [(cx + rx * math.cos(2 * math.pi * i / n) * math.cos(a) - ry * math.sin(2 * math.pi * i / n) * math.sin(a),
             cy + rx * math.cos(2 * math.pi * i / n) * math.sin(a) + ry * math.sin(2 * math.pi * i / n) * math.cos(a)) for i in range(n)]

BOXC, BOXD, LIDC, RIB, RIBD = (226, 62, 80), (150, 30, 52), (200, 44, 66), (255, 205, 70), (214, 150, 20)

def box_body(img, s, rot):
    poly(img, tf(rr_pts(-165, -250, 330, 250, 16), s, rot), BOXD); poly(img, tf(rr_pts(-158, -243, 316, 236, 12), s, rot), BOXC)
    poly(img, tf(rr_pts(-30, -250, 60, 250, 4), s, rot), RIBD); poly(img, tf(rr_pts(-24, -250, 48, 250, 2), s, rot), RIB)

def box_lid(img, s, rot, ox=0.0, oy=0.0, lrot=0.0):
    pts = lambda l: [(x + ox, y + oy) for x, y in xf(tf(l, s, rot), BOXP[0], BOXP[1] - 290 * s * BSC, lrot)]
    poly(img, pts(rr_pts(-188, -332, 376, 84, 14)), BOXD); poly(img, pts(rr_pts(-181, -325, 362, 70, 10)), LIDC)
    poly(img, pts(rr_pts(-30, -332, 60, 84, 4)), RIBD); poly(img, pts(rr_pts(-24, -332, 48, 84, 2)), RIB)
    for sg in (-1, 1):
        poly(img, pts(ept(sg * 62, -366, 56, 34, sg * -28)), RIBD); poly(img, pts(ept(sg * 62, -366, 48, 27, sg * -28)), RIB)
    poly(img, pts(ept(0, -352, 24, 20, 0)), RIBD); poly(img, pts(ept(0, -352, 18, 15, 0)), RIB)

def penguin(img, x, y, s, wave=0.0):
    NV, BL, OR, RD = (38, 48, 94), (250, 252, 255), (255, 158, 40), (226, 62, 76)
    for sg in (-1, 1): ell(img, x + sg * 50 * s, y + 150 * s, 44 * s, 19 * s, 0, OR)
    for sg in (-1, 1):
        a = (sg * (24 + 16 * math.sin(wave)) if sg == 1 else -24); ell(img, x + sg * 118 * s, y + 20 * s, 30 * s, 86 * s, a, NV)
    ell(img, x, y, 126 * s, 158 * s, 0, NV); ell(img, x, y + 22 * s, 88 * s, 122 * s, 0, BL)
    poly(img, [(x - 18 * s, y - 20 * s), (x + 18 * s, y - 20 * s), (x, y + 14 * s)], OR)
    for sg in (-1, 1):
        circ(img, x + sg * 46 * s, y - 62 * s, 25 * s, BL); circ(img, x + sg * 46 * s, y - 60 * s, 13 * s, (30, 30, 50)); circ(img, x + sg * 46 * s + 4 * s, y - 66 * s, 4.5 * s, WHITE)
        circ(img, x + sg * 78 * s, y - 14 * s, 15 * s, (255, 150, 150))
    poly(img, [(x + px * s, y + py * s) for px, py in rr_pts(-112, 36, 224, 46, 22)], RD)
    for k in range(4): poly(img, [(x + px * s, y + py * s) for px, py in rr_pts(-76 + 46 * k, 40, 14, 38, 5)], (255, 226, 230))
    poly(img, [(x + px * s, y + py * s) for px, py in xf(rr_pts(42, 66, 46, 96, 14), 65, 66, 8)], RD)

def snowball(img, x, y, r, k):
    circ(img, x, y, r + 4, (176, 200, 236)); circ(img, x, y, r, (250, 252, 255))
    ell(img, x, y, r * 0.68, r * 0.68, 0, (206, 224, 250), max(2, int(r * 0.16)), 20, 120)
    blit(img, text_rgba(str(k + 1), 62, (60, 90, 190), (255, 255, 255), 6, False), x, y + 2)

def shake(t):
    rot, sc = 0.0, 1.0
    for i, tc in enumerate(T_CD):
        d = t - tc
        if 0 <= d < 0.85: rot += (5 + 4 * i) * math.sin(2 * math.pi * 9 * d) * math.exp(-d * 2.4); sc *= 1 + 0.05 * math.sin(math.pi * min(1, d / 0.3))
    u = prog(t, T_BIG, 0.8)
    if 0 < u < 1: sc *= 1 + 0.18 * math.sin(math.pi * u)
    u = prog(t, T_SMALL, 0.8)
    if 0 < u < 1: sc *= 1 - 0.14 * math.sin(math.pi * u)
    if T_THINK <= t < T_REV - 0.6: rot += 3 * math.sin(t * 3)
    d = t - (T_REV - 0.6)
    if 0 <= d < 0.6: rot += (4 + 14 * d) * math.sin(2 * math.pi * 12 * d)
    return rot, sc

def zstate(t):
    x, y, R, mood, wv, look, rot = HOME[0], HOME[1], HOME[2], 'happy', None, (0.8, -0.5), 0.0
    if t < T_REV + 0.8:
        x, y, R = 175, 1085, 125; y += hop(t, 0.0, 0)  
        mood = 'cheer'; y -= 40 * abs(math.sin(t * 5)) if t < 3.1 else 0; wv = t * 9 if t < 3.1 else None
        for tc in T_CD:
            if tc <= t < tc + 0.6: mood = 'cheer'; y += hop(t, tc, 50, 0.4)
        if T_BIG <= t < T_REV - 0.6: mood, look = 'happy', (0.9, -0.8)
        if t >= T_REV - 0.6: mood = 'wow'
    else:
        k = eio(prog(t, T_REV + 0.8, 0.8)); x, y, R = lerp(175, HOME[0], k), lerp(1085, HOME[1], k), lerp(125, HOME[2], k); mood = 'wow' if k < 0.6 else 'happy'
    for tb in T_SB:
        if tb <= t < tb + 0.5: mood = 'cheer'; y += hop(t, tb, 45)
    if t >= T_FIN:
        j = abs(math.sin((t - T_FIN) * math.pi * 1.4)); mood, y, rot = 'cheer', y - 70 * j, 6 * math.sin((t - T_FIN) * 8)
    return x, y, R, mood, wv, look, rot

def draw(t):
    img = BG.copy(); SN.draw(img, t)
    twinkle(img, t, 6, 10, (255, 244, 200), 6, 12, 60, 1000)
    peng = t >= T_REV
    # penguin and ground
    if t >= T_REV + 1.0:
        ell(img, 540, 1005, 270, 40, 0, (230, 240, 255)); ell(img, 540, 1005, 225, 29, 0, (246, 250, 255))
    if peng:
        u = prog(t, T_REV, 0.7); py = lerp(1000, 640, eob(u)); sc = lerp(0.6, 1.0, eob(u)) * PSC
        if t >= T_REV + 0.9: v = eob(prog(t, T_REV + 0.9, 0.5)); py = lerp(640, 770, v)
        wv = t * 8 if (t < T_SB[0] - 0.4 or t >= T_FIN) else 0.0
        penguin(img, 540, py, sc, wv)
    # box
    rot, bs = shake(t)
    if t < T_REV + 1.4:
        out = 1 - eio(prog(t, T_REV + 0.9, 0.5)) if t >= T_REV + 0.9 else 1.0
        bs *= out
        if bs > 0.02:
            box_body(img, bs, rot)
            if t < T_REV + 1.0:
                if t < T_REV: box_lid(img, bs, rot)
                else:
                    u = eoc(prog(t, T_REV, 0.7)); box_lid(img, bs, rot, 120 * u, -820 * u, 70 * u)
    burst(img, t, T_REV, 540, 700, 12, 420, 26)
    # snowballs
    for k, tb in enumerate(T_SB):
        if t < tb: continue
        u = prog(t, tb, 0.6); sx, sy = SLOTS[k]
        e = eio(u); x = lerp(660, sx, e); y = lerp(820, sy, e) - 130 * math.sin(math.pi * e); r = lerp(26, 52, eob(u))
        if u >= 1: x, y, r = sx, sy, 52 * (1 + 0.22 * math.exp(-8 * (t - tb - 0.6)) * math.cos(18 * (t - tb - 0.6)))
        snowball(img, x, y, r, k)
    if t >= T_FIN: CF.draw(img, t)
    # text
    txt(img, "Can you guess what's\nhiding in the box?", 84, 540, 330, t, 0.2, 3.0, sw=10)
    for i, tc in enumerate(T_CD): txt(img, str(3 - i), 300, 540, 380, t, tc, tc + 0.9, col=GOLD2, stroke=(120, 60, 150), sw=18)
    txt(img, 'Is it big?', 104, 540, 330, t, T_BIG, T_SMALL, sw=11)
    txt(img, 'Is it small?', 104, 540, 330, t, T_SMALL, T_THINK, sw=11)
    txt(img, 'Think!', 130, 540, 330, t, T_THINK, T_REV - 0.5, col=PUR, stroke=(70, 40, 140), sw=12)
    if T_THINK + 0.2 <= t < T_REV - 0.4:
        for k, td in enumerate(DOTS):
            circ(img, 440 + 100 * k, 1240, 26, (200, 190, 240), 8)
            if t >= td: sc2, al = pop(t, td, 0.3); circ(img, 440 + 100 * k, 1240, 22 * sc2, ORG)
    txt(img, 'Surprise!', 130, 540, 300, t, T_REV + 0.2, T_REV + 1.9, col=GOLD2, stroke=(120, 60, 150), sw=12)
    txt(img, 'A baby penguin!', 88, 540, 1385, t, T_REV + 0.6, T_REV + 2.5, sw=10)
    txt(img, "Let's count the\nsnowballs!", 84, 540, 330, t, T_REV + 2.3, T_SB[0] - 0.1, sw=10)
    cnt = sum(1 for tb in T_SB if t >= tb)
    if 0 < cnt and t < T_FIN: txt(img, WORDS[cnt - 1], 96, 540, 1385, t, T_SB[cnt - 1], stroke=(60, 70, 160), sw=10)
    if T_FIN <= t < T_CTA: txt(img, 'Five snowballs!', 110, 540, 330, t, T_FIN, T_CTA - 0.1, col=GOLD2, stroke=(120, 60, 150), sw=12); txt(img, 'Hooray!', 96, 540, 1385, t, T_FIN + 0.2, T_CTA - 0.1, sw=10)
    if t >= T_CTA: txt(img, 'See you\nnext time!', 100, 540, 1385, t, T_CTA, sw=10)
    x, y, R, mood, wv, look, rot = zstate(t)
    zz(img, t, x, y, R, mood, rot, 1.0, look, wv, bob=False)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=100, seed=17, order=(3, 2, 0, 1), density=0.4), 0, 0.42)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45); A(sparkle(1, 6, 0.18), 1.2)
    for i, tc in enumerate(T_CD):
        A(boing(0.35), tc); A(thump(95, 0.2, 0.5), tc + 0.05); A(wobble(0.6, 0.18), tc + 0.1); A(bell(midif(67 - 2 * i), 0.8, 0.4, 4), tc)
    A(whoosh(0.4, 0.18, seed=5), T_BIG); A(boing(0.3), T_BIG + 0.2); A(whoosh(0.4, 0.15, seed=6), T_SMALL); A(blip(700, 0.1, 0.25), T_SMALL + 0.3)
    for k, td in enumerate(DOTS): A(tick(0.35), td); A(blip(520 + 60 * k, 0.12, 0.12), td)
    A(wobble(0.8, 0.22), T_REV - 0.6)
    A(thump(80, 0.3, 0.6), T_REV); A(tada(0.5), T_REV + 0.05); A(whoosh(0.6, 0.3, seed=9), T_REV); A(sparkle(3, 10, 0.3), T_REV + 0.1); A(boing(0.35), T_REV + 0.6)
    A(plop(0.4), T_REV + 1.3)
    for k, tb in enumerate(T_SB):
        A(whoosh(0.35, 0.12, seed=20 + k), tb); A(marimba(midif(60 + [0, 2, 4, 5, 7][k]), 0.7, 0.5), tb + 0.02); A(plop(0.4), tb + 0.6)
    A(tada(), T_FIN); A(sparkle(7, 8, 0.25), T_FIN + 0.1); A(sparkle(8, 6, 0.2), T_FIN + 1.0)
    A(whoosh(0.4, seed=40), T_CTA - 0.1); A(bell(midif(84), 1.2, 0.3, 3), T_CTA + 0.4)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v1', 'Zuzu-V01-mystery-box.mp4', [1.5, 3.5, 5.2, 6.4, 7.2, 9.0, 10.6, 11.6, 13.0, 15.0, 17.0, 20.2, 22.8], DUR, audio)
