import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

DUR = 25.0
T0, DT, FLY = 4.2, 1.35, 0.55
FIN = T0 + DT * 9 + 1.5
OUTRO = 21.6
NOTES = [60, 62, 64, 65, 67, 69, 71, 72, 74, 76]
WORDS = ['One', 'Two', 'Three', 'Four', 'Five', 'Six', 'Seven', 'Eight', 'Nine', 'Ten']
XS = [180, 360, 540, 720, 900]; YS = [640, 945]; SRAD = 86
SLOT = [(XS[k % 5], YS[k // 5]) for k in range(10)]
TOP = (540, 330)
BG = vgrad((20, 26, 84), (80, 58, 142))
dots(BG, 90, 3, (190, 200, 250), 1.5, 3.5)
moon(BG, 910, 250, 70, (255, 244, 205), tuple(int(v) for v in BG[250, 950]))
DIG = [text_rgba(str(k + 1), 66, WHITE, (190, 110, 20), 6, False) for k in range(10)]
DUST = Snow(40, seed=4, col=(255, 226, 140), rmin=3, rmax=7, speed=(40, 110))

VOICE = [(0.3, "Let's count ten twinkly stars!")] + [(T0 + DT * k + 0.05, WORDS[k] + ('!' if k in (4, 9) else '')) for k in range(10)] + \
        [(FIN + 0.1, "Ten twinkly stars! Hooray!"), (OUTRO + 0.2, "Count them again with a grown-up!")]

def zstate(t):
    if t < 3.0:
        x, y, R, mood, wv, look = 540, 1050, 250, 'cheer', t * 9, (0, 0)
    else:
        k = eio(prog(t, 3.0, 0.9))
        x, y, R = lerp(540, 150, k), lerp(1050, 1195, k), lerp(250, 95, k)
        mood, wv, look = ('cheer' if k < 0.5 else 'happy'), (t * 9 if k < 0.9 else None), (0.7, -0.5)
    rot, sq = 0.0, 1.0
    for k in range(10):
        tk = T0 + DT * k
        if tk <= t < tk + 0.45: mood = 'cheer'
        y += hop(t, tk, 55)
    if FIN <= t < OUTRO:
        j = abs(math.sin((t - FIN) * math.pi * 1.4)); mood, y, rot, sq = 'cheer', y - 130 * j, 6 * math.sin((t - FIN) * 8), 1 + 0.1 * (j - 0.3)
    if t >= OUTRO: mood, wv, look = 'happy', t * 9, (0, 0)
    return x, y, R, mood, wv, look, sq, rot

def draw(t):
    img = BG.copy()
    twinkle(img, t, 5, 14, (255, 244, 200), 6, 13, 80, 1450)
    hills(img, (196, 208, 246), (176, 188, 236))
    if t >= FIN: DUST.draw(img, t)
    cnt = sum(1 for k in range(10) if t >= T0 + DT * k)
    if cnt: txt(img, str(cnt), 230, TOP[0], TOP[1], t, T0 + DT * (cnt - 1), col=GOLD2, stroke=(90, 60, 160), sw=16)
    for k in range(10):
        tk = T0 + DT * k
        if t < tk: continue
        u = prog(t, tk, FLY); sx, sy = SLOT[k]
        if u < 1:
            e = eio(u); x, y = lerp(TOP[0], sx, e), lerp(TOP[1], sy, e) - 110 * math.sin(math.pi * e)
            sc = lerp(0.35, 1.0, eob(u)); rot = -200 * (1 - eoc(u))
        else:
            dt_ = t - tk - FLY
            x, y, rot = sx, sy, 4 * math.sin(t * 1.3 + k)
            sc = (1 + 0.04 * math.sin(2 * math.pi * (t * 0.8 + k * 0.13))) * (1 + 0.2 * math.exp(-8 * dt_) * math.cos(18 * dt_))
            fp = prog(t, FIN + 0.12 * k, 0.5)
            if 0 < fp < 1: sc *= 1 + 0.25 * math.sin(math.pi * fp)
            a = t * 1.8 + k
            spark(img, x + (SRAD + 16) * math.cos(a), y + (SRAD + 16) * math.sin(a), 6 + 6 * (0.5 + 0.5 * math.sin(t * 5 + k)), WHITE, t * 40)
            burst(img, t, tk + FLY, x, y, 6, 90, 14)
            burst(img, t, FIN + 0.12 * k, x, y, 6, 110, 16)
        star_body(img, x, y, SRAD * sc, GOLD, GOLD2, rot)
        blit(img, DIG[k], x, y + 6 * sc, sc, 1.0)
    # words and messages
    txt(img, "Let's count\nten twinkly\nstars!", 108, 540, 480, t, 0.2, 3.3, stroke=(70, 50, 140), sw=10)
    if T0 <= t < FIN: txt(img, WORDS[cnt - 1], 84, 540, 1385, t, T0 + DT * (cnt - 1), stroke=(70, 50, 140))
    if FIN <= t < OUTRO: txt(img, 'Ten twinkly stars!\nHooray!', 84, 540, 1385, t, FIN + 0.05, OUTRO - 0.1, stroke=(70, 50, 140))
    if t >= OUTRO: txt(img, 'Count them again\nwith a grown-up!', 70, 540, 1385, t, OUTRO, stroke=(70, 50, 140))
    x, y, R, mood, wv, look, sq, rot = zstate(t)
    zz(img, t, x, y, R, mood, rot, sq, look, wv, bob=False)
    return img

def audio():
    m = Mix(DUR); m.add(music(DUR, bpm=100, seed=8, order=(2, 3, 0, 1), density=0.45), 0, 0.4)
    A = m.add
    A(whoosh(0.5, seed=1), 0.2); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45); A(whoosh(0.4, seed=2), 2.9)
    for k in range(10):
        tk = T0 + DT * k
        A(whoosh(0.35, 0.12, seed=10 + k), tk); A(marimba(midif(NOTES[k]), 0.7, 0.55), tk + 0.02)
        A(popfx(640 + 22 * k, 0.4), tk + FLY); A(blip(1100 + 40 * k, 0.09, 0.15), tk + FLY + 0.04)
    A(tada(), FIN); A(sparkle(2, 8, 0.25), FIN + 0.1); A(sparkle(3, 6, 0.2), FIN + 0.9); A(sparkle(5, 6, 0.18), FIN + 1.8)
    A(whoosh(0.4, seed=40), OUTRO - 0.1); A(blip(900), OUTRO + 0.05); A(bell(midif(84), 1.2, 0.3, 3), OUTRO + 0.5)
    return m.b

if __name__ == '__main__':
    run(globals(), 'v8', 'Zuzu-V8-count-to-ten.mp4', [1.5, 3.6, 4.7, 6.2, 9.5, 12.5, 16.9, 18.6, 20.0, 23.0], DUR, audio)
