"""Stage toolkit for the Rayzie shorts (v2).

Springs, drops and hops for natural motion; sprites placed with sub-pixel accuracy (squash, tilt, fade); soft ground shadows;
a drifting backdrop with a ground to stand on; the talking Rayzie (arms, blinking, a mouth that follows the narration);
and a 60 fps renderer that blends two moments per frame for a little motion blur.
Every draw function is a pure function of the time t, so the render can split the video into chunks.
"""
import os, sys, math, json, pathlib, subprocess, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icons import *
import add_voice as AV

ROOT = pathlib.Path(__file__).resolve().parents[2]
NAME = 'Rayzie'

# ---------------------------------------------------------------- motion
def spring(u, z=0.5, w=16.0):
    """Damped spring step response: 0 at u=0, overshoots, settles at 1. u is seconds; w is the speed (rad/s), z the damping."""
    if u <= 0: return 0.0
    if z < 1:
        wd = w * math.sqrt(1 - z * z)
        return 1 - math.exp(-z * w * u) * (math.cos(wd * u) + z / math.sqrt(1 - z * z) * math.sin(wd * u))
    return 1 - (1 + w * u) * math.exp(-w * u)

def pop2(t, t0, z=0.5, w=18.0, fade=0.10):
    """(scale, alpha) for something popping in at t0."""
    u = t - t0
    return spring(u, z, w), clamp(u / fade)

def eoq(x): x = clamp(x); return 1 - (1 - x) ** 4
def eic(x): x = clamp(x); return x ** 3

def lerpv(a, b, u):
    if isinstance(a, (tuple, list)): return tuple(p + (q - p) * u for p, q in zip(a, b))
    return a + (b - a) * u

def trk(t, keys, d=0.28, ease=eio):
    """A value that holds each key's value and glides to the next one over d seconds. keys: [(time, value)], values float or tuple."""
    cur = keys[0][1]
    for i, (tk, v) in enumerate(keys):
        if t < tk: break
        prev = keys[i - 1][1] if i else v
        cur = lerpv(prev, v, ease(clamp((t - tk) / d)))
    return cur

G = 4200.0
def drop(t, t0, h=300.0, g=G, e=0.34, nb=2):
    """Falls h px onto its spot and bounces nb times. Returns (dy, sq, since): dy <= 0 is the height above the spot,
    sq the vertical squash (1 = none), since = seconds since the first touch (None while still falling)."""
    u = t - t0
    if u < 0: return -h, 1.0, None
    T0 = math.sqrt(2 * h / g)
    if u < T0: return -(h - 0.5 * g * u * u), 1.0 + 0.09 * u / T0, None
    v0 = g * T0; ut = u - T0
    y, start, sq = 0.0, 0.0, 1.0
    for k in range(1, nb + 1):
        vk = v0 * e ** k; Tk = 2 * vk / g
        if ut < start + Tk:
            tt = ut - start; y = -(vk * tt - 0.5 * g * tt * tt); break
        start += Tk
    imp = 0.0
    for j in range(nb + 1):                      # squash at every touch, smaller each time
        if ut >= imp:
            sq -= 0.26 * e ** j * math.exp(-(ut - imp) / 0.07)
        if j < nb: imp += 2 * v0 * e ** (j + 1) / g
    return y, max(sq, 0.6), ut

def drop_hits(t0, h=300.0, g=G, e=0.34, nb=2):
    """Times when a drop() touches the ground (the first is the loudest)."""
    T0 = math.sqrt(2 * h / g); out = [t0 + T0]; v0 = g * T0; tt = t0 + T0
    for k in range(1, nb + 1):
        tt += 2 * v0 * e ** k / g; out.append(tt)
    return out

def hop2(t, t0, h=70.0, d=0.34, ant=0.10):
    """A hop that starts at t0: crouch just before, stretch in the air, squash on landing. Returns (dy, sq)."""
    u = t - t0
    if u < -ant or u > d + 0.25: return 0.0, 1.0
    if u < 0: return 0.0, 1 - 0.16 * eio((u + ant) / ant)
    if u <= d:
        x = u / d
        return -h * 4 * x * (1 - x), 0.84 + 0.26 * eoc(x / 0.25) - 0.10 * eio((x - 0.75) / 0.25)
    return 0.0, 1 - 0.14 * math.sin(math.pi * clamp((u - d) / 0.22))

# ---------------------------------------------------------------- compositing
def put(img, pm, px, py, x, y, sx=1.0, sy=1.0, rot=0.0, alpha=1.0):
    """Draw the premultiplied RGBA sprite pm so its point (px, py) lands on (x, y), scaled sx, sy and turned rot degrees."""
    if alpha <= 0.004 or sx <= 0.01 or sy <= 0.01: return
    h, w = pm.shape[:2]
    if abs(sx - 1) < 1e-3 and abs(sy - 1) < 1e-3 and rot == 0.0:
        x0 = int(round(x - px)); y0 = int(round(y - py)); X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
        if X0 >= X1 or Y0 >= Y1: return
        wr = pm[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
        if alpha < 0.999: wr = cv2.convertScaleAbs(wr, alpha=alpha)
    else:
        a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
        M = np.array([[ca * sx, -sa * sy, x - ca * sx * px + sa * sy * py], [sa * sx, ca * sy, y - sa * sx * px - ca * sy * py]], np.float32)
        cs = np.array([[0, 0, 1], [w, 0, 1], [w, h, 1], [0, h, 1]], np.float32) @ M.T
        X0 = max(int(math.floor(cs[:, 0].min())) - 1, 0); X1 = min(int(math.ceil(cs[:, 0].max())) + 1, W)
        Y0 = max(int(math.floor(cs[:, 1].min())) - 1, 0); Y1 = min(int(math.ceil(cs[:, 1].max())) + 1, H)
        if X1 <= X0 or Y1 <= Y0: return
        M[0, 2] -= X0; M[1, 2] -= Y0
        wr = cv2.warpAffine(pm, M, (X1 - X0, Y1 - Y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
        if alpha < 0.999: wr = cv2.convertScaleAbs(wr, alpha=alpha)
    roi = img[Y0:Y1, X0:X1]
    inv = cv2.subtract(255, wr[..., 3])
    roi[:] = cv2.add(cv2.multiply(roi, cv2.merge([inv, inv, inv]), scale=1 / 255.0), np.ascontiguousarray(wr[..., :3]))

_SPR = {}
def make_sprite(key, fn, r, over=2):
    """fn(img, x, y, r) draws the picture. Returns a premultiplied RGBA sprite drawn `over` times bigger, with its centre and feet."""
    k = (key, int(r), over)
    if k in _SPR: return _SPR[k]
    S = int(r * over * 3.2) // 2 * 2; c = S // 2
    blk = np.zeros((S, S, 3), np.uint8); wht = np.full((S, S, 3), 255, np.uint8)
    fn(blk, c, c, r * over); fn(wht, c, c, r * over)
    a = np.clip(255.0 - (wht.astype(np.float32) - blk.astype(np.float32)).mean(axis=2), 0, 255).astype(np.uint8)
    ys, xs = np.where(a > 3)
    y0, y1, x0, x1 = max(ys.min() - 2, 0), min(ys.max() + 3, S), max(xs.min() - 2, 0), min(xs.max() + 3, S)
    pm = np.ascontiguousarray(np.dstack([blk[y0:y1, x0:x1], a[y0:y1, x0:x1]]))
    spr = dict(pm=pm, cx=float(c - x0), cy=float(c - y0), foot=float(ys.max() + 1 - y0), over=over)
    _SPR[k] = spr; return spr

def icon_sprite(spec, r): return make_sprite(('i', spec), lambda im, x, y, rr: icon(im, spec, x, y, rr), r)
def sil_sprite(spec, r, col): return make_sprite(('s', spec, col), lambda im, x, y, rr: silhouette(im, spec, x, y, rr, col), r)

def put_sprite(img, spr, x, y, s=1.0, sx=1.0, sy=1.0, rot=0.0, alpha=1.0, at='foot'):
    """Place a sprite with its feet ('foot') or its middle ('mid') on (x, y)."""
    k = s / spr['over']
    put(img, spr['pm'], spr['cx'], spr['foot'] if at == 'foot' else spr['cy'], x, y, sx * k, sy * k, rot, alpha)

_TPM = {}
def text_pm(s, size, **kw):
    key = (s, int(size), tuple(sorted(kw.items())))
    if key not in _TPM:
        rgba = text_rgba(s, int(size), **kw); pm = rgba.copy()
        pm[..., :3] = (rgba[..., :3].astype(np.uint16) * rgba[..., 3:4].astype(np.uint16) // 255).astype(np.uint8)
        _TPM[key] = pm
    return _TPM[key]

def txt2(img, s, size, cx, cy, t, t0, t1=None, z=0.5, w=17.0, bob=0.0, tilt=0.0, maxw=None, **kw):
    """Text that springs in at t0 and (if t1) glides out so it is gone at t1."""
    if t < t0: return
    sc = spring(t - t0, z, w); al = clamp((t - t0) / 0.10); rot = tilt * (1 - clamp(sc, 0, 1))
    if t1 is not None:
        o = eio(clamp((t - (t1 - 0.28)) / 0.28)); al *= 1 - o; sc *= 1 - 0.10 * o
    if al <= 0.01 or sc <= 0.02: return
    pm = text_pm(s, size, **kw); h, w_ = pm.shape[:2]; sc *= min(1.0, maxw / w_) if maxw else 1.0
    put(img, pm, w_ / 2, h / 2, cx, cy + (bob * math.sin(t * 2.4) if bob else 0.0), sc, sc, rot, al)

def pill_pm(text, size, fill=(40, 160, 172), edge=(28, 118, 130)):
    key = ('pill', text, size, fill)
    if key not in _TPM:
        t = text_rgba(text, size, col=WHITE, stroke=fill, sw=2, shadow=False)
        h, w = t.shape[:2]; pw, ph = w + 34, h + 10
        im = Image.new('RGBA', (pw, ph), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, pw - 1, ph - 1), radius=ph // 2, fill=edge + (255,))
        d.rounded_rectangle((0, 0, pw - 1, ph - 6), radius=ph // 2, fill=fill + (255,))
        im.alpha_composite(Image.fromarray(t), ((pw - w) // 2, (ph - h) // 2 - 3))
        a = np.array(im); pm = a.copy()
        pm[..., :3] = (a[..., :3].astype(np.uint16) * a[..., 3:4].astype(np.uint16) // 255).astype(np.uint8)
        _TPM[key] = pm
    return _TPM[key]

def name_tag(img, x, y, t, t0, size=46, t1=None):
    sc, al = pop2(t, t0, 0.55, 16.0)
    if t1 is not None:
        o = eio(clamp((t - (t1 - 0.25)) / 0.25)); al *= 1 - o
    pm = pill_pm(NAME, size); h, w = pm.shape[:2]
    put(img, pm, w / 2, h / 2, x, y, sc, sc, 0.0, al)

def soft_circle(img, x, y, r, col, a):
    x0, x1, y0, y1 = max(0, int(x - r - 2)), min(W, int(x + r + 2)), max(0, int(y - r - 2)), min(H, int(y + r + 2))
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    roi = img[y0:y1, x0:x1]; ov = roi.copy()
    cv2.circle(ov, (int(x - x0), int(y - y0)), int(r), col, -1, cv2.LINE_AA)
    cv2.addWeighted(ov, a, roi, 1 - a, 0, roi)

_SHM = [None]
def soft_shadow(img, x, y, rx, ry, a=0.22, col=(60, 70, 130)):
    """A soft ground shadow centred on (x, y); rx and ry are its half sizes."""
    if rx < 2 or ry < 1 or a <= 0.01: return
    if _SHM[0] is None:
        m = np.zeros((96, 192), np.uint8); cv2.ellipse(m, (96, 48), (70, 30), 0, 0, 360, 255, -1, cv2.LINE_AA)
        _SHM[0] = cv2.GaussianBlur(m, (0, 0), 9)
    mw, mh = max(int(192 * rx / 70.0), 4), max(int(96 * ry / 30.0), 4)
    m = cv2.resize(_SHM[0], (mw, mh), interpolation=cv2.INTER_LINEAR)
    x0, y0 = int(round(x - mw / 2)), int(round(y - mh / 2))
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + mw, W), min(y0 + mh, H)
    if X0 >= X1 or Y0 >= Y1: return
    mm = m[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0].astype(np.float32)[..., None] * (a / 255.0)
    roi = img[Y0:Y1, X0:X1].astype(np.float32)
    img[Y0:Y1, X0:X1] = (roi * (1 - mm) + np.array(col, np.float32) * mm).astype(np.uint8)

def puff(img, x, y, u, col=(255, 255, 255), r=17, spread=64):
    """A little dust cloud at a landing; u is seconds since the touch."""
    if u < 0 or u > 0.5: return
    k = u / 0.5
    for i in range(5):
        dx = (-1 if i % 2 == 0 else 1) * (16 + spread * eoc(k)) * (0.55 + 0.15 * (i // 2 + 1))
        rr = r * (0.5 + 0.8 * k) * (1 - 0.55 * k)
        soft_circle(img, x + dx, y - rr * 0.5 - 8 * math.sin(math.pi * k), rr, col, 0.6 * (1 - k))

def ring(img, x, y, r, col, w, a=1.0):
    if a >= 0.99: circ(img, x, y, r, col, w)
    elif a > 0.02:
        x0, x1, y0, y1 = max(0, int(x - r - w)), min(W, int(x + r + w)), max(0, int(y - r - w)), min(H, int(y + r + w))
        if x1 <= x0 or y1 <= y0: return
        roi = img[y0:y1, x0:x1]; ov = roi.copy(); circ(ov, x - x0, y - y0, r, col, w); cv2.addWeighted(ov, a, roi, 1 - a, 0, roi)

# ---------------------------------------------------------------- scenery
THEMES = {   # sky colours, the hills behind (far, far2), the ground in front (near) and the shadow colour and strength
    'cream': dict(top=(255, 226, 196), bot=(255, 244, 230), far=(255, 214, 178), far2=(255, 222, 190), near=(255, 238, 208), shd=((150, 90, 70), 0.20)),
    'mint': dict(top=(196, 240, 226), bot=(238, 255, 248), far=(182, 230, 206), far2=(194, 236, 212), near=(160, 220, 172), shd=((20, 90, 60), 0.22)),
    'sky': dict(top=(176, 214, 255), bot=(232, 244, 255), far=(208, 228, 252), far2=(220, 236, 255), near=(250, 252, 255), shd=((90, 120, 190), 0.24)),
    'berry': dict(top=(255, 206, 228), bot=(255, 238, 246), far=(255, 198, 222), far2=(250, 208, 232), near=(255, 228, 240), shd=((150, 60, 100), 0.20)),
    'lilac': dict(top=(216, 206, 255), bot=(244, 240, 255), far=(202, 190, 248), far2=(212, 202, 250), near=(236, 228, 255), shd=((80, 60, 150), 0.22)),
    'sun': dict(top=(255, 230, 160), bot=(255, 250, 224), far=(255, 220, 140), far2=(255, 228, 156), near=(255, 241, 192), shd=((150, 100, 30), 0.20)),
    'night': dict(top=(30, 38, 94), bot=(72, 80, 154), far=(60, 70, 144), far2=(68, 78, 152), near=(86, 96, 172), shd=((8, 10, 40), 0.34), stars=True),
}

def cloud(img, cx, cy, s, a=0.72):
    x0, x1, y0, y1 = max(int(cx - 150 * s), 0), min(int(cx + 150 * s), W), max(int(cy - 100 * s), 0), min(int(cy + 60 * s), H)
    if x1 <= x0 or y1 <= y0: return
    roi = img[y0:y1, x0:x1]; ov = roi.copy()
    for dx, dy, r in ((-80, 8, 44), (-28, -22, 62), (36, -8, 54), (88, 14, 38)): circ(ov, cx + dx * s - x0, cy + dy * s - y0, r * s, (255, 255, 255))
    poly(ov, [(p[0] - x0, p[1] - y0) for p in rr_pts(cx - 118 * s, cy - 6 * s, 236 * s, 50 * s, 25 * s)], (255, 255, 255))
    cv2.addWeighted(ov, a, roi, 1 - a, 0, roi)

class Backdrop:
    """Sky with slowly drifting clouds (or twinkling stars at night) over hills and a ground to stand on. Loops every T seconds."""
    def __init__(self, theme, seed, T):
        assert theme in THEMES, f'unknown theme {theme!r}; use one of {sorted(THEMES)}'
        th = THEMES[theme]; self.th = th; self.T = float(T); rnd = random.Random(seed)
        base = vgrad(th['top'], th['bot']); self.stars = bool(th.get('stars'))
        if self.stars:
            for _ in range(60): circ(base, rnd.uniform(20, W - 20), rnd.uniform(40, 560), rnd.uniform(1.5, 4), (230, 236, 255))
            col = tuple(int(th['top'][i] + (th['bot'][i] - th['top'][i]) * 150 / H) for i in range(3))
            moon(base, 925, 150, 68, (255, 244, 205), col)
            self.tw = [(rnd.uniform(40, W - 40), rnd.uniform(60, 580), rnd.uniform(5, 11), rnd.uniform(0, 6.28), rnd.choice((2, 3, 4))) for _ in range(14)]
        else:
            self.clouds = [(rnd.uniform(120, 960), 130 + 105 * i + rnd.uniform(-18, 18), rnd.uniform(0.7, 1.15), rnd.uniform(0, 6.28), rnd.choice((1, 2))) for i in range(4)]
        ell(base, 230, 1350, 760, 760, 0, th['far']); ell(base, 860, 1330, 700, 700, 0, th['far2']); ell(base, 540, 2500, 1700, 1860, 0, th['near'])
        gnd = np.clip((np.arange(H, dtype=np.float32) - 640) / 1280.0, 0, 1)[:, None, None]       # a touch darker at the horizon, lighter in front
        shade = (1.0 - 0.045 * (1 - gnd) * (np.arange(H)[:, None, None] > 600)).astype(np.float32)
        base = np.clip(base.astype(np.float32) * shade, 0, 255).astype(np.uint8)
        dk = tuple(int(c * 0.945) for c in th['near'])
        for _ in range(44):
            y = rnd.uniform(700, 1840); sc = 0.4 + 0.9 * (y - 640) / 1280.0; ell(base, rnd.uniform(40, W - 40), y, 30 * sc, 6.5 * sc, 0, dk)
        self.base = base
        self.shc, self.sha = th['shd']

    def draw(self, t):
        img = self.base.copy(); w = 2 * math.pi * t / self.T
        if self.stars:
            for x, y, r, ph, n in self.tw: spark(img, x, y, r * (0.35 + 0.65 * (0.5 + 0.5 * math.sin(w * n * 3 + ph))), (236, 240, 255))
        else:
            for cx, cy, s, ph, n in self.clouds: cloud(img, cx + 55 * math.sin(w * n + ph), cy + 8 * math.sin(w * 3 + ph), s)
        return img

    def shadow(self, img, x, y, rx, ry, k=1.0):
        soft_shadow(img, x, y, rx, ry, self.sha * k, self.shc)

# ---------------------------------------------------------------- Rayzie
FOOT = 0.945     # her feet are this many radii below the middle of her body
REST = {-1: (-0.96, -0.30), 1: (0.96, -0.30)}
SHOULDER = {-1: (-0.42, -0.06), 1: (0.42, -0.06)}
ARMS = {   # mitten places in body units: x is mirrored for the left arm
    'rest': lambda sg: (sg * 0.96, -0.30), 'up': lambda sg: (sg * 0.84, -1.04), 'hi': lambda sg: (sg * 1.00, -0.82),
    'out': lambda sg: (sg * 1.18, -0.16), 'down': lambda sg: (sg * 0.84, 0.20), 'chin': lambda sg: (sg * 0.30, 0.27),
    'hip': lambda sg: (sg * 0.88, 0.02), 'wide': lambda sg: (sg * 1.12, -0.62),
}
def point_arm(sg, dx, dy, L=1.28):
    """Mitten place for an arm stretched toward the direction (dx, dy) (pixels)."""
    n = math.hypot(dx, dy) or 1.0; s = SHOULDER[sg]
    return (s[0] + L * dx / n, s[1] + L * dy / n)

def rayzie(img, x, gy, R=150.0, rot=0.0, sq=1.0, mood='happy', blink=0.0, look=(0.0, 0.0), armL=None, armR=None, mouth=0.0, pack=True, pv=0.0):
    """Draw Rayzie standing with her feet on (x, gy). mood: happy | cheer | wow | sleepy.
    armL, armR: where that mitten goes, (x, y) in body units (1 = her radius); None leaves it on the star's tip.
    mouth: 0 closed ... 1 wide open (the narration drives it). pv: 0 turns her about her feet (a lean), 1 about the middle of her body (a spin)."""
    sx = 1 / math.sqrt(max(sq, 0.2)); sy = sq
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    h = FOOT * R * sy; cx0, cy0 = x + (1 - pv) * h * sa, gy - pv * h - (1 - pv) * h * ca
    def T(lx, ly):
        px, py = lx * R * sx, ly * R * sy
        return (cx0 + px * ca - py * sa, cy0 + px * sa + py * ca)
    ms = R * (sx + sy) / 2
    arms = {-1: armL or REST[-1], 1: armR or REST[1]}
    if pack:
        poly(img, [T(*p) for p in rr_pts(-0.5, -0.2, 1.0, 0.85, 0.24)], TEAL)
        poly(img, [T(*p) for p in rr_pts(-0.28, 0.3, 0.56, 0.32, 0.1)], TEALD)
    for sg in (-1, 1):                                  # arms, behind the body
        m = arms[sg]
        if abs(m[0] - REST[sg][0]) + abs(m[1] - REST[sg][1]) > 0.06:
            s0, s1 = T(*SHOULDER[sg]), T(*m)
            line(img, s0, s1, YEL, 0.20 * ms); circ(img, s0[0], s0[1], 0.10 * ms, YEL); circ(img, s1[0], s1[1], 0.10 * ms, YEL)
    for sg in (-1, 1):                                  # feet
        fx, fy = T(sg * 0.5, 0.84)
        ell(img, fx, fy, 0.17 * R * sx, 0.105 * R * sy, rot, (150, 90, 62))
    k = 0.12
    body = [T(*p) for p in star_pts(0, 0, 1 - 1.7 * k)]
    poly(img, body, YEL); pline(img, body, YEL, 2 * k * ms, True)
    inner = [T(*p) for p in star_pts(-0.02, -0.05, 0.78 * (1 - 1.7 * k))]
    poly(img, inner, YEL2); pline(img, inner, YEL2, 2 * k * 0.78 * ms, True)
    for sg in (-1, 1):                                  # mittens
        px_, py_ = T(*arms[sg])
        circ(img, px_, py_, 0.14 * ms, WHITE); circ(img, px_, py_, 0.14 * ms, (215, 225, 240), max(1, int(0.02 * ms)))
    for sg in (-1, 1):                                  # eyes
        ex, ey = sg * 0.20, -0.07
        cx_, cy_ = T(ex, ey)
        if mood == 'cheer':
            pts = [T(ex + 0.085 * math.cos(th), ey + 0.07 * math.sin(th)) for th in np.linspace(math.pi, 2 * math.pi, 9)]
            pline(img, pts, INK, 0.04 * ms)
        else:
            lid = 0.55 if mood == 'sleepy' else 0.0
            ry = 0.125 * R * sy * (1.18 if mood == 'wow' else 1.0) * (1 - 0.92 * blink) * (1 - lid)
            ell(img, cx_, cy_, 0.105 * R * sx, max(ry, 1.5), rot, WHITE)
            if blink < 0.7:
                lx, ly = look
                px_, py_ = T(ex + lx * 0.04, ey + ly * 0.04 + lid * 0.03)
                circ(img, px_, py_, 0.068 * ms, INK)
                hx_, hy_ = T(ex + lx * 0.04 - 0.022, ey + ly * 0.04 - 0.03 + lid * 0.03)
                circ(img, hx_, hy_, 0.021 * ms, WHITE)
    for sg in (-1, 1):
        cx_, cy_ = T(sg * 0.33, 0.09); circ(img, cx_, cy_, 0.058 * ms, PINK)
    mx, my = T(0, 0.14); op = clamp(mouth)
    if mood == 'cheer':
        ell(img, mx, my - 0.04 * R, 0.13 * R * sx, (0.085 + 0.045 * op) * R * sy, rot, MOUTH, -1, 0, 180)
        tx, ty = T(0, 0.205); ell(img, tx, ty, 0.06 * R * sx, 0.035 * R * sy, rot, (255, 130, 140))
    elif mood == 'wow':
        ell(img, mx, my + 0.01 * R, 0.055 * R * sx, (0.075 + 0.02 * op) * R * sy, rot, MOUTH)
    elif op > 0.08:
        rx, ry = (0.07 + 0.04 * op) * R * sx, (0.012 + 0.095 * op) * R * sy
        ell(img, mx, my - 0.025 * R + ry * 0.5, rx, ry, rot, MOUTH)
        if op > 0.5: ell(img, mx, my - 0.025 * R + ry * 0.85, rx * 0.6, ry * 0.38, rot, (255, 130, 140))
    else:
        ell(img, mx, my - 0.03 * R, 0.10 * R * sx, 0.075 * R * sy, rot, INK, max(2, int(0.03 * ms)), 20, 160)

# ---------------------------------------------------------------- narration -> mouth
def envelope(x):
    hop = AV.SR // 100; n = x.size // hop
    if n < 2: return np.zeros(1, np.float32)
    e = np.sqrt((x[:n * hop].reshape(n, hop) ** 2).mean(axis=1)); ref = max(float(np.percentile(e, 90)), 1e-5)
    e = np.convolve(np.clip(e / ref, 0, 1.3), np.array([0.2, 0.6, 0.2]), mode='same')
    return (np.clip((e - 0.10) / 0.75, 0, 1) ** 0.85).astype(np.float32)

class Mouth:
    """How wide Rayzie's mouth is open at time t, read off the narration clips with the same timing the mix uses.
    A clip that is not made yet gets a stand-in made of syllables, so stills and previews still move."""
    def __init__(self, nn, cues, dur):
        self.a = np.zeros(int((dur + 1.5) * 100) + 2, np.float32); self.real = 0
        vd = ROOT / 'zuzu' / 'voice'; pf = vd / 'pick.json'; pick = json.loads(pf.read_text()) if pf.exists() else {}
        prev_end = 0.0
        for i, (t, text) in enumerate(cues):
            name = f'zuzu-{nn}-{i:02d}'; clip = vd / 'clips' / f'{pick.get(name, name)}.flac'
            start = max(t, prev_end + AV.GAP)
            if clip.exists():
                x = AV.trim(AV.decode(clip)); d = x.size / AV.SR
                limit = (cues[i + 1][0] if i + 1 < len(cues) else dur - 0.15) - 0.05; avail = max(limit - start, 0.3)
                tempo = min(d / avail, AV.MAX_TEMPO) if d > avail else 1.0
                if tempo > 1.005: x = AV.trim(AV.decode(clip, tempo))
                env = envelope(x); d = x.size / AV.SR; self.real += 1
            else:
                d = 0.07 * len(text) + 0.25; tau = np.arange(int(d * 100)) / 100.0
                env = (np.abs(np.sin(np.pi * 4.3 * tau + i)) ** 0.8 * (0.75 + 0.25 * np.sin(2 * math.pi * 0.9 * tau)) * np.clip(np.minimum(tau, d - tau) / 0.08, 0, 1)).astype(np.float32)
            s0 = int(start * 100); e0 = min(s0 + env.size, self.a.size)
            if e0 > s0: self.a[s0:e0] = np.maximum(self.a[s0:e0], env[:e0 - s0])
            prev_end = start + d
    def at(self, t):
        f = t * 100.0; i = int(f)
        if i < 0 or i + 1 >= self.a.size: return 0.0
        return float(self.a[i] + (self.a[i + 1] - self.a[i]) * (f - i))

# ---------------------------------------------------------------- render: 60 fps, two moments per frame
OUTFPS = int(os.environ.get('ZUZU_FPS', '60'))
SUB = int(os.environ.get('ZUZU_SUB', '2'))
SHUTTER = 0.6          # fraction of a frame the "shutter" stays open
_DRAW = [None]

def _chunk2(job):
    i, f0, f1, tag = job
    path = f'{OUT}/{tag}_c{i:02d}.mp4'; tmp = path + '.part.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(OUTFPS), '-i', '-', '-an',
           '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-g', str(OUTFPS * 2), '-pix_fmt', 'yuv420p', '-threads', '1', '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE); draw = _DRAW[0]
    for f in range(f0, f1):
        t = f / OUTFPS
        if SUB <= 1: fr = draw(t)
        else:
            acc = np.zeros((H, W, 3), np.uint16)
            for j in range(SUB): cv2.add(acc, draw(max(t + (j / (SUB - 1) - 0.5) * SHUTTER / OUTFPS, 0.0)), dst=acc, dtype=cv2.CV_16U)
            fr = cv2.convertScaleAbs(acc, alpha=1.0 / SUB)
        p.stdin.write(np.ascontiguousarray(fr).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, path); return path
    raise RuntimeError('ffmpeg failed on chunk %d' % i)

def render2(draw_fn, dur, tag, wav, final, chunk_s=4.0, procs=2):
    _DRAW[0] = draw_fn
    nf = int(round(dur * OUTFPS)); cf = int(chunk_s * OUTFPS)
    jobs = [(i, f0, min(f0 + cf, nf), tag) for i, f0 in enumerate(range(0, nf, cf))]
    with Pool(procs) as pool: paths = pool.map(_chunk2, jobs)
    lst = f'{OUT}/{tag}_list.txt'; open(lst, 'w').write(''.join(f"file '{p}'\n" for p in paths))
    vid = f'{OUT}/{tag}_video.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid], check=True)
    tmp = final + '.part.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', 'loudnorm=I=-17:TP=-2:LRA=8', '-c:a', 'aac', '-b:a', '128k', '-ar', '44100', '-shortest', '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, final)
    for p in paths + [lst, vid]: os.remove(p)
    return final

def run2(mod, tag, final_name, sheet_times, dur, audio_fn):
    """Command line: `sheet [times]`, `frame <t>`, or a full render."""
    if len(sys.argv) > 1 and sys.argv[1] == 'sheet':
        ts = [float(x) for x in sys.argv[2:]] or sheet_times
        sheet(mod['draw'], ts, f'{OUT}/{tag}_sheet.png', cols=min(4, len(ts)), scale=0.28)
    elif len(sys.argv) > 1 and sys.argv[1] == 'frame':
        Image.fromarray(mod['draw'](float(sys.argv[2]))).save(f'{OUT}/{tag}_f{sys.argv[2]}.png')
    else:
        write_wav(f'{OUT}/{tag}.wav', audio_fn(), dur)
        print(render2(mod['draw'], dur, tag, f'{OUT}/{tag}.wav', f'{OUT}/{final_name}'))
