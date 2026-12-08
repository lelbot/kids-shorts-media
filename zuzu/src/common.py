"""Shared helpers for the Zuzu shorts: text pops, headers, bursts, sparkles, simple props."""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

NAVY = (34, 52, 120); BLUE = (52, 96, 214); RED = (226, 62, 76); ORG = (255, 150, 40)
GRN = (66, 184, 120); PUR = (140, 96, 226); GOLD = (255, 205, 70); GOLD2 = (255, 236, 150)
STEEL = (206, 216, 234); BROWN = (122, 84, 52)

def fade_out(t, t1, d=0.4):
    """1 before t1-d, down to 0 at t1."""
    return 1 - eio(prog(t, t1 - d, d))

def txt(img, s, size, cx, cy, t, t0, t1=None, **kw):
    """Pop text in at t0; optionally fade it out so it is gone at t1."""
    if t < t0: return
    sc, al = pop(t, t0)
    if t1 is not None: al *= fade_out(t, t1, 0.35)
    if al > 0.01: blit(img, text_rgba(s, int(size), **kw), cx, cy, sc, al)

def beats_text(img, t, items, size, cx, cy, **kw):
    """items: [(t0, text)] in time order. Shows the latest one whose time has come."""
    c = [x for x in items if t >= x[0]]
    if c: txt(img, c[-1][1], size, cx, cy, t, c[-1][0], **kw)

def burst(img, t, t0, x, y, n=6, rad=70, size=18):
    u = (t - t0) / 0.6
    if u < 0 or u > 1: return
    for i in range(n):
        a = i * 2 * math.pi / n + 0.4; d = rad * eoc(u)
        spark(img, x + d * math.cos(a), y + d * math.sin(a), size * math.sin(math.pi * u) + 2,
              (255, 255, 255) if i % 2 else (255, 214, 90), 20 * u)

def hills(img, c1=(232, 244, 255), c2=(222, 238, 254)):
    ell(img, 260, 2010, 900, 430, 0, c1)
    ell(img, 900, 2050, 900, 400, 0, c2)

def dots(img, n, seed, col, rmin=2, rmax=4, y0=0, y1=1500):
    rnd = random.Random(seed)
    for _ in range(n):
        circ(img, rnd.uniform(20, W - 20), rnd.uniform(y0, y1), rnd.uniform(rmin, rmax), col)

def twinkle(img, t, seed, n, col=(255, 255, 255), rmin=7, rmax=15, y0=60, y1=1500):
    rnd = random.Random(seed)
    for _ in range(n):
        x, y, r, ph, sp = rnd.uniform(40, W - 40), rnd.uniform(y0, y1), rnd.uniform(rmin, rmax), rnd.uniform(0, 6.28), rnd.uniform(1.2, 2.6)
        k = 0.5 + 0.5 * math.sin(t * sp + ph)
        spark(img, x, y, r * (0.35 + 0.65 * k), col)

def hop(t, t0, h=60.0, d=0.38):
    """Vertical offset (negative = up) for a quick hop starting at t0."""
    u = prog(t, t0, d)
    return -h * math.sin(math.pi * u) if 0 < u < 1 else 0.0

def zz(img, t, x, y, R, mood='happy', rot=0.0, sq=1.0, look=(0, 0), wave=None, bob=True, pack=True):
    if bob: y -= 5 * math.sin(t * 4)
    zuzu(img, x, y, R, rot, sq, mood, blink_at(t), look, wave, pack)

def paper_circle(img, x, y, r):
    circ(img, x + 9, y + 14, r, (146, 182, 224))
    circ(img, x, y, r + 3, (205, 222, 244))
    circ(img, x, y, r, (255, 255, 255))

def star_body(img, x, y, R, col=GOLD, inner=GOLD2, rot=0.0):
    rstar(img, x, y, R, col, rot)
    rstar(img, x - R * 0.02, y - R * 0.04, R * 0.62, inner, rot)

def moon(img, cx, cy, r, col, bgcol):
    circ(img, cx, cy, r, col); circ(img, cx + r * 0.42, cy - r * 0.18, r * 0.86, bgcol)

def run(mod, tag, final_name, sheet_times, dur, audio_fn):
    """Command line: `sheet`, `frame <t>`, or a full render. mod is the video module's namespace."""
    if len(sys.argv) > 1 and sys.argv[1] == 'sheet':
        ts = [float(x) for x in sys.argv[2:]] or sheet_times
        sheet(mod['draw'], ts, f'{OUT}/{tag}_sheet.png', cols=min(4, len(ts)), scale=0.28)
    elif len(sys.argv) > 1 and sys.argv[1] == 'frame':
        Image.fromarray(mod['draw'](float(sys.argv[2]))).save(f'{OUT}/{tag}_f{sys.argv[2]}.png')
    else:
        write_wav(f'{OUT}/{tag}.wav', audio_fn(), dur)
        print(render(mod['draw'], dur, tag, f'{OUT}/{tag}.wav', f'{OUT}/{final_name}'))
