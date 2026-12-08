"""Small 2D animation kit for the Zuzu shorts: drawing, text, audio synth, chunked render."""
import math, os, random, subprocess, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from multiprocessing import Pool
from scipy import signal

W, H, FPS = 1080, 1920, 30
SH = 4
K = 1 << SH
AA = cv2.LINE_AA
FD = '/usr/share/fonts/truetype/google-fonts/'
OUT = os.environ.get('ZUZU_OUT', '/home/claude/out')

# ---------------------------------------------------------------- primitives
def P(x, y): return (int(round(x * K)), int(round(y * K)))
def Rr(v): return int(round(v * K))

def circ(img, x, y, r, col, th=-1):
    cv2.circle(img, P(x, y), max(1, Rr(r)), col, th, AA, SH)

def ell(img, x, y, rx, ry, ang, col, th=-1, a0=0, a1=360):
    cv2.ellipse(img, P(x, y), (max(1, Rr(rx)), max(1, Rr(ry))), ang, a0, a1, col, th, AA, SH)

def poly(img, pts, col):
    cv2.fillPoly(img, [np.array([P(x, y) for x, y in pts], np.int32)], col, AA, SH)

def pline(img, pts, col, w, closed=False):
    cv2.polylines(img, [np.array([P(x, y) for x, y in pts], np.int32)], closed, col, max(1, int(round(w))), AA, SH)

def line(img, a, b, col, w):
    cv2.line(img, P(*a), P(*b), col, max(1, int(round(w))), AA, SH)

def xf(pts, cx, cy, ang=0.0, sx=1.0, sy=1.0, ox=0.0, oy=0.0):
    a = math.radians(ang); ca, sa = math.cos(a), math.sin(a)
    out = []
    for x, y in pts:
        dx, dy = (x - cx) * sx, (y - cy) * sy
        out.append((cx + dx * ca - dy * sa + ox, cy + dx * sa + dy * ca + oy))
    return out

def rr_pts(x, y, w, h, r, n=10):
    r = min(r, w / 2, h / 2)
    pts = []
    for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
        for i in range(n + 1):
            a = math.radians(a0 + 90 * i / n)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def rrect(img, x, y, w, h, r, col, ang=0.0, pivot=None):
    pts = rr_pts(x, y, w, h, r)
    if ang:
        px, py = pivot if pivot else (x + w / 2, y + h / 2)
        pts = xf(pts, px, py, ang)
    poly(img, pts, col)

def star_pts(cx, cy, R, rot=0.0, ratio=0.5, n=5):
    pts = []
    for i in range(2 * n):
        r = R if i % 2 == 0 else R * ratio
        a = math.radians(-90 + rot + i * 180.0 / n)
        pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts

def rstar(img, cx, cy, R, col, rot=0.0, ratio=0.5, rnd=0.12):
    k = R * rnd
    pts = star_pts(cx, cy, R - 1.7 * k, rot, ratio)
    poly(img, pts, col)
    pline(img, pts, col, 2 * k, True)

def spark(img, x, y, r, col, rot=0.0):
    pts = []
    for i in range(8):
        rr = r if i % 2 == 0 else r * 0.26
        a = math.radians(rot + i * 45 - 90)
        pts.append((x + rr * math.cos(a), y + rr * math.sin(a)))
    poly(img, pts, col)

# ---------------------------------------------------------------- easing
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def lerp(a, b, t): return a + (b - a) * t
def prog(t, t0, d): return clamp((t - t0) / d)
def eio(x): x = clamp(x); return x * x * (3 - 2 * x)
def eoc(x): x = clamp(x); return 1 - (1 - x) ** 3
def eob(x, s=1.70158):
    x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2
def pop(t, t0, d=0.38):
    u = clamp((t - t0) / d)
    return eob(u), clamp(u * 3.0)
def blink_at(t, period=3.1, off=0.0):
    p = (t + off) % period
    return 1.0 - abs(p - 0.07) / 0.07 if p < 0.14 else 0.0

# ---------------------------------------------------------------- scenery
def vgrad(top, bot):
    t = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    col = (np.array(top, np.float32)[None, :] * (1 - t) + np.array(bot, np.float32)[None, :] * t).astype(np.uint8)
    return np.ascontiguousarray(np.repeat(col[:, None, :], W, axis=1))

class Snow:
    def __init__(self, n=50, seed=1, col=(255, 255, 255), rmin=3, rmax=9, speed=(60, 160)):
        rnd = random.Random(seed)
        self.f = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(rmin, rmax), rnd.uniform(*speed),
                   rnd.uniform(0, 6.28), rnd.uniform(0.5, 1.5), rnd.uniform(10, 40)) for _ in range(n)]
        self.col = col
    def draw(self, img, t):
        for x, y, r, sp, ph, fr, sw in self.f:
            circ(img, x + sw * math.sin(t * fr + ph), (y + sp * t) % (H + 40) - 20, r, self.col)

class Confetti:
    COLS = [(255, 99, 110), (255, 196, 60), (80, 200, 140), (90, 160, 255), (190, 120, 255), (255, 140, 200)]
    def __init__(self, n=80, seed=5, t0=0.0):
        rnd = random.Random(seed); self.t0 = t0
        self.p = [(rnd.uniform(30, W - 30), rnd.uniform(0, 1.4), rnd.uniform(160, 330), rnd.uniform(-60, 60),
                   rnd.uniform(0, 6.28), rnd.uniform(-6, 6), rnd.uniform(13, 24), rnd.choice(self.COLS)) for _ in range(n)]
    def draw(self, img, t):
        tt = t - self.t0
        if tt < 0: return
        for x0, dl, vy, vx, r0, rs, sz, col in self.p:
            tl = tt - dl
            if tl < 0: continue
            y = -30 + vy * tl
            if y > H + 30: continue
            x = x0 + vx * tl + 24 * math.sin(tl * 3 + r0)
            ang = r0 + rs * tl; ca, sa = math.cos(ang), math.sin(ang)
            w, h = sz, sz * 0.55
            poly(img, [(x + px * ca - py * sa, y + px * sa + py * ca) for px, py in ((-w, -h), (w, -h), (w, h), (-w, h))], col)

# ---------------------------------------------------------------- text
_tc = {}
def text_rgba(s, size, col=(255, 255, 255), stroke=(34, 52, 120), sw=None, shadow=True):
    key = (s, size, col, stroke, sw, shadow)
    if key in _tc: return _tc[key]
    f = ImageFont.truetype(FD + 'Poppins-Bold.ttf', size)
    sw = int(size * 0.075) if sw is None else min(sw, int(size * 0.09))
    gap = int(size * 0.30); lh = int(size * 1.30)
    asc, desc = f.getmetrics()
    d0 = ImageDraw.Draw(Image.new('RGBA', (8, 8)))
    lines = []
    for ln in s.split('\n'):
        ws = ln.split(' '); wl = [d0.textlength(w, font=f) for w in ws]
        lines.append((ws, wl, sum(wl) + gap * (len(ws) - 1)))
    pad = sw + 16
    w = int(math.ceil(max(l[2] for l in lines))) + 2 * pad
    h = lh * (len(lines) - 1) + asc + desc + 2 * pad + int(size * 0.1)
    im = Image.new('RGBA', (w, h), tuple(stroke) + (0,))
    d = ImageDraw.Draw(im, 'RGBA')
    for pass_ in ((0, 1) if shadow else (1,)):
        for i, (ws, wl, tot) in enumerate(lines):
            x = (w - tot) / 2; yb = pad + asc + i * lh
            for wd, wlen in zip(ws, wl):
                if pass_ == 0:
                    d.text((x, yb + size * 0.07), wd, font=f, fill=(0, 0, 0, 60), anchor='ls', stroke_width=sw, stroke_fill=(0, 0, 0, 60))
                else:
                    d.text((x, yb), wd, font=f, fill=tuple(col) + (255,), anchor='ls', stroke_width=sw, stroke_fill=tuple(stroke) + (255,))
                x += wlen + gap
    arr = np.array(im); _tc[key] = arr
    return arr

def blit(img, rgba, cx, cy, scale=1.0, alpha=1.0):
    if alpha <= 0.01 or scale <= 0.02: return
    if abs(scale - 1.0) > 1e-3:
        rgba = cv2.resize(rgba, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR)
    h, w = rgba.shape[:2]
    x0, y0 = int(round(cx - w / 2)), int(round(cy - h / 2))
    X0, Y0, X1, Y1 = max(x0, 0), max(y0, 0), min(x0 + w, W), min(y0 + h, H)
    if X0 >= X1 or Y0 >= Y1: return
    src = rgba[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]
    a = (src[..., 3:4].astype(np.float32) / 255.0) * alpha
    dst = img[Y0:Y1, X0:X1].astype(np.float32)
    img[Y0:Y1, X0:X1] = (src[..., :3].astype(np.float32) * a + dst * (1 - a)).astype(np.uint8)

def say(img, s, size, cx, cy, t, t0, **kw):
    sc, al = pop(t, t0)
    blit(img, text_rgba(s, size, **kw), cx, cy, sc, al)

# ---------------------------------------------------------------- Zuzu
YEL = (255, 200, 55); YEL2 = (255, 225, 110); TEAL = (40, 160, 172); TEALD = (28, 118, 130)
INK = (58, 38, 52); PINK = (255, 140, 130); WHITE = (255, 255, 255); MOUTH = (112, 36, 52)

def zuzu(img, x, y, R=150.0, rot=0.0, sq=1.0, mood='happy', blink=0.0, look=(0, 0), wave=None, pack=True):
    """mood: happy | cheer | wow | sleepy.  wave: phase (radians) to wave the right hand."""
    sx = 1 / math.sqrt(max(sq, 0.2)); sy = sq
    a = math.radians(rot); ca, sa = math.cos(a), math.sin(a)
    def T(lx, ly):
        px, py = lx * R * sx, ly * R * sy
        return (x + px * ca - py * sa, y + px * sa + py * ca)
    ms = R * (sx + sy) / 2
    if pack:
        poly(img, [T(*p) for p in rr_pts(-0.5, -0.2, 1.0, 0.85, 0.24)], TEAL)
        poly(img, [T(*p) for p in rr_pts(-0.28, 0.3, 0.56, 0.32, 0.1)], TEALD)
    for sg in (-1, 1):
        fx, fy = T(sg * 0.5, 0.84)
        ell(img, fx, fy, 0.17 * R * sx, 0.105 * R * sy, rot, (150, 90, 62))
    k = 0.12
    body = [T(*p) for p in star_pts(0, 0, 1 - 1.7 * k)]
    poly(img, body, YEL); pline(img, body, YEL, 2 * k * ms, True)
    inner = [T(*p) for p in star_pts(-0.02, -0.05, 0.78 * (1 - 1.7 * k))]
    poly(img, inner, YEL2); pline(img, inner, YEL2, 2 * k * 0.78 * ms, True)
    for sg in (-1, 1):  # mittens at the side points
        hx, hy = 0.96 * sg, -0.30
        if wave is not None and sg == 1:
            hx += 0.05 * math.cos(wave); hy -= 0.20 + 0.18 * math.sin(wave)
        px_, py_ = T(hx, hy)
        circ(img, px_, py_, 0.14 * ms, WHITE)
        circ(img, px_, py_, 0.14 * ms, (215, 225, 240), max(1, int(0.02 * ms)))
    for sg in (-1, 1):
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
        cx_, cy_ = T(sg * 0.33, 0.09)
        circ(img, cx_, cy_, 0.058 * ms, PINK)
    mx, my = T(0, 0.14)
    if mood in ('happy', 'sleepy'):
        ell(img, mx, my - 0.03 * R, 0.10 * R * sx, 0.075 * R * sy, rot, INK, max(2, int(0.03 * ms)), 20, 160)
    elif mood == 'cheer':
        ell(img, mx, my - 0.04 * R, 0.13 * R * sx, 0.12 * R * sy, rot, MOUTH, -1, 0, 180)
        tx, ty = T(0, 0.205)
        ell(img, tx, ty, 0.06 * R * sx, 0.035 * R * sy, rot, (255, 130, 140))
    elif mood == 'wow':
        ell(img, mx, my + 0.01 * R, 0.055 * R * sx, 0.075 * R * sy, rot, MOUTH)

# ---------------------------------------------------------------- audio
SR = 44100
def tarr(d): return np.arange(int(d * SR)) / SR
def midif(m): return 440.0 * 2 ** ((m - 69) / 12.0)

class Mix:
    def __init__(self, dur): self.b = np.zeros(int((dur + 2.0) * SR), np.float32)
    def add(self, sig, t, g=1.0):
        i = int(t * SR); sig = np.asarray(sig, np.float32)
        if i < 0: sig = sig[-i:]; i = 0
        n = min(len(sig), len(self.b) - i)
        if n > 0: self.b[i:i + n] += sig[:n] * g

def bell(f, d=0.9, a=0.5, dec=4.5):
    t = tarr(d)
    s = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2 * f * t) * np.exp(-t * 8) + 0.12 * np.sin(2 * np.pi * 3.01 * f * t) * np.exp(-t * 12)
    return a * s * (1 - np.exp(-t * 600)) * np.exp(-t * dec)
def marimba(f, d=0.45, a=0.5):
    t = tarr(d)
    s = np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * 4 * f * t) * np.exp(-t * 25) + 0.2 * np.sin(2 * np.pi * 9.2 * f * t) * np.exp(-t * 60)
    return a * s * (1 - np.exp(-t * 800)) * np.exp(-t * 9)
def padn(f, d, a=0.2):
    t = tarr(d); env = np.minimum(1, t / 0.25) * np.minimum(1, (d - t) / 0.35)
    return a * (np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) * env
def bass(f, d=0.5, a=0.5):
    t = tarr(d)
    return a * (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t)) * (1 - np.exp(-t * 500)) * np.exp(-t * 4.5)
def popfx(f0=650, a=0.55):
    t = tarr(0.18); f = f0 * np.exp(-t * 22) + 220
    return a * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 22)
def blip(f=900, d=0.09, a=0.3):
    t = tarr(d); return a * np.sin(2 * np.pi * f * t) * np.exp(-t * 38)
def whoosh(d=0.5, a=0.22, seed=0):
    rng = np.random.default_rng(seed); n = rng.standard_normal(int(d * SR))
    sos = signal.butter(2, [300 / (SR / 2), 2800 / (SR / 2)], 'band', output='sos')
    t = tarr(d); return a * signal.sosfilt(sos, n) * np.sin(np.pi * np.minimum(t / d, 1)) ** 2
def thump(f=95, d=0.24, a=0.65):
    t = tarr(d); fr = f * np.exp(-t * 9) + 52
    return a * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 13)
def plop(a=0.5):
    t = tarr(0.2); fr = 430 * np.exp(-t * 14) + 120
    return a * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 16)
def sparkle(seed=0, n=6, a=0.22):
    rnd = random.Random(seed); out = np.zeros(int(0.9 * SR), np.float32)
    for i in range(n):
        s = bell(rnd.choice([1568, 1760, 2093, 2349, 2637, 3136]), 0.5, a, 8.0); o = int(i * 0.045 * SR)
        out[o:o + len(s)] += s[:len(out) - o]
    return out
def tada(a=0.4):
    out = np.zeros(int(1.8 * SR), np.float32)
    for i, m in enumerate((72, 76, 79, 84)):
        s = bell(midif(m), 1.4, a, 2.6); o = int(i * 0.09 * SR); out[o:o + len(s)] += s[:len(out) - o]
    for m in (60, 64, 67):
        s = padn(midif(m), 1.5, 0.08); out[int(0.27 * SR):int(0.27 * SR) + len(s)] += s[:len(out) - int(0.27 * SR)]
    return out
def tick(a=0.25):
    t = tarr(0.04); return a * np.sin(2 * np.pi * 1400 * t) * np.exp(-t * 90)
def boing(a=0.4):
    t = tarr(0.45); fr = 240 + 260 * np.exp(-t * 7) * (1 + 0.25 * np.sin(2 * np.pi * 13 * t))
    return a * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 6.5)
def wobble(d=1.2, a=0.18):
    t = tarr(d); return a * np.sin(2 * np.pi * 110 * t) * (0.5 + 0.5 * np.sin(2 * np.pi * 6 * t)) * np.sin(np.pi * np.minimum(t / d, 1))

def music(dur, bpm=108, seed=3, gain=1.0, start=0.0, density=0.6, order=(0, 1, 2, 3)):
    rnd = random.Random(seed); beat = 60.0 / bpm; m = Mix(dur)
    chords = [(36, [64, 67, 72], [60, 64, 67]), (31, [62, 67, 74], [59, 62, 67]),
              (33, [64, 69, 72], [57, 60, 64]), (29, [69, 72, 76], [57, 60, 65])]
    sc = [67, 69, 72, 74, 76, 79, 81, 84]
    prev = 76
    for b in range(int((dur - start) / (4 * beat)) + 2):
        root, tg, pd = chords[order[b % 4]]; t0 = start + b * 4 * beat
        for n in pd: m.add(padn(midif(n), 4 * beat * 0.98), t0, 0.07 * gain)
        m.add(bass(midif(root + 12)), t0, 0.26 * gain); m.add(bass(midif(root + 12)), t0 + 2 * beat, 0.18 * gain)
        for s in range(8):
            if s % 4 == 0: note = rnd.choice(tg)
            else:
                if rnd.random() > density: continue
                i = min(range(len(sc)), key=lambda k: abs(sc[k] - prev))
                note = sc[max(0, min(len(sc) - 1, i + rnd.choice([-2, -1, 1, 2])))]
            prev = note
            m.add(marimba(midif(note), 0.45, 0.5), t0 + s * beat / 2, 0.26 * gain)
    return m.b[:int((dur + 2.0) * SR)]

def write_wav(path, mix, dur, fade_out=1.2):
    x = mix[:int(dur * SR)].copy()
    n = int(fade_out * SR); x[-n:] *= np.linspace(1, 0, n) ** 1.5
    x[:int(0.03 * SR)] *= np.linspace(0, 1, int(0.03 * SR))
    pk = np.max(np.abs(x)) or 1.0; x = x / pk * 0.85
    st = (np.stack([x, x], 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())

# ---------------------------------------------------------------- render
DRAW = None
def _chunk(job):
    i, f0, f1, tag = job
    path = f'{OUT}/{tag}_c{i:02d}.mp4'; tmp = path + '.part.mp4'
    cmd = ['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS),
           '-i', '-', '-an', '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '23', '-pix_fmt', 'yuv420p',
           '-threads', '1', '-movflags', '+faststart', tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for f in range(f0, f1):
        p.stdin.write(np.ascontiguousarray(DRAW(f / FPS)).tobytes())
    p.stdin.close()
    if p.wait() == 0:
        os.replace(tmp, path); return path
    raise RuntimeError('ffmpeg failed on chunk %d' % i)

def render(draw_fn, dur, tag, wav, final, chunk_s=5.0, procs=2):
    global DRAW
    DRAW = draw_fn
    nf = int(round(dur * FPS)); cf = int(chunk_s * FPS)
    jobs = [(i, f0, min(f0 + cf, nf), tag) for i, f0 in enumerate(range(0, nf, cf))]
    with Pool(procs) as pool: paths = pool.map(_chunk, jobs)
    lst = f'{OUT}/{tag}_list.txt'
    open(lst, 'w').write(''.join(f"file '{p}'\n" for p in paths))
    vid = f'{OUT}/{tag}_video.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', lst, '-c', 'copy', vid], check=True)
    tmp = final + '.part.mp4'
    subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-i', vid, '-i', wav, '-map', '0:v', '-map', '1:a', '-c:v', 'copy',
                    '-af', 'loudnorm=I=-17:TP=-2:LRA=8', '-c:a', 'aac', '-b:a', '128k', '-ar', '44100', '-shortest',
                    '-movflags', '+faststart', tmp], check=True)
    os.replace(tmp, final)
    for p in paths + [lst, vid]: os.remove(p)
    return final

def sheet(draw_fn, times, path, cols=4, scale=0.3):
    ims = []
    for t in times:
        fr = draw_fn(t); ims.append(Image.fromarray(fr).resize((int(W * scale), int(H * scale)), Image.LANCZOS))
    rows = (len(ims) + cols - 1) // cols
    sh = Image.new('RGB', (cols * ims[0].width + (cols + 1) * 6, rows * ims[0].height + (rows + 1) * 6), (30, 30, 30))
    for i, im in enumerate(ims):
        sh.paste(im, (6 + (i % cols) * (im.width + 6), 6 + (i // cols) * (im.height + 6)))
    sh.save(path)
