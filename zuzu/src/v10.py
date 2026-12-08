import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 30.4
T_PUFF1, T_B, T_W, T_C, T_CL, T_OUT, T_PUFF2, T_SAFE = 4.2, 6.6, 8.4, 14.0, 18.4, 22.6, 24.0, 27.0
BUB = (540, 780); BRAD = 380
HOME = (150, 1215, 95); ZC = (540, 900, 250)
BG = vgrad((168, 212, 246), (228, 241, 253))
for cx, cy, sc_ in ((190, 330, 1.0), (890, 520, 0.8), (880, 1010, 0.9)):
    for dx, dy, r in ((-60, 10, 44), (-10, -14, 58), (50, 4, 48), (100, 14, 34)):
        circ(BG, cx + dx * sc_, cy + dy * sc_, r * sc_, (214, 232, 250))
hills(BG, (240, 248, 255), (226, 240, 254))
SN = Snow(40, seed=14, col=(255, 255, 255), rmin=3, rmax=7)
VOICE = [(0.3, "Why can you see your breath on a cold day?"), (T_W, "Your breath is warm, and it has water in it that you can't see."),
         (T_C + 0.2, "When it meets cold air, the water turns into tiny drops."), (T_CL + 0.2, "Lots of tiny drops make a little cloud!"),
         (T_PUFF2 + 0.6, "That cloud is your breath. Try it outside on a cold day with a grown-up!")]
RP = random.Random(5)
PART = [(RP.uniform(0, 800), RP.uniform(90, 670), RP.uniform(34, 60)) for _ in range(30)]
CLU = [(RP.uniform(-1, 1), RP.uniform(-1, 1), RP.uniform(17, 27), RP.uniform(0, 1)) for _ in range(46)]
CLU = [(a * 175 * math.sqrt(1 - 0.5 * b * b) , b * 130, r, p) for a, b, r, p in CLU]
CRY = [(RP.uniform(380, 740), RP.uniform(40, 720), RP.uniform(10, 20), RP.uniform(0, 60)) for _ in range(14)]

def soft_circles(img, cs, col, a, blur=7):
    if a <= 0.01 or not cs: return
    x0 = int(max(0, min(c[0] - c[2] for c in cs) - 20)); x1 = int(min(W, max(c[0] + c[2] for c in cs) + 20))
    y0 = int(max(0, min(c[1] - c[2] for c in cs) - 20)); y1 = int(min(H, max(c[1] + c[2] for c in cs) + 20))
    if x1 <= x0 or y1 <= y0: return
    m = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for cx, cy, r in cs: cv2.circle(m, (int(cx - x0), int(cy - y0)), max(1, int(r)), 255, -1, cv2.LINE_AA)
    m = cv2.GaussianBlur(m, (0, 0), blur).astype(np.float32)[..., None] / 255.0 * a
    roi = img[y0:y1, x0:x1]; roi[:] = (roi.astype(np.float32) * (1 - m) + np.array(col, np.float32) * m).astype(np.uint8)

def puff(img, t, t0, mx, my, big=1.0):
    u = (t - t0) / 2.6
    if u < 0 or u > 1: return
    e = eoc(u); a = 0.92 * (1 - eio(prog(u, 0.6, 0.4))) * min(1.0, u * 8)
    cx, cy = mx + (50 + 300 * e) * big, my - 20 - 150 * e * big
    cs = [(cx + dx * big * (0.4 + e), cy + dy * big * (0.4 + 0.7 * e), r * (0.35 + 0.9 * e) * big) for dx, dy, r in ((0, 0, 70), (-60, 24, 50), (58, -24, 58), (104, 30, 44), (-18, -50, 46), (34, 56, 50))]
    soft_circles(img, cs, (255, 255, 255), a)

def thermometer(img, x, y):
    rrect(img, x - 26, y - 160, 52, 320, 26, (255, 255, 255)); rrect(img, x - 26, y - 160, 52, 320, 26, (160, 190, 226), 0) if False else None
    pline(img, [(px, py) for px, py in rr_pts(x - 26, y - 160, 52, 320, 26)], (150, 182, 224), 6, True)
    circ(img, x, y + 170, 44, (150, 182, 224)); circ(img, x, y + 170, 36, (70, 130, 235))
    rrect(img, x - 11, y + 90, 22, 90, 10, (70, 130, 235))
    for k in range(6): line(img, (x + 34, y - 120 + 40 * k), (x + 58, y - 120 + 40 * k), (150, 182, 224), 5)

def cold_x(t): return 760.0 if t < T_C else lerp(760.0, 330.0, eio(prog(t, T_C, 0.9)))

def inner(t):
    im = np.empty((760, 760, 3), np.uint8); im[:] = (255, 226, 204)
    cx = cold_x(t)
    if cx < 760:
        poly(im, [(cx + 14 * math.sin(y / 55.0 + t * 2), y) for y in range(0, 781, 20)] + [(780, 780), (780, -20)], (198, 226, 255))
        for x, y, r, rot in CRY:
            if x > cx + 40:
                for k in range(3):
                    a = math.radians(rot + 60 * k + 8 * t); line(im, (x - r * math.cos(a), y - r * math.sin(a)), (x + r * math.cos(a), y + r * math.sin(a)), (240, 248, 255), 4)
    for k, (x0, y0, vx) in enumerate(PART):
        x = (x0 + vx * max(0.0, t - T_B)) % 800 - 20; y = y0 + 12 * math.sin(t * 1.6 + k)
        if x > cx + 8:
            circ(im, x, y, 17, (150, 190, 240)); circ(im, x, y, 14, (255, 255, 255)); circ(im, x - 4, y - 4, 4, (214, 232, 252))
        else:
            for q in range(12):
                a = 2 * math.pi * q / 12 + 0.4 * t; circ(im, x + 15 * math.cos(a), y + 15 * math.sin(a), 2.6, (96, 126, 196))
    if t >= T_CL:
        for k, (dx, dy, r, p) in enumerate(CLU):
            tp = T_CL + 0.2 + 2.6 * p; sc, al = pop(t, tp, 0.35)
            if al > 0: x = 560 + dx + 4 * math.sin(t * 1.5 + k); y = 380 + dy + 4 * math.cos(t * 1.3 + k); circ(im, x, y, (r + 3) * sc, (150, 190, 240)); circ(im, x, y, r * sc, (255, 255, 255))
    return im

def bubble(img, t):
    if t < T_B or t >= T_OUT + 0.75: return
    r = BRAD * (eob(prog(t, T_B, 0.7)) if t < T_OUT else 1 - eio(prog(t, T_OUT, 0.7)))
    if r < 6: return
    im = inner(t); d = int(2 * r); small = cv2.resize(im, (d, d), interpolation=cv2.INTER_AREA if d < 760 else cv2.INTER_LINEAR)
    m = np.zeros((d, d), np.uint8); cv2.circle(m, (d // 2, d // 2), d // 2, 255, -1, cv2.LINE_AA)
    x0, y0 = int(BUB[0] - d / 2), int(BUB[1] - d / 2); x1, y1 = x0 + d, y0 + d
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    mm = (m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32) / 255.0)[..., None]
    roi = img[Y0:Y1, X0:X1]; roi[:] = (small[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32) * mm + roi.astype(np.float32) * (1 - mm)).astype(np.uint8)
    circ(img, BUB[0], BUB[1], r, (84, 104, 160), max(3, int(22 * r / BRAD))); circ(img, BUB[0], BUB[1], r - 12 * r / BRAD, (200, 214, 240), max(2, int(8 * r / BRAD)))
    a = math.radians(48); c, s = math.cos(a), math.sin(a)
    line(img, (BUB[0] + r * c, BUB[1] + r * s), (BUB[0] + (r + 130 * r / BRAD) * c, BUB[1] + (r + 130 * r / BRAD) * s), (96, 66, 46), max(3, 44 * r / BRAD))
    line(img, (BUB[0] + r * c, BUB[1] + r * s), (BUB[0] + (r + 130 * r / BRAD) * c, BUB[1] + (r + 130 * r / BRAD) * s), (160, 112, 78), max(2, 28 * r / BRAD))

def zstate(t):
    shiv = t < T_B - 0.2 or t >= T_OUT + 0.8
    if t < T_B - 0.8: x, y, R = ZC
    elif t < T_B: k = eio(prog(t, T_B - 0.8, 0.8)); x, y, R = lerp(ZC[0], HOME[0], k), lerp(ZC[1], HOME[1], k), lerp(ZC[2], HOME[2], k)
    elif t < T_OUT: x, y, R = HOME
    elif t < T_OUT + 0.8: k = eio(prog(t, T_OUT, 0.8)); x, y, R = lerp(HOME[0], ZC[0], k), lerp(HOME[1], ZC[1], k), lerp(HOME[2], ZC[2], k)
    else: x, y, R = ZC
    rot = 0.0; mood = 'happy'; look = (0.8, -0.5) if T_B <= t < T_OUT else (0, 0)
    if shiv: x += 4 * math.sin(t * 40); rot = 2.5 * math.sin(t * 33)
    for tp in (T_PUFF1, T_PUFF2):
        if tp <= t < tp + 1.0: mood = 'wow'; rot = -4 * math.sin(math.pi * (t - tp)) 
    if T_B <= t < T_OUT and T_C <= t: mood = 'wow' if t < T_C + 1.2 else 'happy'
    if t >= T_PUFF2 + 2.0: mood = 'happy'
    return x, y, R, mood, look, rot

def draw(t):
    img = BG.copy(); SN.draw(img, t)
    if t < T_B or t >= T_OUT + 0.7: thermometer(img, 120, 640)
    bubble(img, t)
    x, y, R, mood, look, rot = zstate(t)
    zz(img, t, x, y, R, mood, rot, 1.0, look, None, bob=(T_B <= t < T_OUT))
    for tp in (T_PUFF1, T_PUFF2): puff(img, t, tp, x + 0.02 * R, y + 0.14 * R, 1.0 if tp == T_PUFF1 else 1.1)
    txt(img, "Why can you see\nyour breath on\na cold day?", 100, 540, 330, t, 0.2, 3.9, sw=11)
    txt(img, 'Brr! A little cloud!', 76, 540, 1385, t, T_PUFF1 + 0.4, T_B - 0.4, sw=9)
    txt(img, "Let's zoom in!", 104, 540, 250, t, T_B + 0.2, T_W - 0.1, sw=11)
    txt(img, 'Warm breath', 110, 540, 250, t, T_W, T_C, col=(255, 150, 60), stroke=(150, 70, 10), sw=12)
    txt(img, "Warm breath has water\nin it. You can't see it!", 62, 540, 1385, t, T_W + 0.4, T_C - 0.1, sw=8)
    txt(img, 'Meets cold air!', 110, 540, 250, t, T_C, T_CL - 0.1, col=(150, 200, 255), stroke=(30, 80, 170), sw=12)
    txt(img, 'Cold air turns the water\ninto tiny drops!', 62, 540, 1385, t, T_C + 0.6, T_CL - 0.1, sw=8)
    txt(img, 'A little cloud!', 110, 540, 250, t, T_CL, T_OUT - 0.1, col=WHITE, stroke=(70, 100, 190), sw=12)
    txt(img, 'Lots of tiny drops make\na little cloud!', 62, 540, 1385, t, T_CL + 0.4, T_OUT - 0.1, sw=8)
    txt(img, 'That cloud is\nyour breath!', 100, 540, 330, t, T_PUFF2 - 0.2, T_SAFE - 0.1, sw=11)
    txt(img, 'Try it outside with\na grown-up!', 70, 540, 1385, t, T_SAFE, sw=9)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=94, seed=21, order=(1, 3, 2, 0), density=0.4), 0, 0.4)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45)
    for k in range(6): A(wobble(0.5, 0.12), 0.8 + 0.55 * k)
    for tp in (T_PUFF1, T_PUFF2): A(whoosh(1.2, 0.2, seed=int(tp)), tp + 0.05); A(sparkle(int(tp), 5, 0.12), tp + 0.7)
    A(whoosh(0.5, seed=30), T_B - 0.1); A(bell(midif(84), 1.0, 0.35, 3), T_B + 0.2); A(whoosh(0.4, seed=31), T_W - 0.1)
    A(whoosh(0.9, 0.22, seed=32), T_C); 
    t_ = tarr(0.6); A(0.28 * np.sin(2 * np.pi * np.cumsum(2000 * np.exp(-t_ * 5) + 320) / SR) * np.exp(-t_ * 5), T_C + 0.1)
    rr = random.Random(3)
    for k in range(10): A(blip(1100 + rr.randint(0, 900), 0.08, 0.16), T_C + 1.2 + 0.28 * k)
    for k in range(14): A(popfx(900 + rr.randint(0, 700), 0.22), T_CL + 0.3 + 0.19 * k)
    A(sparkle(5, 8, 0.25), T_CL + 3.0); A(whoosh(0.6, 0.2, seed=33), T_OUT); A(bell(midif(79), 1.0, 0.35, 3), T_OUT + 0.5)
    A(tada(0.35), T_PUFF2 + 2.2); A(sparkle(6, 6, 0.2), T_PUFF2 + 2.3)
    A(whoosh(0.4, seed=34), T_SAFE - 0.1); A(bell(midif(84), 1.2, 0.3, 3), T_SAFE + 0.3)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v10', 'Zuzu-V10-see-your-breath.mp4', [1.5, 5.0, 6.0, 7.4, 10.5, 14.4, 16.5, 20.5, 22.9, 25.5, 28.0], DUR, audio)
