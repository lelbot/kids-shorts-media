"""Episode engine for the Rayzie shorts (v2: staged scenes, springy motion, a talking Rayzie).

A short is a small JSON spec (zuzu/specs/NN-slug.json). This file turns a spec into frames, music, narration cues and a post
manifest. Formats: count_it, silhouette, pattern, whats_missing, feelings, move_along, breathe. The spec fields are listed in zuzu/WEEKLY.md.
Run it through episode.py, not directly. Look at stage.py for the toolkit (springs, drops, sprites, shadows, backdrop, Rayzie).

How a scene is built: the backdrop (sky, clouds, hills, ground) is always there. A round puts its pictures on the ground first
(they drop in with a bounce and a soft shadow) and only then asks the question, so whatever is talked about is already in the frame.
Rayzie stands at the left, looks at what is being talked about, points at it, hops when something is counted and cheers on the answer.
"""
import os, sys, json, random, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from stage import *

CENTER = (540, 1286, 250)      # Rayzie's feet and size in the first and the last seconds
PRES = (170, 1385, 125)        # where she stands while a quiz is on
BX = 640                       # middle of the bottom captions in a quiz
CAPW = 620                     # the widest a bottom caption may be, so it stays clear of Rayzie
GREEN_TXT = dict(col=GRN, stroke=(24, 100, 56), sw=12)
NUMW = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
SIL = (40, 56, 108)
PHON = '[Rayzie](/ɹˈAzi/)'    # how Kokoro should say the name
FALL = math.sqrt(2 * 300.0 / G)   # seconds a 300 px drop takes


def wrap(s, n=23):
    """Break a long caption into two lines near its middle, preferring the end of a sentence."""
    if '\n' in s or len(s) <= n: return s
    sp = [i for i, c in enumerate(s) if c == ' ']
    if not sp: return s
    mid = len(s) / 2; i = min(sp, key=lambda i: abs(i - mid) - (6 if s[i - 1] in '.!?' else 0))
    return s[:i] + '\n' + s[i + 1:]


def wash(img, a, col=255):
    if a > 0.01: img[:] = (img.astype(np.float32) * (1 - a) + col * a).astype(np.uint8)


def qmark(img, x, y, s=1.0, size=170, a=1.0):
    pm = text_pm('?', size, col=GOLD, stroke=(196, 132, 20), sw=10); h, w = pm.shape[:2]
    put(img, pm, w / 2, h / 2, x, y, s, s, 0.0, a)


def seg(dur, **kw):
    m = music(dur, **kw)[:int(dur * SR)].copy(); n = int(0.06 * SR); m[-n:] *= np.linspace(1, 0, n); return m


def block_draw(img, x, y, half, spec):
    """A toy block: a white face with a thick front lip, and a picture on it."""
    poly(img, rr_pts(x - half + 4, y - half + 18, 2 * half, 2 * half, half * .26), (176, 198, 232))
    poly(img, rr_pts(x - half, y - half, 2 * half, 2 * half, half * .26), (255, 255, 255))
    if spec: icon(img, spec, x, y, half * 0.78)


def block_sprite(spec, half): return make_sprite(('b', spec), lambda im, x, y, rr: block_draw(im, x, y, rr, spec), half)


class Base:
    """What every format shares: the backdrop, the first and last seconds, how Rayzie gets from the centre to her place and back, the cue list."""
    FORMAT = ''; THEME = 'cream'
    TITLE = 'Play with\nRayzie!'; SUB = None
    INTRO_SAY = "Hi, I'm Rayzie! Let's play!"
    OUTRO_TOP = 'Great job!'; OUTRO_BOT = 'Watch again\nand play along!'; OUTRO_SAY = 'Great job! Watch again and play along!'
    AGES = '2-5'; CONFETTI = True; INTRO_END = 2.8
    CAPTION = 'A quick game with Rayzie for little ones.'; YT_TITLE = 'Play With Rayzie | Kids Short'; YT_DESC = 'A quick game with Rayzie for little ones.'
    TAGS = '#kidslearning #toddlers #preschool'

    def __init__(self, spec):
        self.s = spec
        self.title = spec.get('title', self.TITLE); self.sub = spec.get('sub', self.SUB)
        self.intro_say = spec.get('intro_say', self.INTRO_SAY)
        self.outro = (spec.get('outro_top', self.OUTRO_TOP), spec.get('outro_bot', self.OUTRO_BOT))
        self.outro_say = spec.get('outro_say', self.OUTRO_SAY)
        self.speed = {}            # cue index -> narration speed, when a line should be slower than usual
        self.conf = None; self._mouth = None
        self.fname = f"zuzu-{spec['id']:02d}-{spec['slug']}.mp4"

    def finish_setup(self):
        """Call at the end of a subclass __init__ once OUT0 and the cue list are known."""
        self.DUR = round(self.OUT0 + 3.2, 1)
        self.bd = Backdrop(self.s.get('theme', self.THEME), self.s['id'], self.DUR)
        self.conf = Confetti(70, seed=7, t0=self.OUT0)
        self.cues.insert(0, (0.25, self.intro_say))
        self.cues.append((round(self.OUT0 + 0.2, 2), self.outro_say))
        self.cues.sort(key=lambda c: c[0])
        self.cues = [(round(t, 2), x) for t, x in self.cues]

    def mo(self, t):
        if self._mouth is None: self._mouth = Mouth(f"{self.s['id']:02d}", self.cues, self.DUR)
        return self._mouth.at(t)

    # ---- the first and last seconds
    def intro_texts(self, img, t):
        if t < self.INTRO_END:
            txt2(img, self.title, 100, 540, 470, t, -0.45, self.INTRO_END, w=22, z=0.6, bob=3.0, sw=12)
            name_tag(img, 540, 1405, t, 0.35, 66, self.INTRO_END - 0.1)
            if self.sub: txt2(img, self.sub, 54, 540, 1535, t, 0.9, self.INTRO_END, sw=8)

    def outro_draw(self, img, t):
        if t < self.OUT0: return
        if self.CONFETTI: self.conf.draw(img, t)
        e = self.DUR - 0.25
        txt2(img, self.outro[0], 96, 540, 270, t, self.OUT0 + 0.1, e, tilt=-4, **GREEN_TXT)
        txt2(img, self.outro[1], 62, 540, 1420, t, self.OUT0 + 1.2, e, sw=8)
        burst(img, t, self.OUT0 + 0.1, 540, 780, 10, 380, 24)

    def center_pose(self, t):
        w = t * 9
        return dict(x=CENTER[0], gy=CENTER[1], R=CENTER[2], rot=2 * math.sin(t * 2.2), sq=1 + 0.02 * math.sin(t * 5), mood='cheer', look=(0, 0), ground=CENTER[1],
                    armL=ARMS['rest'](-1), armR=(0.96 + 0.05 * math.cos(w), -0.50 - 0.18 * math.sin(w)))

    def outro_pose(self, t):
        u = t - self.OUT0; j = abs(math.sin(u * math.pi * 1.4)); w = t * 7
        return dict(x=CENTER[0], gy=CENTER[1] - 70 * j, R=CENTER[2], rot=6 * math.sin(u * 8) * (1 - 0.6 * j), sq=1 + 0.07 * (j - 0.4), mood='cheer', look=(0, 0), ground=CENTER[1],
                    armL=(-0.84, -1.04 + 0.10 * math.sin(w)), armR=(0.84, -1.04 + 0.10 * math.sin(w + 1.6)))

    @staticmethod
    def travel(pa, pb, k):
        """Blend two poses with a hop in between."""
        e = eio(k); p = {}
        for f in ('x', 'R', 'rot', 'ground'): p[f] = lerp(pa[f], pb[f], e)
        p['gy'] = lerp(pa['gy'], pb['gy'], e) - 150 * math.sin(math.pi * k)
        p['sq'] = lerp(pa['sq'], pb['sq'], e) + 0.12 * math.sin(math.pi * k)
        p['mood'] = pa['mood'] if k < 0.5 else pb['mood']
        p['look'] = lerpv(pa['look'], pb['look'], e)
        for f, sg in (('armL', -1), ('armR', 1)): p[f] = lerpv(pa[f] or REST[sg], pb[f] or REST[sg], e)
        return p

    def pose(self, t):
        a, b, c = self.INTRO_END - 0.5, self.INTRO_END + 0.3, self.OUT0 + 0.8
        if t < a: return self.center_pose(t)
        if t < b: return self.travel(self.center_pose(a), self.mid_pose(b), (t - a) / (b - a))
        if t < self.OUT0: return self.mid_pose(t)
        if t < c: return self.travel(self.mid_pose(self.OUT0 - 1e-3), self.outro_pose(c), (t - self.OUT0) / 0.8)
        return self.outro_pose(t)

    def ray(self, img, t):
        p = dict(self.pose(t)); g = p.pop('ground'); p.setdefault('blink', blink_at(t))
        lift = max(g - p['gy'], 0.0); k = 1.0 / (1.0 + lift / 260.0); s = 0.8 + 0.2 * k
        self.bd.shadow(img, p['x'], g + 3, 0.95 * p['R'] * s, 0.17 * p['R'] * s, k)
        rayzie(img, p.pop('x'), p.pop('gy'), p.pop('R'), mouth=self.mo(t), **p)

    def draw(self, t):
        img = self.bd.draw(t)
        self.scene(img, t)
        self.texts(img, t)
        self.intro_texts(img, t); self.outro_draw(img, t)
        self.ray(img, t)
        return img

    def scene(self, img, t): pass
    def texts(self, img, t): pass

    # ---- sound
    def audio_open(self, A):
        s = self.s
        A(music(self.DUR, bpm=s.get('bpm', 96), seed=s.get('seed', s['id']), order=tuple(s.get('order', (0, 3, 2, 1))), density=s.get('density', 0.4)), 0, 0.42)
        A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45)

    def audio_close(self, A):
        o = self.OUT0
        A(whoosh(0.4, seed=3), o); A(tada(), o); A(sparkle(9, 8, 0.25), o + 0.1); A(sparkle(10, 6, 0.2), o + 1.0); A(whoosh(0.4, seed=70), o + 1.3); A(bell(midif(84), 1.2, 0.3, 3), o + 1.6)

    # ---- manifest
    def lines(self):
        """Entries for zuzu/voice/lines.json, one per cue."""
        out = []
        for i, (t, text) in enumerate(self.cues):
            e = {'file': f"zuzu-{self.s['id']:02d}-{i:02d}", 'text': text}
            if NAME in text: e['say'] = text.replace(NAME, PHON)
            if i in self.speed: e['speed'] = self.speed[i]
            out.append(e)
        return out

    def manifest(self):
        s = self.s
        cap = s.get('tiktok_caption', self.CAPTION); tags = s.get('hashtags', self.TAGS)
        return {
            'id': f"zuzu-{s['id']:02d}", 'video': f'zuzu/videos/{self.fname}',
            'link': 'see zuzu/links.json (checked by the link-check Action)', 'seconds': self.DUR, 'ages': s.get('ages', self.AGES),
            'status': 'Ready in reserve. Not scheduled or posted anywhere.',
            'audio': 'original music and sound effects made in code, plus an AI-generated narrator voice (Kokoro-82M, Apache-2.0 licence)',
            'tiktok': {'caption': f'{cap} {tags}', 'title': cap, 'isAiGenerated': True},
            'youtube_short': {'title': s.get('youtube_title', self.YT_TITLE), 'description': s.get('youtube_description', self.YT_DESC),
                              'categoryId': '27', 'madeForKids': True, 'isAiGenerated': True, 'privacy': 'public'},
            'voice_cues': [[t, x] for t, x in self.cues]}


# =====================================================================================================  quiz formats
class Quiz(Base):
    """Rounds on the ground: the pictures drop in first, then the question, a think pause with three dots, then the answer.
    Rayzie stands at the left, watches the pictures land, thinks with her hand on her chin, points while counting and cheers."""
    R0 = 2.6            # when round 1 starts (the stage builds while she hops away from the centre)

    def __init__(self, spec):
        super().__init__(spec)
        rs = spec['rounds']; assert 2 <= len(rs) <= 4, 'use 2 to 4 rounds'
        self.rounds = [self.make_round(i, r) for i, r in enumerate(rs)]
        t = self.R0; self.cues = []
        for r in self.rounds:
            r['t0'] = t; t += r['len']
            r.setdefault('think', r['q_t'] + 1.2); r.setdefault('ticks', [r['rev'] - 1.9, r['rev'] - 1.25, r['rev'] - 0.6])
            r.setdefault('watch', []); r.setdefault('count', []); r.setdefault('hops', [])
            for dt, text in r['cues']: self.cues.append((r['t0'] + dt, text))
        self.OUT0 = t; self.finish_setup()
        for r in self.rounds: self.keys(r)

    def sheet_times(self):
        r = self.rounds[0]; t0 = r['t0']; ts = [0.3, 2.0, t0 + 1.0, t0 + r['q_t'] + 0.5, t0 + r['rev'] - 0.5, t0 + r['rev'] + 0.9, t0 + r['cheer_t'] + 0.7]
        if len(self.rounds) > 1: ts.append(self.rounds[1]['t0'] + 1.2)
        return ts + [self.OUT0 + 1.5, self.DUR - 0.2]

    def cur(self, t):
        c = [r for r in self.rounds if t >= r['t0']]
        return c[-1] if c else self.rounds[0]

    # ---- Rayzie's script for a round
    def keys(self, r):
        t0 = r['t0']; q = t0 + r['q_t']; rev = t0 + r['rev']; ch = t0 + r['cheer_t']; cy = PRES[1] - FOOT * PRES[2]
        def vec(p):
            dx, dy = p[0] - PRES[0], p[1] - cy; n = max(math.hypot(dx, dy), 1.0); return (dx / n, dy / n)
        L = [(t0 - 9, (0.5, -0.4))] + [(t0 + a, vec(p)) for a, p in r['watch']]
        L += [(q + 0.15, (0.55, -0.85)), (rev - 0.3, (0.6, -0.5))] + [(t0 + a, vec(p)) for a, p in r['count']] + [(ch, (0.0, 0.0)), (ch + 1.4, (0.5, -0.4))]
        AR = [(t0 - 9, ARMS['rest'](1)), (q, ARMS['hi'](1)), (q + 1.0, ARMS['chin'](1)), (rev - 0.3, ARMS['rest'](1))]
        for a, p in r['count']:
            v = vec(p); AR.append((t0 + a - 0.05, point_arm(1, v[0], v[1] - 0.15)))
        AR += [(ch - 0.05, ARMS['up'](1)), (ch + 1.3, ARMS['rest'](1))]
        AL = [(t0 - 9, ARMS['rest'](-1)), (q + 0.6, ARMS['hip'](-1)), (rev - 0.3, ARMS['rest'](-1)), (ch - 0.05, ARMS['up'](-1)), (ch + 1.3, ARMS['rest'](-1))]
        RT = [(t0 - 9, 0.0), (q + 1.0, 5.0), (rev - 0.3, 3.0), (ch, 0.0)]
        r['k'] = dict(look=sorted(L, key=lambda k: k[0]), armR=sorted(AR, key=lambda k: k[0]), armL=sorted(AL, key=lambda k: k[0]), rot=sorted(RT, key=lambda k: k[0]))

    def ray(self, img, t):
        Base.ray(self, img, t)
        if self.s.get('name_tag', True) and self.R0 + 0.4 <= t < self.OUT0 - 0.1: name_tag(img, PRES[0], 1462, t, self.R0 + 0.4, 38, self.OUT0 - 0.1)

    def mid_pose(self, t):
        r = self.cur(t); K = r['k']; t0 = r['t0']; rt = t - t0
        look = trk(t, K['look'], 0.2); armR = trk(t, K['armR'], 0.28); armL = trk(t, K['armL'], 0.28); rot = trk(t, K['rot'], 0.45)
        cheer = r['cheer_t'] <= rt < r['cheer_t'] + 1.3
        dy, sq = 0.0, 1 + 0.015 * math.sin(t * 3.1)
        for a, h in r['hops']:
            if a - 0.12 <= rt <= a + 0.7: dy, sq = hop2(rt, a, h)
        return dict(x=PRES[0], gy=PRES[1] + dy, R=PRES[2], rot=rot + 1.2 * math.sin(t * 1.9), sq=sq, mood='cheer' if cheer else 'happy', look=look,
                    armL=armL, armR=armR, ground=PRES[1])

    # ---- the round on screen
    def scene(self, img, t):
        r = self.cur(t)
        if t >= r['t0']: self.board(img, t, r, t - r['t0'])

    def board(self, img, t, r, rt): raise NotImplementedError

    def texts(self, img, t):
        r = self.cur(t)
        if t < r['t0']: return
        t0 = r['t0']; rev = t0 + r['rev']; end = t0 + r['len'] - 0.05; q = t0 + r['q_t']
        txt2(img, r['q_top'], 88, 540, 270, t, q, rev - 0.05, sw=10, bob=2.5)
        for e in r.get('extra', []): txt2(img, e['text'], e.get('size', 88), 540, e.get('y', 270), t, t0 + e['t0'], t0 + e['t1'], **e.get('kw', {}))
        th = t0 + r['think']
        txt2(img, 'Think!', 100, BX, 1385, t, th, rev - 0.05, col=PUR, stroke=(70, 40, 140), sw=10, tilt=-5)
        if t0 + r['ticks'][0] - 0.3 <= t < rev:
            for k in range(3):
                dx = BX - 100 + 100 * k; circ(img, dx, 1262, 26, (232, 214, 196), 8)
                tk = t0 + r['ticks'][k]
                if t >= tk: circ(img, dx, 1262, 22 * clamp(spring(t - tk, 0.5, 22.0), 0, 1.3), ORG)
        txt2(img, r['top_ans'], r.get('top_size', 130), 540, 270, t, t0 + r.get('top_ans_t', r['rev']), end, z=0.4, w=16.0, tilt=-5, **GREEN_TXT)
        txt2(img, wrap(r['bot_ans'], 16), r.get('bot_size', 80), BX, 1385, t, t0 + r.get('bot_ans_t', r['rev'] + 0.2), end, sw=9, maxw=CAPW)

    # ---- sound
    def round_sfx(self, A, r, ri): pass

    def audio(self):
        m = Mix(self.DUR); A = m.add
        self.audio_open(A); A(whoosh(0.4, seed=2), self.INTRO_END - 0.5); A(thump(80, 0.16, 0.18), self.INTRO_END + 0.3)
        for ri, r in enumerate(self.rounds):
            t0 = r['t0']
            self.round_sfx(A, r, ri)
            for k, tt in enumerate(r['ticks']): A(tick(0.35), t0 + tt); A(blip(520 + 60 * k, 0.12, 0.12), t0 + tt)
            A(whoosh(0.35, 0.16, seed=50 + ri), t0 + r['rev'] - 0.05)
            A(tada(0.35), t0 + r['cheer_t']); A(sparkle(ri, 7, 0.22), t0 + r['cheer_t'] + 0.05)
            if ri < len(self.rounds) - 1: A(whoosh(0.4, 0.15, seed=60 + ri), t0 + r['len'] - 0.5)
        self.audio_close(A)
        return m.b


class Count(Quiz):
    FORMAT = 'count_it'; THEME = 'sky'
    TITLE = "Let's count\nwith Rayzie!"; INTRO_SAY = "Hi, I'm Rayzie! Let's count!"
    OUTRO_TOP = 'Great counting!'; OUTRO_BOT = 'Watch again and\ncount with me!'; OUTRO_SAY = 'Great counting! Watch again and count with me!'
    CAPTION = 'How many can you count? Count along with Rayzie! A counting game for ages 2 to 5.'
    YT_TITLE = 'Count With Rayzie | Counting Game for Kids'; YT_DESC = 'Look, think, and count along with Rayzie. A quick counting game for ages 2 to 5.'
    TAGS = '#counting #kidslearning #toddlers #preschool'
    PER = 0.7; R = 96

    def make_round(self, i, rs):
        rnd = random.Random(self.s['id'] * 100 + i)
        tgt, n = rs['target'], int(rs['n']); others = rs.get('others', []); no = int(rs.get('n_others', 0)) if others else 0
        assert 1 <= n <= 6 and n + no <= 9, f'round {i}: count up to 6 and at most 9 pictures in all'
        tn, tc = parse(tgt)
        for o in others: assert parse(o) != (tn, tc), f'round {i}: {o} looks like the target'
        ph = rs.get('noun') or noun(tn, True)
        if any(parse(o)[0] == tn for o in others) and ':' in tgt: ph = f'{tc} {ph}'
        N = n + no; rows = 1 if N <= 3 else 2; sc = 1.12 if N <= 3 else 1.0 if N <= 6 else 0.78
        feet = {1: [965], 2: [900, 1100] if N <= 6 else [885, 1065]}[rows]; depth = {1: [1.0], 2: [0.93, 1.0]}[rows]
        per_row = [N // rows + (1 if j < N % rows else 0) for j in range(rows)]; rnd.shuffle(per_row)
        specs = [tgt] * n + [others[k % len(others)] for k in range(no)]; rnd.shuffle(specs)
        items = []; idx = 0
        for j in range(rows):
            m = per_row[j]; sp = min(290.0, 840.0 / m)
            for c in range(m):
                x = 540 + (c - (m - 1) / 2) * sp + (28 if (j == 1 and rows == 2) else 0) * (-1 if m % 2 else 1) * 0 + rnd.uniform(-14, 14)
                items.append(dict(x=min(max(x, 170), 930), y=feet[j] + rnd.uniform(-8, 8), s=depth[j] * sc, spec=specs[idx], tg=specs[idx] == tgt, row=j)); idx += 1
        for k, it in enumerate(sorted([it for it in items if it['tg']], key=lambda it: (it['row'], it['x']))): it['k'] = k
        order = list(range(N)); rnd.shuffle(order)
        for rank, ix in enumerate(order): items[ix]['rank'] = rank; items[ix]['t_in'] = 0.25 + 0.13 * rank
        last = 0.25 + 0.13 * (N - 1) + FALL; q = last + 0.2; rev = q + 3.2; per = self.PER; done = rev + per * n + 0.1
        tg = sorted([it for it in items if it['tg']], key=lambda it: it['k'])
        cues = [(q + 0.05, f'How many {ph}? Think!')] + [(rev + per * k, NUMW[k + 1].capitalize() + '.') for k in range(n)] + [(done, f'{NUMW[n].capitalize()} {ph}!')]
        mid = lambda it: (it['x'], it['y'] - self.R * it['s'])
        return dict(items=items, n=n, q_t=q, rev=rev, done=done, len=done + 1.4, per=per, q_top=f'How many\n{ph}?', cues=cues,
                    extra=[dict(text='Count with me!', t0=rev, t1=done - 0.05, size=84)], top_ans=str(n), top_ans_t=done, top_size=210, bot_ans=f'{n} {ph}!', bot_ans_t=done + 0.2,
                    cheer_t=done, watch=[(it['t_in'] + FALL, mid(it)) for it in sorted(items, key=lambda it: it['t_in'])],
                    count=[(rev + per * k, mid(it)) for k, it in enumerate(tg)], hops=[(rev + per * k, 22) for k in range(n)] + [(done, 60)])

    def board(self, img, t, r, rt):
        R = self.R; ex0 = r['len'] - 0.5; live = []
        for it in r['items']:
            if rt < it['t_in']: continue
            dy, sq, since = drop(rt, it['t_in'], 300.0)
            e = clamp((rt - ex0 - 0.025 * it['rank']) / 0.3); sc_e = 1 - eic(e)
            if sc_e <= 0.01: continue
            hy, hsq, pulse, tk = 0.0, 1.0, 0.0, None
            if it['tg']:
                tk = r['rev'] + r['per'] * it['k']
                hy, hsq = hop2(rt, tk, 62); pulse = spring(rt - tk, 0.4, 20.0) if rt >= tk else 0.0
                if rt >= r['done'] - 0.1: hy, hsq = hop2(rt, r['done'], 40)
            live.append((it['y'], it, dy + hy, sq * hsq, since, sc_e, pulse, tk, e))
        live.sort(key=lambda a: a[0])
        for y, it, dh, sq, since, sc_e, pulse, tk, e in live:           # shadows first, so a picture never sits under another's shadow
            s = it['s'] * sc_e; k = sc_e / (1.0 + max(-dh, 0) / 240.0)
            self.bd.shadow(img, it['x'], y + 5, 70 * s * (0.7 + 0.3 * k), 15 * s * (0.7 + 0.3 * k), k * clamp((rt - it['t_in']) / 0.1))
        for y, it, dh, sq, since, sc_e, pulse, tk, e in live:
            s = it['s'] * sc_e * (1 + 0.10 * pulse); spr = icon_sprite(it['spec'], R)
            rot = 4.0 * math.exp(-since / 0.2) * math.sin(2 * math.pi * 3.2 * since) * (1 if it['rank'] % 2 else -1) if since is not None else 0.0
            yy = y + dh - 24 * eio(e)
            put_sprite(img, spr, it['x'], yy, s, 1 / math.sqrt(sq), sq, rot, clamp((rt - it['t_in']) / 0.1) * sc_e)
            if since is not None: puff(img, it['x'], y + 4, since, (255, 255, 255), 15 * it['s'], 58)
            if it['tg'] and rt >= tk:
                u = prog(rt, tk, 0.4); cx_, cy_ = it['x'], yy - R * s * 0.95
                ring(img, cx_, cy_, R * s * 1.3 * eoc(u), GOLD, 9, sc_e)
                bx, by = cx_ + 80 * s, cy_ - 82 * s; s2 = clamp(spring(rt - tk - 0.05, 0.5, 22.0), 0, 1.4) * sc_e
                if s2 > 0.02:
                    circ(img, bx, by, 42 * s2, NAVY); circ(img, bx, by, 36 * s2, GOLD)
                    pm = text_pm(str(it['k'] + 1), 54, col=WHITE, stroke=NAVY, sw=6); put(img, pm, pm.shape[1] / 2, pm.shape[0] / 2, bx, by, s2, s2, 0.0, 1.0)

    def round_sfx(self, A, r, ri):
        t0 = r['t0']
        for it in r['items']:
            for j, tt in enumerate(drop_hits(t0 + it['t_in'], 300.0)): A(plop(0.34 if j == 0 else 0.12), tt)
        for k in range(r['n']):
            tk = t0 + r['rev'] + r['per'] * k; A(tick(0.4), tk); A(blip(520 + 70 * k, 0.14, 0.16), tk)


class Silhouette(Quiz):
    FORMAT = 'silhouette'; THEME = 'berry'
    TITLE = 'Guess the\nshadow!'; INTRO_SAY = "Hi, I'm Rayzie! Guess the shadow!"
    OUTRO_TOP = 'Great guessing!'; OUTRO_BOT = 'Watch again and\nguess with me!'; OUTRO_SAY = 'Great guessing! Watch again and guess with me!'
    CAPTION = 'Can you guess the shadow? A fun guessing game with Rayzie for ages 2 to 5.'
    YT_TITLE = 'Guess the Shadow | Kids Guessing Game'; YT_DESC = 'Look at the shadow, think, then see what it is. A guessing game for ages 2 to 5.'
    TAGS = '#guessinggame #kidslearning #toddlers #preschool'
    PX, PY = 540, 1085          # the podium: middle of its top and its height from there

    def make_round(self, i, rs):
        spec = rs['icon']; n, _ = parse(spec); nm = rs.get('name', WORD[n]); q = 1.0; rev = q + 3.3
        return dict(spec=spec, q_t=q, rev=rev, len=rev + 2.2, q_top='What is\nthe shadow?', top_ans='Ta-da!', bot_ans=f"It's {article(nm)} {nm}!", cheer_t=rev,
                    cues=[(q + 0.05, 'What is the shadow? Think!'), (rev, f"Ta-da! It's {article(nm)} {nm}!")],
                    watch=[(0.9, (540, 800))], hops=[(rev, 70)])

    def podium(self, img, y_off, a=1.0):
        x, y = self.PX, self.PY + y_off
        self.bd.shadow(img, x, y + 112, 330, 40, 1.0)
        poly(img, [(x - 300, y), (x + 300, y), (x + 300, y + 86), (x - 300, y + 86)], (232, 220, 244)); ell(img, x, y + 86, 300, 60, 0, (232, 220, 244))
        ell(img, x, y + 92, 300, 60, 0, (206, 190, 226), -1, 0, 180)
        ell(img, x, y, 300, 62, 0, (255, 255, 255)); ell(img, x, y, 250, 50, 0, (250, 242, 252))

    def board(self, img, t, r, rt):
        if rt >= r['len'] - 0.05: return
        ex = eio(prog(rt, r['len'] - 0.5, 0.42)); rev = r['rev']
        self.podium(img, (1 - clamp(spring(rt, 0.6, 16.0), 0, 1.15)) * 360 + 900 * ex)
        if rt < 0.35: return
        dy, sq, since = drop(rt, 0.5, 420.0)
        y0 = self.PY + 900 * ex - 6; R = 215
        sil = sil_sprite(r['spec'], R, SIL); ic = icon_sprite(r['spec'], R)
        self.bd.shadow(img, self.PX, y0 + 4, 150 * (1 - 0.3 * clamp(-dy / 400)), 26, 0.8)
        if rt < rev:
            put_sprite(img, sil, self.PX, y0 + dy, 1 + 0.015 * math.sin(t * 4), 1 / math.sqrt(sq), sq, 0.0, clamp((rt - 0.5) / 0.1))
            if since is not None: puff(img, self.PX, y0 + 6, since, (255, 255, 255), 24, 110)
        else:
            u = rt - rev; hy, hsq = hop2(rt, rev, 36, 0.32, 0.0)
            a_ic = clamp(u / 0.18)
            if a_ic < 0.99: put_sprite(img, sil, self.PX, y0 + hy, 1.0, 1.0, 1.0, 0.0, 1 - a_ic)
            sc = 0.78 + 0.22 * clamp(spring(u, 0.42, 17.0), 0, 1.4)
            put_sprite(img, ic, self.PX, y0 + hy, sc, 1 / math.sqrt(hsq), hsq, 0.0, a_ic)
            ring(img, self.PX, y0 - R * 0.95, 300 * eoc(prog(u, 0, 0.55)), GOLD, 14, 1 - 0.5 * prog(u, 0.4, 1.0))
            burst(img, t, r['t0'] + rev, self.PX, y0 - R, 10, 330, 24)
            if u < 0.5: wash(img, 0.45 * (1 - u / 0.5))

    def round_sfx(self, A, r, ri):
        t0 = r['t0']; A(thump(70, 0.2, 0.25), t0 + 0.3)
        for j, tt in enumerate(drop_hits(t0 + 0.5, 420.0)): A(plop(0.4 if j == 0 else 0.14), tt)


class Pattern(Quiz):
    FORMAT = 'pattern'; THEME = 'mint'
    TITLE = 'Pattern time\nwith Rayzie!'; INTRO_SAY = "Hi, I'm Rayzie! It's pattern time!"
    OUTRO_TOP = 'Great patterns!'; OUTRO_BOT = 'Watch again and\nplay along!'; OUTRO_SAY = 'Great patterns! Watch again and play along!'
    CAPTION = 'What comes next? Spot the pattern with Rayzie! A pattern game for ages 3 to 6.'
    YT_TITLE = 'What Comes Next? | Pattern Game for Kids'; YT_DESC = 'Look at the pattern, think, and find what comes next. A pattern game for ages 3 to 6.'
    TAGS = '#patterns #kidslearning #preschool #kindergarten'
    HALF = 108; SLOTS = [(220 + 300 * c, (850, 1130)[r_]) for r_ in range(2) for c in range(3)]; HOP = 0.5

    def make_round(self, i, rs):
        seq, ans = rs['seq'], rs['ans']; assert len(seq) == 5, f'round {i}: show 5 pictures, the 6th is the answer'
        ph = phrase(ans); a = article(ph); t_in = [0.35 + 0.30 * k for k in range(5)]; last = t_in[-1] + self.HOP
        q = last + 0.25; rev = q + 3.0
        return dict(seq=seq, ans=ans, t_in=t_in, q_t=q, rev=rev, len=rev + 2.1, q_top='What comes\nnext?', top_ans='Yes!', bot_ans=f'{a.capitalize()} {ph}!', cheer_t=rev,
                    cues=[(0.35, 'Look at the pattern, friends!'), (q + 0.05, 'What comes next? Think!'), (rev, f'Yes! {a.capitalize()} {ph}!')],
                    watch=[(t_in[k] + self.HOP, (self.SLOTS[k][0], self.SLOTS[k][1] - self.HALF)) for k in range(5)], hops=[(rev, 70)])

    def board(self, img, t, r, rt):
        H_ = self.HALF; ex = r['len'] - 0.5; rev = r['rev']; live = []
        for k, (x, y) in enumerate(self.SLOTS):
            e = clamp((rt - ex - 0.03 * k) / 0.3); sc_e = 1 - eic(e)
            if sc_e <= 0.01: continue
            if k < 5:
                u = (rt - r['t_in'][k]) / self.HOP
                if u < 0: continue
                uu = clamp(u); px = lerp(-170, x, eoc(uu)); dy = -170 * 4 * uu * (1 - uu); since = (rt - r['t_in'][k] - self.HOP) if u >= 1 else None
                sq = 1 + 0.07 * math.sin(math.pi * uu) if since is None else 1 - 0.2 * math.exp(-since / 0.08) * math.cos(since * 22)
                live.append((y, k, px, dy, sq, since, sc_e, 'seq', r['seq'][k]))
            elif rt >= r['q_t']:
                live.append((y, k, x, 0.0, 1.0, None, sc_e, 'q', None))
        for y, k, px, dy, sq, since, sc_e, kind, spec in live:
            if kind == 'q' and rt >= rev: continue
            self.bd.shadow(img, px, y + 6, 116 * sc_e, 20 * sc_e, sc_e / (1 + max(-dy, 0) / 240.0))
        for y, k, px, dy, sq, since, sc_e, kind, spec in live:
            if kind == 'seq':
                put_sprite(img, block_sprite(spec, H_), px, y + dy - 24 * eio(1 - sc_e), sc_e, 1 / math.sqrt(sq), sq, 0.0, sc_e)
                if since is not None: puff(img, px, y + 4, since, (255, 255, 255), 14, 54)
            elif rt < rev:
                s2 = clamp(spring(rt - r['q_t'], 0.5, 18.0), 0, 1.3) * sc_e; bob = 5 * math.sin(t * 4)
                if s2 > 0.02:
                    pline(img, rr_pts(px - 112 * s2, y - 224 * s2 + bob, 224 * s2, 224 * s2, 29 * s2), GOLD, 8, True)
                    qmark(img, px, y - 112 + bob, s2 * (1 + 0.05 * math.sin(t * 5)), 170)
        if rt >= rev:
            x, y = self.SLOTS[5]; sc_e = 1 - eic(clamp((rt - ex - 0.18) / 0.3)); dy, sq, since = drop(rt, rev, 260.0)
            if sc_e > 0.01:
                self.bd.shadow(img, x, y + 6, 116, 20, 1 / (1 + max(-dy, 0) / 240.0) * sc_e)
                put_sprite(img, block_sprite(r['ans'], H_), x, y + dy, sc_e, 1 / math.sqrt(sq), sq, 0.0, clamp((rt - rev) / 0.1) * sc_e)
                if since is not None: puff(img, x, y + 4, since, (255, 255, 255), 14, 54)
                u = prog(rt, rev + 0.3, 0.5); ring(img, x, y - H_, 160 * eoc(u), GOLD, 12, (1 - 0.5 * u) * sc_e); burst(img, t, r['t0'] + rev + 0.3, x, y - H_, 8, 230, 22)

    def round_sfx(self, A, r, ri):
        t0 = r['t0']
        for k in range(5):
            A(whoosh(0.2, 0.12, seed=30 + k), t0 + r['t_in'][k]); A(plop(0.3), t0 + r['t_in'][k] + self.HOP)
        A(popfx(820, 0.4), t0 + r['q_t'])
        for j, tt in enumerate(drop_hits(t0 + r['rev'], 260.0)): A(plop(0.4 if j == 0 else 0.14), tt)


class Missing(Quiz):
    FORMAT = 'whats_missing'; THEME = 'cream'
    TITLE = 'Look closely\nwith Rayzie!'; INTRO_SAY = "Hi, I'm Rayzie! Let's look closely!"
    OUTRO_TOP = 'Super memory!'; OUTRO_BOT = 'Watch again and\nplay along!'; OUTRO_SAY = 'Super memory! Watch again and play along!'
    CAPTION = "What's missing? Look closely and remember! A memory game with Rayzie for ages 3 to 6."
    YT_TITLE = "What's Missing? | Memory Game for Kids"; YT_DESC = 'Look closely, remember, and find the one that went away. A memory game for ages 3 to 6.'
    TAGS = '#memorygame #kidslearning #preschool #kindergarten'
    LAYOUT = {3: [(230, 1000), (520, 1000), (810, 1000)], 4: [(330, 860), (710, 860), (330, 1090), (710, 1090)]}; R = 108

    def make_round(self, i, rs):
        items, m = rs['items'], int(rs['missing'])
        assert len(items) in (3, 4) and 0 <= m < len(items), f'round {i}: 3 or 4 pictures and a valid missing index'
        names = [parse(x)[0] for x in items]; assert len(set(names)) == len(names), f'round {i}: use different pictures, not the same one in two colours'
        nm = rs.get('name', WORD[names[m]]); N = len(items); pos = self.LAYOUT[N]
        t_in = [0.25 + 0.2 * k for k in range(N)]; look = t_in[-1] + FALL + 0.1; hide = look + 2.4; q = hide + 0.45; rev = q + 3.0
        return dict(items=items, miss=m, t_in=t_in, look=look, hide=hide, q_t=q, rev=rev, len=rev + 2.1, q_top='Which one\nis missing?', top_ans='Yes!', bot_ans=f'The {nm}!', cheer_t=rev,
                    extra=[dict(text='Look\ncarefully!', t0=look - 0.05, t1=hide - 0.05)],
                    cues=[(look, 'Look carefully!'), (q + 0.05, 'Which one is missing? Think!'), (rev, f'Yes! The {nm}!')],
                    watch=[(t_in[k] + FALL, (pos[k][0], pos[k][1] - self.R)) for k in range(N)] + [(look + 0.35 * k, (pos[k][0], pos[k][1] - self.R)) for k in range(N)],
                    hops=[(look + 0.35 * k, 20) for k in range(N)] + [(rev, 70)])

    def board(self, img, t, r, rt):
        R = self.R; pos = self.LAYOUT[len(r['items'])]; ex0 = r['len'] - 0.5; m = r['miss']; live = []
        for i, spec in enumerate(r['items']):
            if rt < r['t_in'][i]: continue
            dy, sq, since = drop(rt, r['t_in'][i], 300.0); hy, hsq = hop2(rt, r['look'] + 0.35 * i, 40) if rt < r['hide'] - 0.3 else (0.0, 1.0)
            e = clamp((rt - ex0 - 0.03 * i) / 0.3); sc_e = 1 - eic(e); alpha = clamp((rt - r['t_in'][i]) / 0.1) * sc_e; s = sc_e
            if i == m:
                if rt >= r['rev']:
                    dy, sq, since = drop(rt, r['rev'], 300.0); hy, hsq = 0.0, 1.0; alpha = clamp((rt - r['rev']) / 0.1) * sc_e
                elif rt >= r['hide']:
                    u = prog(rt, r['hide'], 0.4); hy, hsq = -150 * eoc(u), 1.0; s = sc_e * (1 - eic(u)); alpha = sc_e
            if s <= 0.01 or alpha <= 0.01: continue
            live.append((pos[i][1], i, spec, dy + hy, sq * hsq, since, s, alpha))
        for y, i, spec, dh, sq, since, s, alpha in live: self.bd.shadow(img, pos[i][0], y + 5, 78 * s, 15 * s, alpha / (1.0 + max(-dh, 0) / 240.0))
        if r['hide'] <= rt < r['rev']:                         # the empty spot: a ring on the ground and a floating question mark
            x, y = pos[m]; u = clamp(spring(rt - r['hide'] - 0.3, 0.5, 18.0), 0, 1.3) * (1 - eic(clamp((rt - ex0) / 0.3)))
            if u > 0.02:
                ell(img, x, y + 4, 92 * u, 20 * u, 0, (255, 255, 255)); ell(img, x, y + 4, 92 * u, 20 * u, 0, GOLD, 5)
                qmark(img, x, y - R * 1.05 + 6 * math.sin(t * 4), u * (1 + 0.05 * math.sin(t * 5)), 190)
        for y, i, spec, dh, sq, since, s, alpha in sorted(live, key=lambda a: a[0]):
            x = pos[i][0]; put_sprite(img, icon_sprite(spec, R), x, y + dh, s, 1 / math.sqrt(sq), sq, 0.0, alpha)
            if since is not None: puff(img, x, y + 4, since, (255, 255, 255), 15, 60)
            if i == m and rt >= r['rev']:
                u = prog(rt, r['rev'] + 0.25, 0.5); ring(img, x, y - R * 0.95, R * 1.5 * eoc(u), GOLD, 12, 1 - 0.5 * u); burst(img, t, r['t0'] + r['rev'] + 0.25, x, y - R, 8, 230, 22)
        if r['hide'] <= rt < r['hide'] + 0.5: burst(img, t, r['t0'] + r['hide'], pos[m][0], pos[m][1] - R, 8, 170, 18)

    def round_sfx(self, A, r, ri):
        t0 = r['t0']
        for i, tt in enumerate(r['t_in']):
            for j, h in enumerate(drop_hits(t0 + tt, 300.0)): A(plop(0.34 if j == 0 else 0.12), h)
        for k in range(len(r['items'])): A(blip(600 + 80 * k, 0.1, 0.14), t0 + r['look'] + 0.35 * k)
        A(whoosh(0.3, 0.2, seed=90 + ri), t0 + r['hide'] - 0.05); A(popfx(900, 0.4), t0 + r['hide'] + 0.1)
        for j, h in enumerate(drop_hits(t0 + r['rev'], 300.0)): A(plop(0.4 if j == 0 else 0.14), h)


# =====================================================================================================  solo formats
class Feelings(Base):
    FORMAT = 'feelings'; THEME = 'lilac'
    TITLE = 'How does\nRayzie feel?'; INTRO_SAY = "Hi, I'm Rayzie! Let's learn feelings!"
    OUTRO_TOP = 'Great job!'; OUTRO_BOT = 'Can you make\na happy face?'; OUTRO_SAY = 'Great job! Can you make a happy face?'
    CAPTION = 'How does Rayzie feel? Learn feeling words with Rayzie! For ages 2 to 5.'
    YT_TITLE = 'How Does Rayzie Feel? | Feelings for Kids'; YT_DESC = 'Look at Rayzie\'s face and learn feeling words: happy, excited, surprised and sleepy. For ages 2 to 5.'
    TAGS = '#feelings #kidslearning #toddlers #preschool'
    WORDS = {'happy': ('Happy', ((255, 150, 40), (150, 66, 8))), 'cheer': ('Excited', ((255, 92, 140), (150, 26, 70))),
             'wow': ('Surprised', ((60, 190, 170), (20, 100, 90))), 'sleepy': ('Sleepy', ((150, 120, 240), (70, 44, 150)))}
    LEN, REV, T0 = 5.2, 2.9, 2.7; GY, RR = 1190, 262

    def __init__(self, spec):
        super().__init__(spec)
        self.moods = [r['mood'] for r in spec['rounds']]; assert 2 <= len(self.moods) <= 4 and all(m in self.WORDS for m in self.moods)
        self.cues = []
        for i, m in enumerate(self.moods):
            t0 = self.T0 + i * self.LEN; w = self.WORDS[m][0]
            self.cues += [(t0 + 0.2, 'How does Rayzie feel?' if i == 0 else 'And now? How does Rayzie feel?'), (t0 + self.REV, f'{w}! Rayzie feels {w.lower()}!')]
        self.OUT0 = self.T0 + self.LEN * len(self.moods); self.finish_setup()
        self.confs = [Confetti(40, seed=20 + i, t0=self.T0 + i * self.LEN + self.REV) for i in range(len(self.moods))]

    def sheet_times(self):
        ts = [0.3, 2.0]
        for i in range(len(self.moods)): ts += [self.T0 + i * self.LEN + 2.0, self.T0 + i * self.LEN + 3.9]
        return ts + [self.OUT0 + 1.5, self.DUR - 0.2]

    def idx(self, t): return min(max(int((t - self.T0) // self.LEN), 0), len(self.moods) - 1)

    def mid_pose(self, t):
        i = self.idx(t); m = self.moods[i]; t0 = self.T0 + i * self.LEN; rev = t0 + self.REV; u = t - rev
        p = dict(x=540, gy=self.GY, R=self.RR, rot=1.2 * math.sin(t * 1.9), sq=1 + 0.015 * math.sin(t * 3.1), mood='happy', look=(0.5, -0.9), armL=ARMS['hip'](-1), armR=ARMS['chin'](1), ground=self.GY)
        if u < 0:
            p['rot'] = 6 * eio(prog(t, t0 + 0.4, 0.5)); return p
        dy, sq = hop2(t, rev, 46, 0.34, 0.0); p.update(mood=m, look=(0, 0), sq=sq if u < 0.6 else p['sq'], gy=self.GY + dy, rot=0.0)
        if m == 'happy': p.update(armL=ARMS['out'](-1), armR=(0.96 + 0.06 * math.cos(t * 9), -0.55 - 0.18 * math.sin(t * 9)), rot=3 * math.sin(u * 3))
        elif m == 'cheer':
            j = abs(math.sin(u * math.pi * 1.6)) if u < 1.8 else 0.0; p.update(gy=self.GY - 70 * j, armL=(-0.84, -1.04 + 0.10 * math.sin(t * 8)), armR=(0.84, -1.04 + 0.10 * math.sin(t * 8 + 1.6)), sq=1 + 0.07 * (j - 0.4))
        elif m == 'wow': p.update(armL=ARMS['wide'](-1), armR=ARMS['wide'](1), sq=1 + 0.10 * math.exp(-u / 0.5) + 0.02, look=(0, -0.2))
        else: p.update(armL=ARMS['down'](-1), armR=ARMS['down'](1), rot=4 * math.sin(t * 1.6), blink=0.55 + 0.25 * math.sin(t * 1.5), sq=1 + 0.02 * math.sin(t * 1.6))
        return p

    def texts(self, img, t):
        if not (self.T0 <= t < self.OUT0): return
        i = self.idx(t); m = self.moods[i]; t0 = self.T0 + i * self.LEN; rev = t0 + self.REV; end = t0 + self.LEN - 0.05; word, (c1, c2) = self.WORDS[m]
        txt2(img, 'How does\nRayzie feel?', 88, 540, 270, t, t0, rev - 0.05, sw=10, bob=2.5)
        if t < rev - 0.1:
            for q in range(3):
                dx = 440 + 100 * q; circ(img, dx, 1262, 26, (232, 214, 196), 8)
                tk = rev - 1.9 + 0.65 * q
                if t >= tk: circ(img, dx, 1262, 22 * clamp(spring(t - tk, 0.5, 22.0), 0, 1.3), ORG)
            txt2(img, 'Think!', 100, 540, 1385, t, rev - 2.3, rev - 0.1, col=PUR, stroke=(70, 40, 140), sw=10, tilt=-5)
        txt2(img, word + '!', 140, 540, 270, t, rev, end, z=0.4, w=16.0, tilt=-5, col=c1, stroke=c2, sw=14)
        txt2(img, f'Rayzie feels\n{word.lower()}!', 72, 540, 1385, t, rev + 0.2, end, sw=9)

    def scene(self, img, t):
        if not (self.T0 <= t < self.OUT0): return
        i = self.idx(t); m = self.moods[i]; t0 = self.T0 + i * self.LEN; rev = t0 + self.REV; end = t0 + self.LEN
        tr = t - rev; x, y, R = 540, 930, self.RR
        if tr < 0 or t >= end: return
        if m == 'happy':
            for k in range(5):
                u = (tr * 0.45 + k * 0.2) % 1.0; icon(img, 'heart:pink', x + (k - 2) * 135 + 18 * math.sin(tr * 3 + k), y - R * 0.9 - 250 * u, 36 * math.sin(math.pi * u) + 1)
        elif m == 'cheer': self.confs[i].draw(img, t); burst(img, t, rev, x, y, 10, 380, 24)
        elif m == 'wow':
            for k, (dx, dy) in enumerate(((-330, -230), (330, -250), (-380, 60), (380, 80))):
                txt2(img, '!', 150, x + dx, y + dy + 8 * math.sin(tr * 8 + k), t, rev + 0.08 * k, end, col=GOLD, stroke=(196, 132, 20), sw=10)
            burst(img, t, rev, x, y, 8, 330, 22)
        else:
            for k in range(3):
                u = (tr * 0.4 + k * 0.33) % 1.0
                txt2(img, 'Z', 70 + 36 * k, x + 270 + 26 * k + 14 * math.sin(tr * 2 + k), y - 120 - 360 * u, t, rev + 0.1 * k, end, col=(255, 255, 255), stroke=(70, 44, 150), sw=8)

    def audio(self):
        m = Mix(self.DUR); A = m.add; self.audio_open(A); A(whoosh(0.4, seed=2), self.INTRO_END - 0.5)
        for i, mood in enumerate(self.moods):
            t0 = self.T0 + i * self.LEN; rev = t0 + self.REV
            A(popfx(700, 0.4), t0 + 0.05)
            for k in range(3): A(tick(0.35), rev - 1.9 + 0.65 * k); A(blip(520 + 60 * k, 0.12, 0.12), rev - 1.9 + 0.65 * k)
            A(whoosh(0.4, 0.2, seed=50 + i), rev - 0.1)
            if mood == 'cheer': A(tada(0.4), rev)
            elif mood == 'wow': A(boing(0.35), rev); A(sparkle(i, 7, 0.22), rev + 0.05)
            elif mood == 'sleepy': A(bell(midif(72), 1.6, 0.3, 2.5), rev); A(padn(midif(60), 2.0, 0.08), rev)
            else: A(sparkle(i, 9, 0.24), rev); A(bell(midif(88), 1.0, 0.3, 3.5), rev)
            if i < len(self.moods) - 1: A(whoosh(0.4, 0.15, seed=60 + i), t0 + self.LEN - 0.4)
        self.audio_close(A)
        return m.b


def _up(sg, a): return lerpv(ARMS['rest'](sg), ARMS['up'](sg), a)

MOVES = {   # name: how Rayzie moves; tt is seconds into the move, B the length of a beat. Gives her place, size and arms
    'jump': lambda tt, B: (lambda a: dict(y=-170 * a, sq=1 - 0.14 * max(0.0, 1 - 6 * abs(math.sin(math.pi * tt / B))) + 0.08 * a, armL=_up(-1, a), armR=_up(1, a)))(abs(math.sin(math.pi * tt / B))),
    'wiggle': lambda tt, B: (lambda s: dict(x=34 * s, y=-18 * abs(s), rot=15 * s, sq=1 + 0.08 * math.sin(4 * math.pi * tt / B),
                                            armL=lerpv(ARMS['rest'](-1), ARMS['hi'](-1), 0.5 - 0.5 * s), armR=lerpv(ARMS['rest'](1), ARMS['hi'](1), 0.5 + 0.5 * s)))(math.sin(2 * math.pi * tt / B)),
    'spin': lambda tt, B: dict(rot=360.0 * eio(clamp(tt / (4 * B))) if tt < 4 * B else 360.0 + 360.0 * eio(clamp((tt - 4 * B) / (4 * B))), y=-60 - 40 * math.sin(math.pi * tt / (2 * B)) ** 2, pv=1.0, armL=ARMS['out'](-1), armR=ARMS['out'](1)),
    'wave': lambda tt, B: dict(x=80 * math.sin(2 * math.pi * tt / (4 * B)), rot=8 * math.sin(2 * math.pi * tt / (2 * B)), y=-12 * abs(math.sin(2 * math.pi * tt / B)),
                               armR=(0.96 + 0.06 * math.cos(tt * 10), -0.55 - 0.2 * math.sin(tt * 10))),
    'sway': lambda tt, B: (lambda s: dict(x=150 * s, rot=12 * s, y=-14 * abs(math.sin(2 * math.pi * tt / (2 * B))), armL=lerpv(ARMS['rest'](-1), ARMS['hi'](-1), 0.5 + 0.5 * s), armR=lerpv(ARMS['rest'](1), ARMS['hi'](1), 0.5 - 0.5 * s)))(math.sin(2 * math.pi * tt / (4 * B))),
    'stomp': lambda tt, B: (lambda f: dict(y=-90 * max(0.0, math.sin(math.pi * f / 0.5)) if f < 0.5 else 0.0, sq=1.05 - 0.22 * max(0.0, 1 - abs(f - 0.55) / 0.12),
                                           armL=lerpv(ARMS['down'](-1), ARMS['out'](-1), 0.5 + 0.5 * math.sin(2 * math.pi * f)), armR=lerpv(ARMS['down'](1), ARMS['out'](1), 0.5 + 0.5 * math.sin(2 * math.pi * f))))((tt / B) % 1),
    'grow': lambda tt, B: dict(Rk=1 + 0.24 * math.sin(2 * math.pi * tt / (4 * B)), sq=1 + 0.06 * math.sin(2 * math.pi * tt / (2 * B)), armL=ARMS['up'](-1), armR=ARMS['up'](1)),
}
MOVE_SFX = {'jump': 'thump', 'stomp': 'thump', 'wiggle': 'tick', 'spin': 'whoosh', 'wave': 'blip', 'sway': 'bell', 'grow': 'boing'}


class Move(Base):
    FORMAT = 'move_along'; THEME = 'sun'
    TITLE = 'Follow\nRayzie!'; SUB = 'Clear a safe space first!'; INTRO_SAY = "Hi, I'm Rayzie! Move along with me!"
    OUTRO_TOP = 'Great moves!'; OUTRO_BOT = 'Play it again\nwith your family!'; OUTRO_SAY = 'Great moves! Play it again with your family!'
    CAPTION = 'Move along with Rayzie! A fun movement game for ages 2 to 5.'
    YT_TITLE = 'Follow Rayzie | Move Along for Kids'; YT_DESC = 'Jump, wiggle and spin along with Rayzie. A movement game for ages 2 to 5. Clear a safe space first.'
    TAGS = '#kidsdance #movementbreak #toddlers #preschool'
    BX, GY = 540, 1190; T0 = 3.0

    def __init__(self, spec):
        super().__init__(spec)
        self.moves = spec['moves']; assert 2 <= len(self.moves) <= 5 and all(m['move'] in MOVES for m in self.moves), f'moves must be from {sorted(MOVES)}'
        self.bpm = spec.get('bpm', 112); self.B = 60.0 / self.bpm; self.L = 8 * self.B; self.seg = self.L + 0.5
        self.themes = spec.get('themes', ['berry', 'mint', 'sun', 'sky', 'lilac'])
        self.cues = []
        for i, mv in enumerate(self.moves):
            t0 = self.T0 + i * self.seg; self.cues.append((t0 + 0.1, mv['say']))
            if mv.get('say2'): self.cues.append((t0 + self.L / 2 + 0.2, mv['say2']))
        self.OUT0 = self.T0 + self.seg * len(self.moves); self.finish_setup()
        self.bd0 = self.bd; self.bds = [Backdrop(self.themes[i % len(self.themes)], spec['id'] + i, self.DUR) for i in range(len(self.moves))]

    def sheet_times(self):
        return [0.3, 2.0] + [self.T0 + i * self.seg + d for i in range(len(self.moves)) for d in (1.2, 3.0)][:8] + [self.OUT0 + 1.5]

    def idx(self, t): return min(max(int((t - self.T0) // self.seg), 0), len(self.moves) - 1)

    def draw(self, t):
        live = self.T0 - 0.2 <= t < self.OUT0; i = self.idx(t) if live else 0
        bd = self.bds[i] if live else self.bd0; img = bd.draw(t); self.bd = bd
        if live:
            t0 = self.T0 + i * self.seg
            if t < t0 + 0.35: prev = self.bds[i - 1] if i > 0 else self.bd0; k = (t - t0) / 0.35; img = cv2.addWeighted(prev.draw(t), 1 - k, img, k, 0)
        elif self.OUT0 <= t < self.OUT0 + 0.35:
            k = (t - self.OUT0) / 0.35; img = cv2.addWeighted(self.bds[-1].draw(t), 1 - k, img, k, 0)
        self.scene(img, t); self.texts(img, t); self.intro_texts(img, t); self.outro_draw(img, t); self.ray(img, t)
        return img

    def mid_pose(self, t):
        i = self.idx(t); mv = self.moves[i]; t0 = self.T0 + i * self.seg; tt = t - t0
        d = MOVES[mv['move']](min(max(tt, 0.0), self.L), self.B) if 0 <= tt < self.L else {}
        p = dict(x=self.BX + d.get('x', 0.0), gy=self.GY + d.get('y', 0.0), R=250 * d.get('Rk', 1.0), rot=d.get('rot', 0.0), sq=d.get('sq', 1.0) + 0.015 * math.sin(t * 3), mood='cheer', look=(0, 0),
                 armL=d.get('armL', ARMS['rest'](-1)), armR=d.get('armR', ARMS['rest'](1)), ground=self.GY, pv=d.get('pv', 0.0))
        if tt < 0.0: p.update(armR=(0.96 + 0.05 * math.cos(t * 9), -0.50 - 0.18 * math.sin(t * 9)))
        return p

    def scene(self, img, t):
        if not (self.T0 - 0.2 <= t < self.OUT0): return
        i = self.idx(t); twinkle(img, t, 30 + i, 6, rmin=8, rmax=16, y0=380, y1=640)
        ell(img, 540, self.GY + 8, 400, 62, 0, (255, 255, 255)); ell(img, 540, self.GY + 8, 330, 48, 0, (255, 240, 250))

    def texts(self, img, t):
        if not (self.T0 <= t < self.OUT0): return
        i = self.idx(t); mv = self.moves[i]; t0 = self.T0 + i * self.seg; tt = t - t0; e = t0 + self.seg - 0.1
        txt2(img, mv['word'], 150, 540, 275, t, t0, e, col=(255, 255, 255), stroke=(150, 40, 120), sw=14, tilt=-5)
        txt2(img, wrap(mv['say']), 66, 540, 1420, t, t0 + 0.3, e, sw=9)
        beat = int(tt / self.B) % 4 if tt < self.L else -1
        for q in range(4):
            circ(img, 390 + 100 * q, 1315, 22, (232, 214, 196), 7)
            if q == beat: circ(img, 390 + 100 * q, 1315, 22 * (1 + 0.25 * (1 - (tt / self.B) % 1)), ORG)

    def audio(self):
        m = Mix(self.DUR); A = m.add; B = self.B
        A(music(self.DUR, bpm=self.bpm, seed=self.s.get('seed', self.s['id']), order=tuple(self.s.get('order', (0, 1, 2, 3))), density=self.s.get('density', 0.7)), 0, 0.5)
        A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45); A(whoosh(0.4, seed=2), self.INTRO_END - 0.5)
        for i, mv in enumerate(self.moves):
            t0 = self.T0 + i * self.seg; kind = MOVE_SFX[mv['move']]
            for b in range(8):
                tb = t0 + b * B
                if kind == 'thump': A(thump(88, 0.14, 0.22), tb)
                elif kind == 'tick': A(tick(0.3), tb); A(tick(0.2), tb + B / 2)
                elif kind == 'whoosh' and b % 2 == 0: A(whoosh(0.5, 0.18, seed=80 + i + b), tb)
                elif kind == 'blip': A(blip(700 + 90 * (b % 4), 0.12, 0.16), tb)
                elif kind == 'bell' and b % 2 == 0: A(bell(midif(72 + 3 * (b % 4)), 0.9, 0.2, 4), tb)
                elif kind == 'boing' and b % 4 == 0: A(boing(0.3), tb)
            A(sparkle(i, 6, 0.2), t0 + 0.05)
            if i < len(self.moves) - 1: A(whoosh(0.4, 0.18, seed=100 + i), t0 + self.seg - 0.4)
        self.audio_close(A)
        return m.b


class Breathe(Base):
    FORMAT = 'breathe'; THEME = 'night'
    TITLE = 'Breathe with\nRayzie'; INTRO_SAY = "Hi, I'm Rayzie. Let's take slow breaths."
    OUTRO_TOP = 'Nice and calm!'; OUTRO_BOT = 'Breathe again\nwith a grown-up!'; OUTRO_SAY = 'Nice and calm. Good job!'
    CAPTION = 'A calm breathing break with Rayzie. Breathe in, breathe out, with a grown-up. For ages 2 to 6.'
    YT_TITLE = 'Breathe With Rayzie | Calm Breathing for Kids'; YT_DESC = 'Take slow breaths with Rayzie: breathe in, breathe out. A calm moment for little ones, best with a grown-up. For ages 2 to 6.'
    TAGS = '#calmdown #breathing #bedtime #kidsmindfulness'
    PH = 3.6; T0 = 3.4; CONFETTI = False; GY = 1130

    def __init__(self, spec):
        super().__init__(spec)
        self.cyc = int(spec.get('cycles', 3)); assert 2 <= self.cyc <= 4
        self.cues = []; self.speed = {}
        for c in range(self.cyc):
            a = self.T0 + c * 2 * self.PH
            self.cues += [(a + 0.15, 'Breathe in.' if c == 0 else 'And breathe in.'), (a + self.PH + 0.15, 'And breathe out.' if c == 0 else 'And out.')]
        self.OUT0 = self.T0 + 2 * self.PH * self.cyc; self.finish_setup()
        for i, (t, x) in enumerate(self.cues):
            if x in ('Breathe in.', 'And breathe in.', 'And breathe out.', 'And out.'): self.speed[i] = 0.78

    def center_pose(self, t):
        p = Base.center_pose(self, t); w = t * 4; p.update(mood='happy', armR=(0.96 + 0.04 * math.cos(w), -0.45 - 0.10 * math.sin(w)), rot=1.5 * math.sin(t * 1.3)); return p

    def outro_pose(self, t):
        w = t * 1.6; return dict(x=CENTER[0], gy=CENTER[1], R=CENTER[2], rot=2 * math.sin(w), sq=1 + 0.012 * math.sin(w * 2), mood='happy', look=(0, 0), ground=CENTER[1],
                                 armL=lerpv(ARMS['out'](-1), ARMS['wide'](-1), 0.5 + 0.5 * math.sin(w)), armR=lerpv(ARMS['out'](1), ARMS['wide'](1), 0.5 + 0.5 * math.sin(w)))

    def sheet_times(self):
        return [0.3, 2.0, self.T0 + 1.6, self.T0 + self.PH - 0.1, self.T0 + self.PH + 1.8, self.T0 + 2 * self.PH - 0.1, self.OUT0 + 1.5, self.DUR - 0.2]

    def level(self, t):
        """0 = lungs empty, 1 = full."""
        if t < self.T0 or t >= self.OUT0: return 0.0
        u = ((t - self.T0) % (2 * self.PH)) / self.PH
        return 0.5 - 0.5 * math.cos(math.pi * u) if u < 1 else 0.5 + 0.5 * math.cos(math.pi * (u - 1))

    def mid_pose(self, t):
        e = self.level(t); tt = max(t, self.T0)
        return dict(x=540, gy=self.GY, R=215 + 50 * e, rot=2 * math.sin(t * 0.8), sq=1.0, mood='sleepy', look=(0, 0), ground=self.GY,
                    armL=lerpv(ARMS['hip'](-1), ARMS['wide'](-1), e), armR=lerpv(ARMS['hip'](1), ARMS['wide'](1), e))

    def scene(self, img, t):
        if self.T0 - 0.7 <= t < self.OUT0:
            e = self.level(t); r = 190 + 200 * e; k = eio(prog(t, self.T0 - 0.7, 0.7))
            for f, al, col in ((1.0, 0.16, (190, 200, 255)), (0.82, 0.2, (214, 220, 255)), (0.62, 0.26, (240, 242, 255))): soft_circle(img, 540, 900, r * f * k, col, al)
        elif t >= self.OUT0: soft_circle(img, 540, 1040, 330, (240, 242, 255), 0.25)

    def texts(self, img, t):
        if not (self.T0 <= t < self.OUT0): return
        ph = int((t - self.T0) // self.PH); inhale = ph % 2 == 0; a0 = self.T0 + ph * self.PH; u = (t - a0) / self.PH
        word, col = ('Breathe in...', (255, 255, 255)) if inhale else ('Breathe out...', (226, 214, 255))
        txt2(img, word, 100, 540, 270, t, a0, a0 + self.PH - 0.05, col=col, stroke=(60, 70, 170), sw=12)
        for q in range(3):
            full = (u * 3 > q + 0.15) if inhale else ((1 - u) * 3 > q + 0.15)
            circ(img, 440 + 100 * q, 1315, 26, (150, 160, 230), 8)
            if full: circ(img, 440 + 100 * q, 1315, 21, (255, 214, 120))
        txt2(img, 'Slowly...', 66, 540, 1420, t, a0 + 0.2, a0 + self.PH - 0.05, col=(255, 255, 255), stroke=(60, 70, 170), sw=8)

    def audio_close(self, A):
        o = self.OUT0; A(bell(midif(84), 1.6, 0.25, 2.5), o); A(sparkle(9, 6, 0.14), o + 0.1); A(padn(midif(60), 3.0, 0.08), o); A(bell(midif(79), 1.4, 0.18, 3), o + 1.4)

    def audio(self):
        m = Mix(self.DUR); A = m.add
        A(music(self.DUR, bpm=60, seed=self.s.get('seed', self.s['id']), order=tuple(self.s.get('order', (0, 2, 3, 1))), density=0.22), 0, 0.36)
        A(whoosh(0.6, 0.12, seed=1), 0.1); A(bell(midif(84), 1.4, 0.28, 3.0), 0.45)
        for ph in range(2 * self.cyc):
            a0 = self.T0 + ph * self.PH
            for n in ((60, 64, 67, 72) if ph % 2 == 0 else (55, 60, 64)): A(padn(midif(n), self.PH, 0.07 if ph % 2 == 0 else 0.05), a0)
            if ph % 2 == 0: A(bell(midif(79), 1.5, 0.16, 3.0), a0 + 0.05)
        self.audio_close(A)
        return m.b


FORMATS = {c.FORMAT: c for c in (Count, Silhouette, Pattern, Missing, Feelings, Move, Breathe)}


def load(spec):
    f = spec.get('format'); assert f in FORMATS, f'unknown format {f!r}; use one of {sorted(FORMATS)}'
    for k in ('id', 'slug'): assert k in spec, f'spec needs "{k}"'
    return FORMATS[f](spec)
