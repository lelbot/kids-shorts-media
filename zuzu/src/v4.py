import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 25.4
GY = 1290.0                      # ground line (floor top)
X0, BW, BH = 360.0, 230.0, 104.0
DXI = [0, 14, -10, 12, -6]
TS = [3.9, 4.4, 4.9, 5.4, 5.9]
T_ELF, T_WOB, T_TILT = 6.4, 7.6, 11.7
FLY = {4: 12.4, 3: 12.5, 2: 12.6, 1: 12.7, 0: 12.8}; FLYD = 0.9
ELF_GO, ELF_FLY = 12.3, 2.7
T_LAND = ELF_GO + ELF_FLY          # 15.0
T_LAUGH, T_CTA = 15.7, 18.7
HOME = (120.0, 1195.0, 85.0)
SKIN = (255, 216, 184); SKIND = (230, 172, 136); TUN = (58, 156, 104); TUND = (36, 112, 74); HATC = (40, 150, 162); HATD = (24, 104, 118)
GLD = (255, 205, 70); DARK = (44, 36, 70); SHOE = (150, 96, 60)
BOXC = [(226, 70, 84), (66, 140, 230), (250, 200, 60), (70, 180, 120), (160, 100, 220)]
PILC = [(255, 168, 190), (150, 202, 255), (150, 226, 190), (204, 172, 240), (255, 228, 150)]
ES = 0.8

# ---------------------------------------------------------------- room
BG = vgrad((255, 241, 216), (255, 226, 192))
for x in range(0, W, 120): BG[:, x:x + 60] = np.clip(BG[:, x:x + 60].astype(np.int16) - 7, 0, 255).astype(np.uint8)
FY = int(GY + 4)
BG[FY:] = vgrad((198, 142, 94), (158, 102, 64))[FY:]
for y in range(FY + 60, H, 96): cv2.rectangle(BG, (0, y), (W, y + 4), (140, 90, 56), -1)
BG[FY - 36:FY] = (240, 216, 178); BG[FY - 36:FY - 31] = (253, 238, 210); BG[FY:FY + 8] = (120, 78, 50)
# window
cv2.rectangle(BG, (706, 470), (966, 800), (252, 248, 240), -1)
cv2.rectangle(BG, (724, 488), (948, 782), (176, 218, 255), -1)
for i, (sx, sy) in enumerate(((760, 540), (850, 610), (800, 700), (900, 560), (770, 640), (880, 730))): circ(BG, sx, sy, 5 + i % 2 * 2, (255, 255, 255))
cv2.line(BG, (836, 488), (836, 782), (252, 248, 240), 10); cv2.line(BG, (724, 634), (948, 634), (252, 248, 240), 10)
cv2.rectangle(BG, (690, 800), (982, 826), (240, 226, 200), -1)
# picture with a star
cv2.rectangle(BG, (58, 520), (214, 690), (170, 110, 70), -1); cv2.rectangle(BG, (70, 532), (202, 678), (255, 250, 238), -1)
rstar(BG, 136, 606, 42, GOLD, 0)
# flag garland
for i in range(12):
    x0 = 20 + i * 92; ya = 96 + 14 * math.sin(i * 0.9)
    poly(BG, [(x0, ya), (x0 + 74, ya + 4), (x0 + 37, ya + 66)], [(226, 70, 84), (70, 180, 120), (250, 200, 60), (66, 140, 230)][i % 4])
pline(BG, [(0, 92), (W, 96)], (120, 80, 60), 5)
ell(BG, 700, 1306, 280, 24, 0, (140, 92, 58)); ell(BG, 700, 1306, 210, 16, 0, (120, 78, 50))
ell(BG, HOME[0], 1298, 90, 12, 0, (140, 92, 58))
SN = None
CF = Confetti(70, seed=7, t0=T_LAUGH)
CF.p = [(x0, dl, vy * 2.0, vx, r0, rs, sz, col) for x0, dl, vy, vx, r0, rs, sz, col in CF.p]

VOICE = [(0.3, "Our toy elf did WHAT last night?"), (3.7, "Look! He stacked all the cereal boxes into a giant tower!"),
         (7.8, "Uh-oh. The tower is wobbling."), (9.9, "Wobble, wobble, wobble!"), (11.9, "Whoa! It fell..."),
         (13.2, "right onto a soft pile of pillows."), (T_LAND + 0.05, "Plop!"), (T_LAUGH + 0.2, "Hee hee! Everyone is laughing."),
         (T_CTA, "What would your elf do? Tell a grown-up your silly idea!")]

# ---------------------------------------------------------------- props
def cbox(img, x, y, rot, i, s=1.0):
    w, h = BW * s, BH * s
    col = BOXC[i % 5]; dk = tuple(int(c * 0.70) for c in col); lt = tuple(min(255, int(c * 1.15 + 22)) for c in col)
    poly(img, xf(rr_pts(x - w / 2 - 3, y - h / 2 - 3, w + 6, h + 6, 12), x, y, rot), dk)
    poly(img, xf(rr_pts(x - w / 2, y - h / 2, w, h, 9), x, y, rot), col)
    poly(img, xf(rr_pts(x - w / 2 + 8, y - h / 2 + 7, w - 16, 12, 5), x, y, rot), lt)
    for k in range(4):
        cx, cy = xf([(x - 42 + 28 * k, y - 14 - 7 * (k % 2))], x, y, rot)[0]; circ(img, cx, cy, 11 * s, (255, 236, 150), max(3, int(5 * s)))
    bx, by = xf([(x, y + 12)], x, y, rot)[0]; ell(img, bx, by, 52 * s, 32 * s, rot, (255, 255, 255), -1, 0, 180)
    ex, ey = xf([(x, y + 12)], x, y, rot)[0]; ell(img, ex, ey, 52 * s, 32 * s, rot, dk, max(2, int(3 * s)), 0, 180)
    for sg in (-1, 1):
        p0 = xf([(x + sg * 88, y - 20)], x, y, rot)[0]; p1 = xf([(x + sg * 88, y + 34)], x, y, rot)[0]; line(img, p0, p1, lt, 8 * s)

def pillow(img, x, yb, w, h, rot, ci, sq=1.0):
    w2, h2 = w / math.sqrt(sq), h * sq; y = yb - h2 / 2
    col = PILC[ci]; dk = tuple(int(c * 0.78) for c in col); lt = tuple(min(255, int(c * 1.06 + 16)) for c in col)
    poly(img, xf(rr_pts(x - w2 / 2 - 4, y - h2 / 2 - 4, w2 + 8, h2 + 8, h2 * 0.46), x, y, rot), dk)
    poly(img, xf(rr_pts(x - w2 / 2, y - h2 / 2, w2, h2, h2 * 0.42), x, y, rot), col)
    hx, hy = xf([(x - w2 * 0.16, y - h2 * 0.2)], x, y, rot)[0]; ell(img, hx, hy, w2 * 0.26, h2 * 0.11, rot, lt)
    for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
        cx, cy = xf([(x + sx * (w2 / 2 - 13), y + sy * (h2 / 2 - 13))], x, y, rot)[0]; circ(img, cx, cy, 9, dk)
    circ(img, x, y, 8, dk)

def elf(img, x, y, s=0.72, rot=0.0, mood='smug', al=-150.0, ar=150.0):
    ca, sa = math.cos(math.radians(rot)), math.sin(math.radians(rot))
    def Wd(lx, ly): return (x + s * (lx * ca - ly * sa), y + s * (lx * sa + ly * ca))
    def PL(pts): return [Wd(a, b) for a, b in pts]
    for sg in (-1, 1):                                   # legs with blue stripes, curly shoes
        lx = sg * 20
        poly(img, PL(rr_pts(lx - 13, -68, 26, 66, 11)), (250, 250, 255))
        for k in range(3): poly(img, PL(rr_pts(lx - 13, -64 + 20 * k, 26, 10, 4)), (96, 170, 224))
        cx, cy = Wd(lx + sg * 8, -8); ell(img, cx, cy, 31 * s, 15 * s, rot, SHOE)
        tx, ty = Wd(lx + sg * 36, -19); circ(img, tx, ty, 9 * s, SHOE); bx, by = Wd(lx + sg * 43, -28); circ(img, bx, by, 7 * s, GLD)
    poly(img, PL(rr_pts(-53, -148, 106, 92, 28)), TUND); poly(img, PL(rr_pts(-49, -144, 98, 84, 25)), TUN)
    poly(img, PL(rr_pts(-51, -94, 102, 16, 5)), (150, 80, 50)); poly(img, PL(rr_pts(-11, -97, 22, 22, 5)), GLD)
    for sg, ad in ((-1, al), (1, ar)):                   # arms
        sx, sy = sg * 44, -132; ex, ey = sx + 66 * math.sin(math.radians(ad)), sy + 66 * math.cos(math.radians(ad))
        line(img, Wd(sx, sy), Wd(ex, ey), TUND, 29 * s); line(img, Wd(sx, sy), Wd(ex, ey), TUN, 22 * s)
        hx, hy = Wd(ex, ey); circ(img, hx, hy, 14 * s, SKIND); circ(img, hx, hy, 12 * s, SKIN)
    for sg in (-1, 1):                                   # ears
        poly(img, PL([(sg * 44, -198), (sg * 100, -238), (sg * 54, -162)]), SKIND)
        poly(img, PL([(sg * 50, -196), (sg * 88, -226), (sg * 56, -172)]), (255, 170, 176))
    circ(img, *Wd(0, -190), 57 * s, SKIND); circ(img, *Wd(0, -190), 54 * s, SKIN)
    for sg in (-1, 1): circ(img, *Wd(sg * 52, -222), 13 * s, (255, 150, 60))
    poly(img, PL([(-60, -226), (-46, -262), (-16, -296), (24, -318), (58, -322), (68, -304), (46, -294), (22, -268), (38, -244), (60, -226)]), HATC)
    poly(img, PL([(-46, -262), (-16, -296), (24, -318), (12, -290), (-20, -268)]), (70, 180, 190))
    ell(img, *Wd(0, -228), 64 * s, 17 * s, rot, (255, 214, 96)); circ(img, *Wd(66, -314), 12 * s, (255, 255, 255)); circ(img, *Wd(66, -314), 12 * s, GLD, max(2, int(3 * s)))
    for sg in (-1, 1): circ(img, *Wd(sg * 36, -168), 10 * s, (255, 172, 176))
    circ(img, *Wd(0, -178), 5 * s, (240, 160, 130))
    if mood in ('smug', 'laugh'):
        for sg in (-1, 1):
            if mood == 'smug': circ(img, *Wd(sg * 20, -188), 7.5 * s, DARK); circ(img, *Wd(sg * 18, -191), 2.6 * s, (255, 255, 255))
            else: ell(img, *Wd(sg * 20, -186), 10 * s, 9 * s, rot, DARK, max(2, int(5 * s)), 200, 340)
    else:
        for sg in (-1, 1): circ(img, *Wd(sg * 20, -188), 12 * s, (255, 255, 255)); circ(img, *Wd(sg * 20, -187), 6.5 * s, DARK)
    if mood == 'smug':
        ell(img, *Wd(0, -172), 20 * s, 12 * s, rot, DARK, max(2, int(5 * s)), 20, 160)
        line(img, Wd(-32, -208), Wd(-10, -214), DARK, 5 * s); line(img, Wd(10, -210), Wd(32, -204), DARK, 5 * s)
    elif mood == 'worry':
        ell(img, *Wd(0, -158), 11 * s, 8 * s, rot, DARK, max(2, int(5 * s)), 200, 340)
        line(img, Wd(-32, -204), Wd(-10, -214), DARK, 5 * s); line(img, Wd(32, -204), Wd(10, -214), DARK, 5 * s)
        poly(img, PL([(56, -222), (64, -204), (56, -194), (48, -204)]), (140, 200, 255))
    elif mood == 'shock':
        ell(img, *Wd(0, -160), 12 * s, 16 * s, rot, (120, 40, 60)); ell(img, *Wd(0, -154), 8 * s, 8 * s, rot, (255, 130, 140), -1, 0, 180)
        line(img, Wd(-32, -208), Wd(-10, -218), DARK, 5 * s); line(img, Wd(32, -208), Wd(10, -218), DARK, 5 * s)
    else:
        ell(img, *Wd(0, -172), 24 * s, 22 * s, rot, (150, 40, 70), -1, 0, 180); ell(img, *Wd(0, -160), 13 * s, 9 * s, rot, (255, 130, 140), -1, 0, 180)

def poof(img, t, t0, x, y, n=9, rad=130, r0=18):
    u = (t - t0) / 0.8
    if u < 0 or u > 1: return
    for i in range(n):
        a = i * 2 * math.pi / n + 0.3; d = rad * eoc(u)
        circ(img, x + d * math.cos(a), y + d * math.sin(a) * 0.7 - 20 * u, max(1.0, r0 * (1 - u) + 2), (255, 255, 255) if i % 2 else (255, 214, 224))

def bulb(img, x, y, s):
    for k in range(7):
        a = math.radians(-160 + k * 22); line(img, (x + 54 * s * math.cos(a), y + 54 * s * math.sin(a)), (x + 82 * s * math.cos(a), y + 82 * s * math.sin(a)), GOLD, max(3, 8 * s))
    circ(img, x, y, 44 * s, (255, 236, 130)); circ(img, x, y, 44 * s, GOLD, max(3, int(7 * s)))
    rrect(img, x - 20 * s, y + 38 * s, 40 * s, 30 * s, 8 * s, (190, 196, 214)); circ(img, x - 14 * s, y - 14 * s, 11 * s, (255, 255, 255))

# ---------------------------------------------------------------- tower motion
def amp(t):
    if t < T_WOB: return 0.0
    return (0.8 + 3.2 * prog(t, T_WOB, 2.2) + 5.6 * prog(t, 9.8, 1.9)) * (1 - prog(t, T_TILT + 0.2, 0.5))
def psi(t): return amp(t) * math.sin(2 * math.pi * (t - 9.7) / 1.2)
def tilt(t): u = prog(t, T_TILT, 1.0); return 48 * u * u
def stack_xf(t, lx, ly):
    a = math.radians(psi(t)); dx, dy = lx - X0, ly - GY
    x1 = X0 + dx * math.cos(a) - dy * math.sin(a); y1 = GY + dx * math.sin(a) + dy * math.cos(a)
    b = math.radians(tilt(t)); cx = X0 + BW / 2; dx, dy = x1 - cx, y1 - GY
    return cx + dx * math.cos(b) - dy * math.sin(b), GY + dx * math.sin(b) + dy * math.cos(b)
def stack_rot(t): return psi(t) + tilt(t)
def jit(t, i): return 5 * math.sin(2 * math.pi * 2.3 * t + i * 1.7) * min(1.0, amp(t) / 4.0)
def box_local(t, i): return X0 + DXI[i] + jit(t, i), GY - BH / 2 - BH * i

FINAL = {4: (815.0, 1148.0, 38.0), 3: (562.0, 1150.0, -32.0), 2: (690.0, 1225.0, 5.0), 1: (415.0, 1240.0, -10.0), 0: (322.0, 1248.0, 3.0)}
ELF_FIN = (695.0, 1142.0, -6.0)
LANDS = [(FLY[i] + FLYD, 0.08) for i in range(5)] + [(T_LAND, 0.22)]
def pile_sq(t):
    s = 0.0
    for tl, a in LANDS:
        dt = t - tl
        if dt >= 0: s += a * math.exp(-6 * dt) * math.cos(2 * math.pi * 2.0 * dt)
    return clamp(1 - s, 0.74, 1.05)

def box_pose(t, i):
    td = FLY[i]
    if t < td:
        x, y = stack_xf(t, *box_local(t, i)); r = stack_rot(t)
        if t < TS[i]: return None
        u = prog(t, TS[i], 0.4)
        if u < 1: y -= 430 * (1 - u) ** 2
        return x, y, r
    xd, yd = stack_xf(td, *box_local(td, i)); rd = stack_rot(td)
    xf_, yf_, rf = FINAL[i]; rf = rf + (360 if i in (4, 2) else 0)
    u = prog(t, td, FLYD)
    x = lerp(xd, xf_, u); y = lerp(yd, yf_, u * u) - 50 * math.sin(math.pi * u); r = lerp(rd, rf, eio(u))
    dt = t - (td + FLYD)
    if dt > 0:
        y -= 26 * math.exp(-7 * dt) * abs(math.sin(2 * math.pi * 2.4 * dt))
        if i in (4, 3): y += (1 - pile_sq(t)) * 150
    return x, y, r

def elf_pose(t):
    if t < T_ELF: return None
    if t < ELF_GO:
        lx, ly = X0 + DXI[4] + jit(t, 4), GY - BH * 5
        x, y = stack_xf(t, lx, ly); r = stack_rot(t); s = ES * eob(prog(t, T_ELF, 0.5))
        mood = 'smug' if t < T_WOB else 'worry'
        if t < T_WOB: al, ar = -150 + 14 * math.sin(t * 7), 150 + 14 * math.sin(t * 7 + 1)
        else: al, ar = -125 + 45 * math.sin(t * 9), 125 + 45 * math.sin(t * 9 + 1.5)
        return x, y, s, r, mood, al, ar
    if t < T_LAND:
        xd, yd = stack_xf(ELF_GO, X0 + DXI[4] + jit(ELF_GO, 4), GY - BH * 5); rd = stack_rot(ELF_GO)
        u = prog(t, ELF_GO, ELF_FLY)
        x = lerp(xd, ELF_FIN[0], u); y = lerp(yd, ELF_FIN[1], u) - 400 * 4 * u * (1 - u)
        r = rd + (ELF_FIN[2] + 720 - rd) * eio(u)
        return x, y, ES, r, 'shock', -100 + 60 * math.sin(t * 14), 100 + 60 * math.sin(t * 14 + 2)
    dt = t - T_LAND; y = ELF_FIN[1] + (1 - pile_sq(t)) * 150
    mood = 'laugh' if t >= T_LAND + 0.35 else 'shock'
    bob = -9 * abs(math.sin((t - T_LAND) * 7)) if (T_LAUGH <= t < T_CTA + 6) else 0.0
    return ELF_FIN[0], y + bob, ES, ELF_FIN[2] + 4 * math.sin(t * 7), mood, -150 + 16 * math.sin(t * 8), 150 + 16 * math.sin(t * 8 + 1)

# ---------------------------------------------------------------- Zuzu
def zstate(t):
    if t < 3.4:
        k = eio(prog(t, 2.6, 0.8)); x, y, R = lerp(540, HOME[0], k), lerp(1000, HOME[1], k), lerp(250, HOME[2], k)
        return x, y, R, ('wow' if k < 0.5 else 'wow'), (t * 9 if (t < 2.6 and t > 1.2) else None), (0, 0), 4 * math.sin(t * 5)
    x, y, R = HOME; mood, wv, look, rot = 'wow', None, (1.0, -0.4), 0.0
    for tb in TS: y += hop(t, tb + 0.35, 24, 0.3)
    if T_ELF <= t < T_WOB: mood = 'cheer'; y += hop(t, T_ELF, 50, 0.5)
    if T_WOB <= t < T_TILT: mood = 'wow'; rot = 3 * math.sin(t * 13); x += 3 * math.sin(t * 17)
    if T_TILT <= t < T_LAND: mood = 'wow'; y += hop(t, T_LAND - 0.1, 60, 0.5)
    if T_LAND <= t < T_CTA:
        mood = 'cheer'; look = (0.7, -0.2); y -= 40 * abs(math.sin((t - T_LAND) * 6)); rot = 5 * math.sin((t - T_LAND) * 12)
    if t >= T_CTA: mood = 'happy'; look = (0.2, -0.9)
    if t >= 24.0: wv, look = t * 9, (0, 0)
    return x, y, R, mood, wv, look, rot

def draw(t):
    img = BG.copy()
    # tower shadow
    if t < T_TILT + 0.8: ell(img, X0 + 4, 1300, 150, 16, 0, (140, 92, 58))
    sq = pile_sq(t); sqf = 1 - (1 - sq) * 0.5
    pillow(img, 590, 1288, 250, 130, 2, 1, sq); pillow(img, 800, 1288, 240, 130, -3, 2, sq)
    ep = elf_pose(t); landed = t >= T_LAND
    if ep and landed: elf(img, ep[0], ep[1], ep[2], ep[3], ep[4], ep[5], ep[6])
    pillow(img, 695, 1288 - 130 * sq + 16, 230, 112, -5, 0, sq)
    for i in range(5):
        p = box_pose(t, i)
        if p: cbox(img, p[0], p[1], p[2], i)
    pillow(img, 565, 1308, 250, 96, 1, 3, sqf); pillow(img, 800, 1308, 240, 96, -2, 4, sqf)
    if ep and not landed: elf(img, ep[0], ep[1], ep[2], ep[3], ep[4], ep[5], ep[6])
    for i in range(5): poof(img, t, FLY[i] + FLYD, FINAL[i][0], FINAL[i][1] - 30, 6, 90, 14)
    poof(img, t, T_LAND, ELF_FIN[0], 1090, 12, 170, 20)
    if t >= T_LAUGH: CF.draw(img, t)
    # text
    if t < 3.4:
        txt(img, "Our toy elf did\nWHAT last night?", 100, 540, 450, t, 0.2, 3.3, sw=11)
        for (qx, qy, qt) in ((260, 760, 0.9), (830, 800, 1.3), (330, 1240, 1.7), (760, 1230, 2.0)): txt(img, "?", 130, qx, qy, t, qt, 3.3, col=GOLD2, stroke=(150, 80, 40), sw=12)
    txt(img, "A giant tower of\ncereal boxes!", 78, 540, 280, t, 3.7, T_WOB - 0.1, sw=10)
    txt(img, "Uh-oh!", 130, 540, 300, t, T_WOB + 0.2, 9.9, col=GOLD2, stroke=(150, 60, 40), sw=12)
    for tw, tn, cl in ((10.0, 10.6, GOLD2), (10.6, 11.2, (255, 190, 120)), (11.2, 11.9, (255, 150, 170))):
        txt(img, "Wobble!", 118, 540, 300, t, tw, tn + 0.05, col=cl, stroke=(120, 50, 40), sw=12)
    txt(img, "Whoa!", 140, 540, 300, t, 11.9, 13.1, col=GOLD2, stroke=(150, 60, 40), sw=12)
    txt(img, "It fell!", 110, 540, 300, t, 13.2, T_LAND - 0.05, sw=11)
    txt(img, "Plop!", 150, 540, 300, t, T_LAND + 0.05, T_LAUGH + 0.1, col=(255, 160, 190), stroke=(140, 40, 90), sw=13)
    txt(img, "Hee hee!", 130, 540, 300, t, T_LAUGH + 0.3, T_CTA - 0.1, col=GOLD2, stroke=(150, 60, 40), sw=12)
    txt(img, "What would your\nelf do?", 88, 540, 300, t, T_CTA, sw=11)
    if t >= T_CTA + 0.9: sc, al = pop(t, T_CTA + 0.9); bulb(img, 260, 940, 1.0 * sc)
    txt(img, "Tell a grown-up\nyour silly idea!", 62, 540, 1440, t, T_CTA + 1.6, sw=9)
    if t < T_WOB - 0.1: txt(img, "He stacked ALL the cereal!", 60, 540, 1440, t, 4.3, T_WOB - 0.1, sw=9)
    if T_LAND - 0.05 <= t < T_CTA - 0.1: txt(img, "Everyone is laughing!", 60, 540, 1440, t, T_LAUGH + 0.5, T_CTA - 0.1, sw=9)
    x, y, R, mood, wv, look, rot = zstate(t)
    zuzu(img, x, y, R, rot, 1.0, mood, blink_at(t), look, wv)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=116, seed=44, order=(1, 2, 0, 3), density=0.5), 0, 0.4)
    A = m.add
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45)
    for k, tq in enumerate((0.9, 1.3, 1.7, 2.0)): A(blip(600 + 90 * k, 0.12, 0.25), tq)
    A(whoosh(0.4, seed=2), 2.6)
    for k, tb in enumerate(TS): A(thump(110 - 6 * k, 0.2, 0.55), tb + 0.38); A(plop(0.25), tb + 0.38); A(whoosh(0.3, 0.1, seed=10 + k), tb)
    A(tada(0.3), T_ELF); A(sparkle(3, 6, 0.2), T_ELF + 0.1); A(boing(0.3), T_ELF + 0.3)
    for tw in (T_WOB + 0.2, 8.8, 9.6): A(wobble(0.7, 0.14), tw)
    for k, tw in enumerate((10.0, 10.6, 11.2)): A(boing(0.38), tw); A(thump(80 + 8 * k, 0.2, 0.4), tw + 0.02)
    A(whoosh(0.9, 0.2, seed=20), T_TILT + 0.1)
    for i in range(5):
        tl = FLY[i] + FLYD; A(whoosh(0.4, 0.12, seed=30 + i), FLY[i]); A(thump(100 - 8 * i, 0.22, 0.55), tl); A(plop(0.5), tl + 0.02); A(popfx(500 + 60 * i, 0.3), tl)
    A(whoosh(1.6, 0.22, seed=40), ELF_GO); A(sparkle(9, 8, 0.15), ELF_GO + 0.4)
    A(thump(70, 0.35, 0.8), T_LAND); A(plop(0.8), T_LAND); A(popfx(420, 0.5), T_LAND + 0.02); A(sparkle(5, 8, 0.25), T_LAND + 0.1)
    for k in range(6): A(marimba(midif(79 + (k % 2) * 4), 0.25, 0.4), T_LAUGH + 0.3 + 0.28 * k)
    A(tada(0.3), T_LAUGH + 0.2); A(sparkle(6, 6, 0.2), T_LAUGH + 0.3)
    A(whoosh(0.4, seed=50), T_CTA - 0.1); A(blip(900), T_CTA + 0.05); A(bell(midif(96), 1.0, 0.35, 4), T_CTA + 0.95); A(sparkle(8, 5, 0.2), T_CTA + 1.0)
    A(whoosh(0.4, seed=51), 23.9); A(bell(midif(84), 1.2, 0.3, 3), 24.3)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v4', 'Zuzu-V04-toy-elf.mp4', [1.5, 3.6, 4.6, 6.0, 6.9, 8.6, 10.0, 11.4, 12.2, 12.8, 13.6, 14.4, 15.1, 16.2, 19.4, 22.0], DUR, audio)
