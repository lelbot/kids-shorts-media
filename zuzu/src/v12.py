import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

BPM = 124; BEAT = 60.0 / BPM; L = 8.5 * BEAT
D0 = [3.6, 3.6 + L + 2.2, 3.6 + 2 * (L + 2.2)]
F0 = [d + L for d in D0]
OUT0 = F0[2] + 2.2
DUR = OUT0 + 3.8
BX, BY, BR = 540, 850, 230
BGS = [vgrad((255, 212, 236), (222, 198, 255)), vgrad((190, 240, 234), (212, 224, 255)), vgrad((255, 226, 188), (255, 204, 226))]
WORDS = ['Dance!', 'Wiggle!', 'Spin!']
WCOL = [((255, 92, 140), (150, 26, 70)), ((255, 150, 40), (150, 66, 8)), ((150, 100, 240), (70, 40, 140))]
CAPS = ['Dance, dance, dance!', 'Wiggle, wiggle, wiggle!', 'Spin, spin, spin!']
CF = Confetti(70, seed=7, t0=OUT0)
VOICE = [(0.3, "Let's dance with Rayzie!"), (D0[0] + 0.1, "Dance, dance, dance!"), (F0[0] + 0.05, "Freeze!"), (D0[1] + 0.1, "Dance again! Wiggle, wiggle, wiggle!"),
         (F0[1] + 0.05, "Freeze!"), (D0[2] + 0.1, "One more time! Spin, spin, spin!"), (F0[2] + 0.05, "Freeze!"), (OUT0 + 0.2, "Great dancing!")]

def phase(t):
    if t < D0[0]: return 'intro', 0
    for i in range(3):
        if D0[i] <= t < F0[i]: return 'dance', i
        nxt = D0[i + 1] if i < 2 else OUT0
        if F0[i] <= t < nxt: return 'freeze', i
    return 'out', 2

def pose(i, tt):
    if i == 0:
        return dict(x=BX + 120 * math.sin(2 * math.pi * tt / (4 * BEAT)), y=BY - 80 * abs(math.sin(math.pi * tt / BEAT)), rot=10 * math.sin(2 * math.pi * tt / (2 * BEAT)), sq=1.0, wave=tt * 10)
    if i == 1:
        f = 13.25 / L; s = math.sin(2 * math.pi * f * tt)
        return dict(x=BX + 36 * s, y=BY - 20 * abs(s), rot=16 * s, sq=1 + 0.10 * math.sin(2 * math.pi * 2 * f * tt), wave=tt * 12)
    return dict(x=BX + 60 * math.sin(2 * math.pi * tt / (8 * BEAT)), y=BY - 90 * abs(math.sin(math.pi * tt / (2 * BEAT))), rot=360.0 * tt / (L / 4), sq=1.0, wave=None)

def shadow(img, x, y, rx, ry, a=0.16):
    x0, x1, y0, y1 = max(0, int(x - rx - 4)), min(W, int(x + rx + 4)), max(0, int(y - ry - 4)), min(H, int(y + ry + 4))
    if x1 <= x0 or y1 <= y0: return
    roi = img[y0:y1, x0:x1]; m = np.zeros(roi.shape[:2], np.uint8)
    cv2.ellipse(m, (int(x - x0), int(y - y0)), (int(rx), int(ry)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    mm = (m.astype(np.float32) / 255.0 * a)[..., None]
    roi[:] = (roi.astype(np.float32) * (1 - mm)).astype(np.uint8)

def note(img, x, y, s, col):
    ell(img, x, y, 17 * s, 12 * s, -20, col); line(img, (x + 14 * s, y - 4 * s), (x + 14 * s, y - 64 * s), col, 6 * s)
    poly(img, [(x + 14 * s, y - 64 * s), (x + 44 * s, y - 44 * s), (x + 14 * s, y - 44 * s)], col)

def crystal(img, x, y, r, rot, col=(255, 255, 255), edge=(120, 176, 240)):
    for k in range(3):
        a = math.radians(rot + 60 * k); dx, dy = r * math.cos(a), r * math.sin(a)
        line(img, (x - dx, y - dy), (x + dx, y + dy), edge, max(3, r * 0.3)); 
    for k in range(3):
        a = math.radians(rot + 60 * k); dx, dy = r * math.cos(a), r * math.sin(a)
        line(img, (x - dx, y - dy), (x + dx, y + dy), col, max(2, r * 0.16))

NOTES = [(random.Random(i).uniform(60, 1020), random.Random(i + 50).uniform(0, 1), random.Random(i + 90).uniform(0.7, 1.2), [(255, 110, 150), (255, 170, 60), (120, 100, 240), (60, 190, 170)][i % 4]) for i in range(9)]
ICE = [(random.Random(i).uniform(0, 6.28), random.Random(i + 7).uniform(300, 470), random.Random(i + 14).uniform(22, 44)) for i in range(12)]

def draw(t):
    ph, i = phase(t)
    img = BGS[i if ph != 'intro' else 0].copy()
    ell(img, 540, 1215, 400, 74, 0, (255, 255, 255)); ell(img, 540, 1215, 330, 54, 0, (255, 236, 250))
    if ph in ('intro', 'dance'):
        for k, (nx, ph0, sp, col) in enumerate(NOTES):
            yy = 1250 - ((t * 120 * sp + ph0 * 1300) % 1250); note(img, nx + 18 * math.sin(t * 2 + k), yy, 1.0, col)
    if ph == 'intro':
        k = eio(prog(t, 2.7, 0.8)); x, y, R = lerp(540, BX, k), lerp(900, BY, k), lerp(250, BR, k)
        rot = 7 * math.sin(t * 6); sq = 1.0; wv = t * 9; mood = 'cheer'; y -= 40 * abs(math.sin(t * 5))
    elif ph == 'dance':
        p = pose(i, t - D0[i]); x, y, rot, sq, wv = p['x'], p['y'], p['rot'], p['sq'], p['wave']; R = BR; mood = 'cheer'
    elif ph == 'freeze':
        p = pose(i, L); x, y, rot, sq, wv = p['x'], p['y'], p['rot'], p['sq'], None; R = BR; mood = 'wow' if i != 1 else 'cheer'
    else:
        j = abs(math.sin((t - OUT0) * math.pi * 1.4)); x, y, R, mood, rot, sq, wv = BX, BY - 100 * j, BR, 'cheer', 6 * math.sin((t - OUT0) * 8), 1.0, None
    shadow(img, x, 1225, 150 * max(0.5, 1 - (1225 - 380 - y) / 1000.0 * 0.0 - max(0, BY - y) / 500.0), 26)
    zuzu(img, x, y, R, rot, sq, mood, blink_at(t) if ph != 'freeze' else 0.0, (0, 0), wv)
    if ph == 'freeze':
        a = 0.42 * eoc(prog(t, F0[i], 0.25)) * (1 - eio(prog(t, (D0[i + 1] if i < 2 else OUT0) - 0.2, 0.2)))
        img[:] = (img.astype(np.float32) * (1 - a) + np.array((196, 226, 255), np.float32) * a).astype(np.uint8)
        for k, (ang, rad, r) in enumerate(ICE):
            u = eob(prog(t, F0[i] + 0.04 * k, 0.4)); sc = u * (0.85 + 0.15 * math.sin(t * 3 + k))
            if sc > 0.02: crystal(img, x + rad * math.cos(ang) * 0.9, y + rad * math.sin(ang) * 0.75, r * sc, 20 * t + 30 * k)
        burst(img, t, F0[i], x, y, 10, 330, 24)
        nxt = D0[i + 1] if i < 2 else OUT0
        txt(img, 'Freeze!', 170, 540, 275, t, F0[i] + 0.05, nxt - 0.05, col=(235, 246, 255), stroke=(40, 90, 190), sw=14)
        txt(img, 'Hold still!', 84, 540, 1385, t, F0[i] + 0.5, nxt - 0.05, sw=9)
    elif ph == 'dance':
        txt(img, WORDS[i], 160, 540, 275, t, D0[i], F0[i], col=WCOL[i][0], stroke=WCOL[i][1], sw=14)
        txt(img, CAPS[i], 70, 540, 1385, t, D0[i] + 0.3, F0[i], sw=9)
    elif ph == 'out':
        CF.draw(img, t)
        txt(img, 'Great dancing!', 120, 540, 275, t, OUT0 + 0.1, col=(255, 255, 255), stroke=(150, 40, 120), sw=12)
        txt(img, 'Play it again\nwith your family!', 66, 540, 1385, t, OUT0 + 1.2, sw=8)
    if ph == 'intro' or (ph == 'dance' and i == 0 and t < D0[0] + 0.0):
        pass
    txt(img, "Let's dance\nwith Rayzie!", 112, 540, 400, t, 0.2, 3.3, col=WHITE, stroke=(150, 40, 120), sw=12)
    txt(img, 'Clear a safe space first!', 62, 540, 1385, t, 0.9, 3.4, sw=8)
    return img

def seg(dur, **kw):
    m = music(dur, **kw)[:int(dur * SR)].copy(); n = int(0.06 * SR); m[-n:] *= np.linspace(1, 0, n); return m

def icefx(a=0.3):
    t = tarr(0.5); fr = 2000 * np.exp(-t * 7) + 320
    return a * np.sin(2 * np.pi * np.cumsum(fr) / SR) * np.exp(-t * 7)

def audio():
    m = Mix(DUR); A = m.add
    A(seg(F0[0], bpm=BPM, seed=12, order=(0, 1, 2, 3), density=0.7), 0, 0.55)
    A(seg(L, bpm=BPM, seed=13, order=(1, 2, 3, 0), density=0.7), D0[1], 0.55)
    A(seg(L, bpm=BPM, seed=14, order=(2, 3, 0, 1), density=0.75), D0[2], 0.55)
    A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45)
    for k in range(3):
        for b in range(int(L / BEAT)): A(thump(88, 0.14, 0.22), D0[k] + b * BEAT) if k != 1 else A(tick(0.3), D0[k] + b * BEAT * 0.5)
        A(icefx(0.35), F0[k]); A(sparkle(k, 10, 0.3), F0[k] + 0.02); A(sparkle(k + 4, 8, 0.2), F0[k] + 0.7); A(tick(0.5), F0[k] + 0.05)
        A(whoosh(0.4, 0.18, seed=80 + k), (D0[k + 1] if k < 2 else OUT0) - 0.25)
    A(tada(), OUT0); A(sparkle(9, 8, 0.25), OUT0 + 0.1); A(sparkle(10, 6, 0.2), OUT0 + 1.0)
    A(seg(DUR - OUT0, bpm=104, seed=15, order=(3, 0, 1, 2), density=0.5), OUT0 + 0.2, 0.45)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v12', 'Zuzu-V12-freeze-dance.mp4', [1.5, 5.0, 7.0, 8.9, 11.5, 14.8, 18.0, 21.2, 23.0, 25.0], DUR, audio)
