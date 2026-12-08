import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 32.6
S1, S2, S3 = 3.6, 12.2, 20.6
FT = [5.4, 7.2, 9.0]; FDUR = 1.2
V1T = (10.6, 11.8)
CUTT = [13.8 + 1.3 * k for k in range(5)]
UT = [21.8, 23.2, 24.6]; UD = [1.2, 1.2, 1.4]
DN, EN = 26.2, 29.0
R0 = 300.0
A_CUT = 67.5
VW_FOLD = (1.0, 0.0, 540.0, 840.0)
VW_CUT = (1.45, A_CUT, 540.0, 1060.0)
VW_UNF = (1.0, 0.0, 540.0, 840.0)
RX0, RY0, RX1, RY1 = 40, 420, 1040, 1240
RW, RH = RX1 - RX0, RY1 - RY0
EDGE = (186, 208, 242); SHAD = (22, 46, 120); BACK = (236, 243, 255)

BG = vgrad((52, 92, 186), (126, 172, 238))
dots(BG, 70, 4, (214, 228, 255), 1.5, 3.4, 0, 1500)
hills(BG, (226, 238, 255), (206, 226, 252))
SN = Snow(40, seed=8, col=(240, 246, 255), rmin=3, rmax=7)
CF = Confetti(80, seed=4, t0=DN)
CF.p = [(x0, dl, vy * 2.2, vx, r0, rs, sz, col) for x0, dl, vy, vx, r0, rs, sz, col in CF.p]

# ------------------------------------------------------------ paper geometry (paper frame, y down)
def rotm(a):
    c, s = math.cos(math.radians(a)), math.sin(math.radians(a)); return np.array([[c, -s], [s, c]])
def Pd(phi):
    d = np.array([math.cos(math.radians(phi)), math.sin(math.radians(phi))]); return np.outer(d, d)
def Pn(phi): return np.eye(2) - Pd(phi)
def refl(phi): return Pd(phi) - Pn(phi)

def sector(a0, a1, full=False):
    n = max(8, int(abs(a1 - a0) / 360 * 96))
    an = np.radians(np.linspace(a0, a1, n + 1))
    arc = np.stack([R0 * np.cos(an), R0 * np.sin(an)], 1)
    return arc if full else np.vstack([[0.0, 0.0], arc])

def cpts(cu, cv, r, n=22):
    return [(cu + r * math.cos(2 * math.pi * i / n), cv + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

AE = math.radians(22.5)
def edge_notch(side, s0, s1, depth, over=2.5):
    """triangular notch on a wedge edge, built in edge coordinates (s along the edge from the apex, p inward)"""
    if side < 0: e = (-math.sin(AE), math.cos(AE)); q = (math.cos(AE), math.sin(AE))
    else: e = (math.sin(AE), math.cos(AE)); q = (-math.cos(AE), math.sin(AE))
    pt = lambda s, p: (s * e[0] + p * q[0], s * e[1] + p * q[1])
    return [pt(s0, -over), pt(0.5 * (s0 + s1), depth), pt(s1, -over)]

def rim_notch(tip_v=190.0, span=20.3, r_out=308.0, n=7):
    arc = [(r_out * math.sin(math.radians(-span + 2 * span * i / (n - 1))), r_out * math.cos(math.radians(-span + 2 * span * i / (n - 1)))) for i in range(n)]
    return [(0.0, tip_v)] + arc[::-1]

CUTS_W = [edge_notch(-1, 95, 150, 24), edge_notch(1, 205, 262, 26), rim_notch(), cpts(0, 150, 17, 20), cpts(0, 72, 13, 18)]
RA = rotm(-A_CUT)
def w2p(pts): return np.array([(u, -v) for u, v in pts], float) @ RA.T
CUTS = [w2p(c) for c in CUTS_W]
CEN = [c.mean(0) for c in CUTS]
# display position (cut view) of each cut centre, used by the scissors
CUT_XY = [(VW_CUT[2] + VW_CUT[0] * np.mean([p[0] for p in c]), VW_CUT[3] - VW_CUT[0] * np.mean([p[1] for p in c])) for c in CUTS_W]

I2 = np.eye(2); M45, M0, M90 = refl(45), refl(0), refl(90)
COPIES = {0: [I2], 1: [I2, M45], 2: [I2, M45, M0, M0 @ M45], 3: [I2, M45, M0, M0 @ M45, M90, M90 @ M45, M90 @ M0, M90 @ M0 @ M45]}
SECT = {0: (180, 225), 1: (180, 270), 2: (90, 270), 3: (0, 360)}
ONES = [1.0] * 5

def geom(level, hs):
    a0, a1 = SECT[level]; outer = sector(a0, a1, full=(level == 3)); holes = []
    for M in COPIES[level]:
        for k, c in enumerate(CUTS):
            if hs[k] <= 0.001: continue
            p = CEN[k] + (c - CEN[k]) * hs[k]
            holes.append(p @ M.T)
    return outer, holes

def hole_scales(t): return [eob(prog(t, CUTT[k], 0.3)) if t >= CUTT[k] else 0.0 for k in range(5)]

FOLDS = [(FT[0], (-90, 90), (90, 270), 90.0), (FT[1], (90, 180), (180, 270), 0.0), (FT[2], (225, 270), (180, 225), 45.0)]
def state(t):
    """-> (static (outer, holes), flap (outer, holes, M, theta) or None)"""
    cur = (sector(0, 360, True), [])
    for f, fl, st, phi in FOLDS:
        if t < f: return cur, None
        stat = (sector(*st), [])
        if t < f + FDUR:
            th = math.pi * eio(prog(t, f, FDUR))
            return stat, (sector(*fl), [], Pd(phi) + math.cos(th) * Pn(phi), th)
        cur = stat
    if t < UT[0]: return geom(0, hole_scales(t)), None
    level = 0
    for u0, du, phi in zip(UT, UD, (45.0, 0.0, 90.0)):
        if t < u0: return geom(level, ONES), None
        if t < u0 + du:
            th = math.pi * (1 - eio(prog(t, u0, du))); o, h = geom(level, ONES)
            return (o, h), (o, h, Pd(phi) - math.cos(th) * Pn(phi), th)
        level += 1
    return geom(3, ONES), None

def view(t):
    if t < V1T[0]: v = VW_FOLD
    elif t < V1T[1]: k = eio(prog(t, V1T[0], V1T[1] - V1T[0])); v = tuple(lerp(a, b, k) for a, b in zip(VW_FOLD, VW_CUT))
    elif t < S3: v = VW_CUT
    elif t < S3 + 1.1: k = eio(prog(t, S3, 1.1)); v = tuple(lerp(a, b, k) for a, b in zip(VW_CUT, VW_UNF))
    else: v = VW_UNF
    s, a, tx, ty = v
    s *= eob(prog(t, S1 + 0.4, 0.5)) if t < S1 + 1.0 else 1.0
    if t >= DN:
        s *= lerp(1.0, 1.12, eob(prog(t, DN, 0.6))); a += 45 * eio(prog(t, DN, 1.6))
    return s, a, tx, ty

def to_screen(pts, M, vw):
    s, a, tx, ty = vw
    return pts @ (s * rotm(a) @ M).T + np.array([tx, ty])

K3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3)); K7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
def mask_of(outer_s, holes_s):
    off = np.array([RX0, RY0], np.float64)
    m = np.zeros((RH, RW), np.uint8)
    cv2.fillPoly(m, [np.round((outer_s - off) * K).astype(np.int32)], 255, AA, SH)
    if holes_s:
        acc = np.zeros((RH, RW), np.uint16)
        for h in holes_s:
            p = h - off
            x0, y0 = np.floor(p.min(0)).astype(int) - 2; x1, y1 = np.ceil(p.max(0)).astype(int) + 2
            x0, y0, x1, y1 = max(0, x0), max(0, y0), min(RW, x1), min(RH, y1)
            if x1 <= x0 or y1 <= y0: continue
            small = np.zeros((y1 - y0, x1 - x0), np.uint8)
            cv2.fillPoly(small, [np.round((p - np.array([x0, y0])) * K).astype(np.int32)], 255, AA, SH)
            acc[y0:y1, x0:x1] += small
        np.minimum(acc, 255, out=acc)
        m = (m.astype(np.uint16) * (255 - acc) // 255).astype(np.uint8)
    return m

def put(img, m, col, alpha=1.0, mul=None):
    a = m.astype(np.float32) / 255.0 * alpha
    if mul is not None: a = a * mul
    roi = img[RY0:RY1, RX0:RX1]
    roi[:] = (roi.astype(np.float32) * (1 - a[..., None]) + np.array(col, np.float32) * a[..., None] + 0.5).astype(np.uint8)

def shadow_of(m): return cv2.GaussianBlur(np.roll(m, (13, 9), axis=(0, 1)), (0, 0), 6)

def draw_paper(img, t):
    st, fl = state(t); vw = view(t)
    o, h = st; ms = mask_of(to_screen(o, I2, vw), [to_screen(x, I2, vw) for x in h])
    mf = None
    if fl is not None:
        fo, fh, M, th = fl
        if abs(math.cos(th)) > 0.03: mf = mask_of(to_screen(fo, M, vw), [to_screen(x, M, vw) for x in fh])
    put(img, shadow_of(ms), SHAD, 0.34)
    if mf is not None: put(img, shadow_of(mf), SHAD, 0.34)
    put(img, cv2.dilate(ms, K7), EDGE); put(img, ms, (255, 255, 255))
    if t >= UT[2] + UD[2]:
        cm = np.zeros((RH, RW), np.uint8); s_, a_, tx_, ty_ = vw
        for k in range(4):
            an = math.radians(a_ + 45 * k); dx, dy = math.cos(an) * s_ * R0, math.sin(an) * s_ * R0
            cv2.line(cm, (int(tx_ - dx - RX0), int(ty_ - dy - RY0)), (int(tx_ + dx - RX0), int(ty_ + dy - RY0)), 255, 2, AA)
        put(img, cm, (196, 214, 242), 0.55, mul=ms.astype(np.float32) / 255.0)
    if mf is not None:
        sn = math.sin(fl[3])
        put(img, shadow_of(mf), SHAD, 0.26 * sn, mul=ms.astype(np.float32) / 255.0)
        put(img, cv2.dilate(mf, K7), EDGE, sn)
        put(img, cv2.dilate(mf, K3), (255, 255, 255) if math.cos(fl[3]) > 0 else BACK)

# ------------------------------------------------------------ scissors, paper bits
def scissors2(img, x, y, s, opn, rot):
    for sg, col in ((-1, ORG), (1, BLUE)):
        ang = rot + sg * opn
        hx, hy = xf([(x, y + 112 * s)], x, y, ang)[0]
        line(img, (x, y), (hx, hy), col, max(2, 17 * s))
        blade = xf([(x - 26 * s, y + 10 * s), (x + 26 * s, y + 10 * s), (x + sg * 6 * s, y - 160 * s)], x, y, ang)
        poly(img, blade, (196, 207, 228)); pline(img, blade, (96, 112, 150), max(3, 6 * s), True)
        rc = xf([(x, y + 138 * s)], x, y, ang)[0]
        circ(img, rc[0], rc[1], 40 * s, col, max(3, int(17 * s)))
    circ(img, x, y, 12 * s, (110, 122, 156))

SC_S = 0.95
SC_ROT = [38, -38, 16, -26, 26]
def sc_pivot(k):
    tx, ty = CUT_XY[k]; r = math.radians(SC_ROT[k]); L = 160 * SC_S
    return tx - L * math.sin(r), ty + L * math.cos(r)

def scissors_layer(img, t):
    if not (CUTT[0] - 1.9 <= t < CUTT[-1] + 0.9): return
    # which cut are we heading to / working on
    k = 0
    for i in range(5):
        if t >= CUTT[i] - 1.3: k = i
    if t >= CUTT[k] + 0.0 and k == 4: k = 4
    tc = CUTT[k]
    if k == 0: prev = (1250.0, sc_pivot(0)[1] + 80, 55.0)
    else: pv = sc_pivot(k - 1); prev = (pv[0], pv[1], SC_ROT[k - 1])
    cur = sc_pivot(k)
    u = eio(prog(t, tc - 1.3 if k else tc - 1.9, 0.3 if k else 0.9))
    x, y, rot = lerp(prev[0], cur[0], u), lerp(prev[1], cur[1], u), lerp(prev[2], SC_ROT[k], u)
    opn = 20.0
    if tc - 1.0 <= t <= tc: opn = 6 + 20 * (0.5 + 0.5 * math.cos(2 * math.pi * (t - (tc - 1.0)) / 0.4))
    elif t > tc: opn = 6 + 20 * eio(prog(t, tc, 0.3)) if k < 4 else 6 + 20 * eio(prog(t, tc, 0.3))
    out = 1.0 - eio(prog(t, CUTT[-1] + 0.3, 0.5)) if k == 4 else 1.0
    if out <= 0.01: return
    scissors2(img, x + (1 - out) * 300, y, SC_S * (0.6 + 0.4 * out) if out < 1 else SC_S, opn, rot)

def bits(img, t):
    for k in range(5):
        tt = t - CUTT[k]
        if not 0 < tt < 1.1: continue
        rnd = random.Random(100 + k); px, py = CUT_XY[k]
        for i in range(7):
            vx, vy = rnd.uniform(-170, 170), rnd.uniform(-260, -60); a0, rs, sz = rnd.uniform(0, 6.28), rnd.uniform(-8, 8), rnd.uniform(9, 15)
            x = px + vx * tt; y = py + vy * tt + 900 * tt * tt; al = 1 - eio(prog(tt, 0.55, 0.55)); a = a0 + rs * tt
            poly(img, [(x + sz * al * math.cos(a + j * 2.094), y + sz * al * math.sin(a + j * 2.094)) for j in range(3)], (255, 255, 255))

def rim_sparkles(img, t):
    if t < DN + 0.6: return
    s, a, tx, ty = view(t)
    for k in range(8):
        ang = math.radians(k * 45 + 22.5 + 8 * math.sin(t))
        r = 0.97 * R0 * s; kk = 0.5 + 0.5 * math.sin(t * 4 + k * 1.3)
        spark(img, tx + r * math.cos(ang), ty + r * math.sin(ang), 8 + 16 * kk, (255, 255, 255) if k % 2 else (255, 226, 130))

# ------------------------------------------------------------ Zuzu and text
HOME = (150.0, 1195.0, 95.0)
def zstate(t):
    if t < S1:
        k = eio(prog(t, S1 - 0.8, 0.8)); x, y, R = lerp(540, HOME[0], k), lerp(960, HOME[1], k), lerp(250, HOME[2], k)
        return x, y, R, ('cheer' if k < 0.5 else 'happy'), (t * 9 if k < 0.9 else None), (0, 0), 1.0, 4 * math.sin(t * 5)
    x, y, R = HOME; mood, wv, look, sq, rot = 'happy', None, (0.8, -0.4), 1.0, 0.0
    if any(f <= t < f + FDUR for f in FT): mood = 'wow'
    for f in FT: y += hop(t, f + FDUR - 0.1, 40, 0.4)
    for tc in CUTT: y += hop(t, tc, 34, 0.4)
    if S2 <= t < S3: look = (1.0, -0.2)
    if UT[0] <= t < DN: mood = 'wow'
    if DN <= t < EN:
        ph = (t - DN) * math.pi * 1.4; j = abs(math.sin(ph)); mood, look, y, sq, rot = 'cheer', (0, 0), y - 110 * j, 1 + 0.12 * (j - 0.3), 6 * math.sin(ph * 2)
    if t >= EN: mood, wv, look = 'happy', t * 9, (0, 0)
    return x, y, R, mood, wv, look, sq, rot

HDR = [(S1, 'STEP 1', 'Fold it three times'), (S2, 'STEP 2', 'Grown-up helper time!'), (S3, 'STEP 3', 'Unfold it slowly'),
       (DN, None, 'Ta-da!'), (EN, None, 'Try it with\na grown-up!')]
CAP = [(S1 + 0.5, 'Start with a paper circle'), (FT[0], 'Fold it in half'), (FT[1], 'In half again'), (FT[2], 'And once more!'),
       (10.3, 'Now it is a thin wedge'), (S2 + 0.4, 'Ask a grown-up to cut\nsmall shapes along the edges'),
       (S3 + 0.4, 'Open it up, one fold at a time'), (DN + 0.2, 'A paper snowflake!')]
VOICE = [(0.3, "Let's make a paper snowflake in three steps!"), (S1 + 0.1, "Step one. Fold a paper circle in half, then in half again, and once more."),
         (S2 + 0.1, "Step two. Ask a grown-up to cut small shapes along the edges."), (S3 + 0.1, "Step three. Unfold it slowly..."),
         (DN + 0.1, "Ta-da! A paper snowflake!"), (EN + 0.1, "Ask a grown-up to help you try it!")]

def draw(t):
    img = BG.copy(); SN.draw(img, t)
    if t >= S1 + 0.4: draw_paper(img, t)
    scissors_layer(img, t); bits(img, t)
    for k, tc in enumerate(CUTT):
        burst(img, t, tc, CUT_XY[k][0], CUT_XY[k][1], 5, 55, 14)
    for ut, ud in zip(UT, UD): burst(img, t, ut + ud - 0.1, 540, 840, 6, 260, 20)
    if DN <= t < DN + 1.0: burst(img, t, DN + 0.05, 540, 840, 10, 340, 26)
    rim_sparkles(img, t); CF.draw(img, t)
    if t < S1:
        txt(img, "Let's make a\npaper snowflake\nin 3 steps!", 96, 540, 440, t, 0.2, S1 - 0.1, sw=10)
    else:
        h = [x for x in HDR if t >= x[0]][-1]
        if h[1]:
            sc, al = pop(t, h[0] + 0.05); blit(img, text_rgba(h[1], 50, (255, 236, 150), NAVY, 8, False), 540, 204, sc, al)
            sc, al = pop(t, h[0] + 0.15); blit(img, text_rgba(h[2], 72), 540, 306, sc, al)
        else:
            sc, al = pop(t, h[0] + 0.05)
            blit(img, text_rgba(h[2], 110 if h[2] == 'Ta-da!' else 76, sw=11), 540, 290 if h[2] == 'Ta-da!' else 240, sc, al)
        c = [x for x in CAP if t >= x[0]]
        if c and t < EN:
            sc, al = pop(t, c[-1][0] + 0.2); blit(img, text_rgba(c[-1][1], 58), 540, 1375, sc, al)
    x, y, R, mood, wv, look, sq, rot = zstate(t)
    zuzu(img, x, y, R, rot, sq, mood, blink_at(t), look, wv)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=100, seed=33, order=(2, 0, 3, 1), density=0.45), 0, 0.42)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45)
    A(whoosh(0.4, seed=2), S1 - 0.1); A(blip(900), S1 + 0.05); A(popfx(700), S1 + 0.4)
    for i, f in enumerate(FT):
        A(whoosh(0.4, 0.15, seed=10 + i), f); A(thump(140, 0.14, 0.4), f + FDUR - 0.05); A(plop(0.28), f + FDUR - 0.05)
    A(whoosh(0.5, 0.15, seed=20), V1T[0])
    A(whoosh(0.4, seed=3), S2 - 0.1); A(blip(780), S2 + 0.05); A(whoosh(0.5, 0.15, seed=21), CUTT[0] - 1.9)
    for k, tc in enumerate(CUTT):
        if k: A(whoosh(0.25, 0.1, seed=30 + k), tc - 1.3)
        for dt in (0.8, 0.4, 0.0): A(tick(0.5 if dt == 0 else 0.32), tc - dt)
        A(popfx(820 - 50 * k), tc + 0.02); A(sparkle(40 + k, 4, 0.14), tc + 0.05)
    A(whoosh(0.4, seed=4), S3 - 0.1); A(blip(820), S3 + 0.05)
    for k, (u0, du) in enumerate(zip(UT, UD)):
        A(whoosh(0.55, 0.18, seed=50 + k), u0); A(marimba(midif(72 + 4 * k), 0.7, 0.5), u0 + du - 0.05); A(sparkle(60 + k, 6, 0.2), u0 + du - 0.05)
    A(tada(), DN); A(sparkle(2, 8, 0.25), DN + 0.1); A(sparkle(3, 6, 0.2), DN + 0.9)
    A(whoosh(0.4, seed=5), EN - 0.1); A(blip(900), EN + 0.05); A(bell(midif(84), 1.2, 0.3, 3), EN + 0.6)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v9', 'Zuzu-V09-paper-snowflake.mp4', [1.5, 4.8, 6.2, 8.2, 9.6, 11.2, 12.8, 14.2, 16.0, 19.4, 22.4, 23.8, 25.2, 27.2, 30.5], DUR, audio)
