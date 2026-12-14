"""Episode engine for the Rayzie shorts.

A short is a small JSON spec (zuzu/specs/NN-slug.json). This file turns a spec into frames, music, narration cues and a post
manifest. Formats: count_it, silhouette, pattern, whats_missing, feelings, move_along, breathe. The spec fields are listed in zuzu/WEEKLY.md.
Run it through episode.py, not directly.
"""
import os, sys, json, random, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from icons import *

CENTER = (540, 1050, 250)      # where Rayzie stands in the first and the last frame, so the video loops
HOME = (150, 1195, 95)         # where she waits while a quiz is on the board
GREEN_TXT = dict(col=GRN, stroke=(24, 100, 56), sw=12)
NUMW = ['zero', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten']
SIL = (40, 56, 108)
PHON = '[Rayzie](/ɹˈAzi/)'   # how Kokoro should say the name

THEMES = {
    'cream': dict(top=(255, 232, 204), bot=(255, 248, 238), blobs=[(255, 220, 190), (255, 238, 196), (255, 214, 214), (228, 236, 255)], hills=((255, 252, 244), (252, 244, 232))),
    'mint': dict(top=(204, 243, 230), bot=(240, 255, 250), blobs=[(188, 234, 220), (214, 244, 196), (255, 240, 200), (200, 226, 250)], hills=((248, 255, 252), (234, 250, 243))),
    'sky': dict(top=(184, 220, 255), bot=(236, 246, 255), blobs=[(212, 230, 255), (255, 255, 255), (255, 236, 214), (226, 214, 255)], hills=((250, 252, 255), (238, 246, 255))),
    'berry': dict(top=(255, 212, 230), bot=(255, 240, 246), blobs=[(255, 198, 220), (244, 214, 255), (255, 228, 200), (210, 232, 255)], hills=((255, 248, 251), (252, 236, 245))),
    'lilac': dict(top=(222, 212, 255), bot=(246, 242, 255), blobs=[(208, 196, 250), (255, 214, 236), (200, 226, 255), (255, 240, 200)], hills=((250, 248, 255), (240, 236, 255))),
    'sun': dict(top=(255, 234, 168), bot=(255, 250, 226), blobs=[(255, 222, 150), (255, 206, 190), (214, 240, 200), (255, 240, 214)], hills=((255, 252, 238), (255, 246, 222))),
    'night': dict(top=(32, 40, 96), bot=(76, 82, 156), blobs=[], hills=((92, 100, 176), (74, 82, 152)), stars=True),
}


def make_bg(theme, seed):
    assert theme in THEMES, f'unknown theme {theme!r}; use one of {sorted(THEMES)}'
    th = THEMES[theme]; bg = vgrad(th['top'], th['bot']); rnd = random.Random(seed)
    if th.get('stars'):
        for _ in range(70): circ(bg, rnd.uniform(20, W - 20), rnd.uniform(40, 1500), rnd.uniform(1.5, 4), (230, 236, 255))
        col = tuple(int(th['top'][i] + (th['bot'][i] - th['top'][i]) * 150 / H) for i in range(3))
        moon(bg, 925, 150, 68, (255, 244, 205), col)
    else:
        for _ in range(26): circ(bg, rnd.uniform(40, 1040), rnd.uniform(60, 1500), rnd.uniform(10, 26), rnd.choice(th['blobs']))
    hills(bg, *th['hills'])
    return bg


def wrap(s, n=23):
    """Break a long caption into two lines near its middle, preferring the end of a sentence."""
    if '\n' in s or len(s) <= n: return s
    sp = [i for i, c in enumerate(s) if c == ' ']
    if not sp: return s
    mid = len(s) / 2; i = min(sp, key=lambda i: abs(i - mid) - (6 if s[i - 1] in '.!?' else 0))
    return s[:i] + '\n' + s[i + 1:]


def wash(img, a, col=255):
    if a > 0.01: img[:] = (img.astype(np.float32) * (1 - a) + col * a).astype(np.uint8)


def card(img, x, y, half, col=(255, 255, 255)):
    """A soft white square with a little shadow, like the paper circle in the craft videos."""
    poly(img, rr_pts(x - half + 8, y - half + 14, 2 * half, 2 * half, half * .26), (170, 196, 232))
    poly(img, rr_pts(x - half, y - half, 2 * half, 2 * half, half * .26), col)


def shadow(img, x, y, rx, ry, a=0.16):
    x0, x1, y0, y1 = max(0, int(x - rx - 4)), min(W, int(x + rx + 4)), max(0, int(y - ry - 4)), min(H, int(y + ry + 4))
    if x1 <= x0 or y1 <= y0: return
    roi = img[y0:y1, x0:x1]; m = np.zeros(roi.shape[:2], np.uint8)
    cv2.ellipse(m, (int(x - x0), int(y - y0)), (int(rx), int(ry)), 0, 0, 360, 255, -1, cv2.LINE_AA)
    mm = (m.astype(np.float32) / 255.0 * a)[..., None]
    roi[:] = (roi.astype(np.float32) * (1 - mm)).astype(np.uint8)


def soft_circle(img, x, y, r, col, a):
    x0, x1, y0, y1 = max(0, int(x - r - 2)), min(W, int(x + r + 2)), max(0, int(y - r - 2)), min(H, int(y + r + 2))
    if x1 <= x0 or y1 <= y0 or a <= 0: return
    roi = img[y0:y1, x0:x1]; ov = roi.copy()
    cv2.circle(ov, (int(x - x0), int(y - y0)), int(r), col, -1, cv2.LINE_AA)
    cv2.addWeighted(ov, a, roi, 1 - a, 0, roi)


def qmark(img, x, y, s=1.0, size=170):
    blit(img, text_rgba('?', size, col=GOLD, stroke=(196, 132, 20), sw=10), x, y, s, 1.0)


def seg(dur, **kw):
    m = music(dur, **kw)[:int(dur * SR)].copy(); n = int(0.06 * SR); m[-n:] *= np.linspace(1, 0, n); return m


class Base:
    """What every format shares: the background, the first and last seconds, Rayzie's way back to her opening pose, and the cue list."""
    FORMAT = ''; THEME = 'cream'
    TITLE = 'Play with\nRayzie!'; SUB = None
    INTRO_SAY = "Let's play with Rayzie!"
    OUTRO_TOP = 'Great job!'; OUTRO_BOT = 'Watch again\nand play along!'; OUTRO_SAY = 'Great job! Watch again and play along!'
    AGES = '2-5'; CONFETTI = True
    CAPTION = 'A quick game with Rayzie for little ones.'; YT_TITLE = 'Play With Rayzie | Kids Short'; YT_DESC = 'A quick game with Rayzie for little ones.'
    TAGS = '#kidslearning #toddlers #preschool'

    def __init__(self, spec):
        self.s = spec
        self.bg = make_bg(spec.get('theme', self.THEME), spec['id'])
        self.title = spec.get('title', self.TITLE); self.sub = spec.get('sub', self.SUB)
        self.intro_say = spec.get('intro_say', self.INTRO_SAY)
        self.outro = (spec.get('outro_top', self.OUTRO_TOP), spec.get('outro_bot', self.OUTRO_BOT))
        self.outro_say = spec.get('outro_say', self.OUTRO_SAY)
        self.speed = {}            # cue index -> narration speed, when a line should be slower than usual
        self.conf = None
        self.fname = f"zuzu-{spec['id']:02d}-{spec['slug']}.mp4"

    def finish_setup(self):
        """Call at the end of a subclass __init__ once OUT0 and the cue list are known."""
        self.DUR = round(self.OUT0 + 3.4, 1)
        self.conf = Confetti(70, seed=7, t0=self.OUT0)
        self.cues.insert(0, (0.3, self.intro_say))
        self.cues.append((round(self.OUT0 + 0.2, 2), self.outro_say))
        self.cues.sort(key=lambda c: c[0])
        self.cues = [(round(t, 2), x) for t, x in self.cues]

    # ---- drawing helpers
    def intro_texts(self, img, t):
        txt(img, self.title, 100, 540, 470, t, 0.2, 2.9, sw=12)
        if self.sub: txt(img, self.sub, 62, 540, 1385, t, 0.9, 3.0, sw=8)

    def outro_draw(self, img, t):
        if t < self.OUT0: return
        if self.CONFETTI: self.conf.draw(img, t)
        e = self.DUR - 0.3
        txt(img, self.outro[0], 96, 540, 270, t, self.OUT0 + 0.1, e, **GREEN_TXT)
        txt(img, self.outro[1], 62, 540, 1385, t, self.OUT0 + 1.4, e, sw=8)
        burst(img, t, self.OUT0 + 0.1, 540, 780, 10, 380, 24)

    def finish(self, img, t, p):
        """Draw Rayzie; in the last 0.8 s she eases back to the opening pose so the loop is smooth."""
        k = eio(prog(t, self.DUR - 0.9, 0.8))
        if k > 0:
            for key, v in (('x', CENTER[0]), ('y', CENTER[1]), ('R', CENTER[2]), ('rot', 0.0), ('sq', 1.0)): p[key] = lerp(p[key], v, k)
            p['mood'] = 'cheer'; p['wv'] = t * 9; p['look'] = (0, 0); p.pop('blink', None)
        zuzu(img, p['x'], p['y'], p['R'], p['rot'], p['sq'], p['mood'], p.get('blink', blink_at(t)), p['look'], p['wv'], True)

    def pose0(self, t):
        return dict(x=CENTER[0], y=CENTER[1], R=CENTER[2], mood='cheer', rot=0.0, sq=1.0, wv=t * 9, look=(0, 0))

    def audio_open(self, A):
        s = self.s
        A(music(self.DUR, bpm=s.get('bpm', 96), seed=s.get('seed', s['id']), order=tuple(s.get('order', (0, 3, 2, 1))), density=s.get('density', 0.4)), 0, 0.42)
        A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45)

    def audio_close(self, A):
        o = self.OUT0
        A(tada(), o); A(sparkle(9, 8, 0.25), o + 0.1); A(sparkle(10, 6, 0.2), o + 1.0); A(whoosh(0.4, seed=70), o + 1.3); A(bell(midif(84), 1.2, 0.3, 3), o + 1.6)

    # ---- manifest
    def lines(self):
        """Entries for zuzu/voice/lines.json, one per cue."""
        out = []
        for i, (t, text) in enumerate(self.cues):
            e = {'file': f"zuzu-{self.s['id']:02d}-{i:02d}", 'text': text}
            if 'Rayzie' in text: e['say'] = text.replace('Rayzie', PHON)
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
    """Rounds on a board: a question, a think pause with three dots, then the answer. Rayzie waits in the corner and cheers."""
    ROUND_START = 3.2

    def __init__(self, spec):
        super().__init__(spec)
        rs = spec['rounds']; assert 2 <= len(rs) <= 4, 'use 2 to 4 rounds'
        self.rounds = [self.make_round(i, r) for i, r in enumerate(rs)]
        t = self.ROUND_START; self.cues = []
        for r in self.rounds:
            r['t0'] = t; t += r['len']
            for dt, text in r['cues']: self.cues.append((r['t0'] + dt, text))
        self.OUT0 = t
        self.finish_setup()

    def sheet_times(self):
        ts = [1.5]
        for r in self.rounds: ts += [r['t0'] + d for d in r.get('sheet_extra', [])] + [r['t0'] + r['rev'] - 1.0, r['t0'] + r['rev'] + r.get('sheet_dt', 0.9)]
        return ts + [self.OUT0 + 1.6, self.DUR - 0.2]

    def board(self, img, t, r, rt, fade): raise NotImplementedError

    def draw(self, t):
        img = self.bg.copy()
        idx = [i for i, r in enumerate(self.rounds) if t >= r['t0']]
        if idx:
            r = self.rounds[idx[-1]]; t0 = r['t0']; rt = t - t0; last = idx[-1] == len(self.rounds) - 1
            end = self.OUT0 if last else t0 + r['len']
            fade = 1 - eio(prog(t, self.DUR - 0.6, 0.5)) if last else (1.0 if rt < r['len'] - 0.45 else 1 - eio(prog(rt, r['len'] - 0.45, 0.4)))
            self.board(img, t, r, rt, fade)
            self.round_texts(img, t, r, t0, end)
        self.intro_texts(img, t)
        self.outro_draw(img, t)
        self.finish(img, t, self.ray_pose(t))
        return img

    def round_texts(self, img, t, r, t0, end):
        rev = t0 + r['rev']
        txt(img, r['q_top'], 88, 540, 270, t, t0 + r.get('q_t', 0.0), rev, sw=10)
        for e in r.get('extra', []):
            txt(img, e['text'], e.get('size', 88), 540, e.get('y', 270), t, t0 + e['t0'], t0 + e['t1'], **e.get('kw', {}))
        th0 = rev - 2.9
        txt(img, 'Think!', 100, 540, 1385, t, th0, rev - 0.1, col=PUR, stroke=(70, 40, 140), sw=10)
        if th0 <= t < rev:
            for k in range(3):
                dx = 440 + 100 * k
                circ(img, dx, 1250, 26, (232, 214, 196), 8)
                if t >= rev - 2.5 + k:
                    sc2, _ = pop(t, rev - 2.5 + k, 0.3); circ(img, dx, 1250, 22 * sc2, ORG)
        txt(img, r['top_ans'], r.get('top_size', 130), 540, 270, t, t0 + r.get('top_ans_t', r['rev']), end, **GREEN_TXT)
        txt(img, wrap(r['bot_ans'], 20), r.get('bot_size', 80), 540, 1385, t, t0 + r.get('bot_ans_t', r['rev'] + 0.2), end, sw=9)

    def ray_pose(self, t):
        if t < 3.0: return self.pose0(t)
        k = eio(prog(t, 2.7, 0.8))
        p = dict(x=lerp(CENTER[0], HOME[0], k), y=lerp(CENTER[1], HOME[1], k), R=lerp(CENTER[2], HOME[2], k),
                 mood='cheer' if k < 0.5 else 'happy', rot=0.0, sq=1.0, wv=t * 9 if k < 0.9 else None, look=(0.7, -0.7))
        for r in self.rounds:
            rev, ch = r['t0'] + r['rev'], r['t0'] + r['cheer_t']
            if rev - 2.9 <= t < rev: p['look'] = (0.9, -0.8)
            if ch <= t < ch + 1.2: p['mood'] = 'cheer'; p['y'] += hop(t, ch, 60); p['look'] = (0, 0)
        if t >= self.OUT0:
            j = abs(math.sin((t - self.OUT0) * math.pi * 1.4)); p['mood'] = 'cheer'; p['y'] -= 70 * j; p['rot'] = 6 * math.sin((t - self.OUT0) * 8)
        return p

    def round_audio(self, A, r, ri):
        ch = r['t0'] + r['cheer_t']
        A(whoosh(0.4, 0.2, seed=50 + ri), r['t0'] + r['rev'] - 0.1); A(tada(0.35), ch); A(sparkle(ri, 7, 0.22), ch + 0.05)

    def audio(self):
        m = Mix(self.DUR); A = m.add
        self.audio_open(A); A(whoosh(0.4, seed=2), 2.7)
        for ri, r in enumerate(self.rounds):
            t0 = r['t0']; rev = t0 + r['rev']
            for i, p in enumerate(r['pops']): A(popfx(600 + 50 * (i % 5), 0.4), t0 + p)
            for k in range(3): A(tick(0.35), rev - 2.5 + k); A(blip(520 + 60 * k, 0.12, 0.12), rev - 2.5 + k)
            self.round_audio(A, r, ri)
            if ri < len(self.rounds) - 1: A(whoosh(0.4, 0.15, seed=60 + ri), t0 + r['len'] - 0.5)
        self.audio_close(A)
        return m.b


class Count(Quiz):
    FORMAT = 'count_it'; THEME = 'sky'
    TITLE = "Let's count\nwith Rayzie!"; INTRO_SAY = "Let's count with Rayzie!"
    OUTRO_TOP = 'Great counting!'; OUTRO_BOT = 'Watch again and\ncount with me!'; OUTRO_SAY = 'Great counting! Watch again and count with me!'
    CAPTION = 'How many can you count? Count along with Rayzie! A counting game for ages 2 to 5.'
    YT_TITLE = 'Count With Rayzie | Counting Game for Kids'; YT_DESC = 'Look, think, and count along with Rayzie. A quick counting game for ages 2 to 5.'
    TAGS = '#counting #kidslearning #toddlers #preschool'
    PER = 0.7

    def make_round(self, i, rs):
        rnd = random.Random(self.s['id'] * 100 + i)
        tgt, n = rs['target'], int(rs['n']); others = rs.get('others', []); no = int(rs.get('n_others', 0)) if others else 0
        assert 1 <= n <= 6 and n + no <= 9, f'round {i}: count up to 6 and at most 9 pictures in all'
        tn, tc = parse(tgt)
        for o in others: assert parse(o) != (tn, tc), f'round {i}: {o} looks like the target'
        ph = rs.get('noun') or noun(tn, True)
        if any(parse(o)[0] == tn for o in others) and ':' in tgt: ph = f'{tc} {ph}'
        cells = [(c, r) for r in range(3) for c in range(3)]; rnd.shuffle(cells)
        items = []
        for k in range(n + no):
            c, rr = cells[k]
            items.append(dict(x=100 + 293 * (c + .5) + rnd.uniform(-26, 26), y=470 + 215 * (rr + .5) + rnd.uniform(-14, 14),
                              spec=tgt if k < n else others[(k - n) % len(others)], tg=k < n))
        for k, it in enumerate(sorted([it for it in items if it['tg']], key=lambda it: (round((it['y'] - 470) / 215), it['x']))): it['k'] = k
        rnd.shuffle(items)
        rev, per = 3.8, self.PER; done = rev + per * n + 0.1
        cues = [(0.3, f'How many {ph}? Think!')] + [(rev + per * k, NUMW[k + 1].capitalize() + '.') for k in range(n)] + [(done, f'{NUMW[n].capitalize()} {ph}!')]
        return dict(items=items, n=n, rev=rev, len=done + 1.3, per=per, q_top=f'How many\n{ph}?', cues=cues, pops=[0.3 + 0.2 * i for i in range(len(items))],
                    extra=[dict(text='Count with me!', t0=rev, t1=done - 0.05, size=84)], top_ans=str(n), top_ans_t=done, top_size=210,
                    bot_ans=f'{n} {ph}!', bot_ans_t=done + 0.2, cheer_t=done, sheet_dt=1.6)

    def board(self, img, t, r, rt, fade):
        t0 = r['t0']; rev = t0 + r['rev']
        for i, it in enumerate(r['items']):
            sc, _ = pop(t, t0 + r['pops'][i], 0.4); sc *= fade
            if sc <= 0.02: continue
            x, y = it['x'], it['y'] + (6 * math.sin(t * 3 + i) if t < rev else 0)
            icon(img, it['spec'], x, y, 96 * sc)
            if it['tg']:
                tk = rev + r['per'] * it['k']; u = prog(t, tk, 0.4)
                if u > 0:
                    circ(img, x, y, 96 * 1.3 * eoc(u) * sc, GOLD, 10)
                    bx, by = x + 80 * sc, y - 82 * sc; s2, a2 = pop(t, tk + 0.05, 0.3)
                    circ(img, bx, by, 42 * s2 * sc, NAVY); circ(img, bx, by, 36 * s2 * sc, GOLD)
                    blit(img, text_rgba(str(it['k'] + 1), 54, col=WHITE, stroke=NAVY, sw=6), bx, by, s2 * sc, a2)

    def round_audio(self, A, r, ri):
        rev = r['t0'] + r['rev']
        for k in range(r['n']): A(tick(0.4), rev + r['per'] * k); A(blip(520 + 70 * k, 0.14, 0.16), rev + r['per'] * k)
        done = r['t0'] + r['cheer_t']
        A(tada(0.35), done); A(sparkle(ri, 7, 0.22), done + 0.05)


class Silhouette(Quiz):
    FORMAT = 'silhouette'; THEME = 'berry'
    TITLE = 'Guess the\nshadow!'; INTRO_SAY = 'Can you guess the shadow?'
    OUTRO_TOP = 'Great guessing!'; OUTRO_BOT = 'Watch again and\nguess with me!'; OUTRO_SAY = 'Great guessing! Watch again and guess with me!'
    CAPTION = 'Can you guess the shadow? A fun guessing game with Rayzie for ages 2 to 5.'
    YT_TITLE = 'Guess the Shadow | Kids Guessing Game'; YT_DESC = 'Look at the shadow, think, then see what it is. A guessing game for ages 2 to 5.'
    TAGS = '#guessinggame #kidslearning #toddlers #preschool'

    def make_round(self, i, rs):
        spec = rs['icon']; n, _ = parse(spec); nm = rs.get('name', WORD[n]); rev = 4.5
        return dict(spec=spec, rev=rev, len=rev + 2.1, q_top='What is\nthe shadow?', pops=[0.3], top_ans='Ta-da!', bot_ans=f"It's {article(nm)} {nm}!", cheer_t=rev,
                    cues=[(0.3, 'What is the shadow? Think!'), (rev, f"Ta-da! It's {article(nm)} {nm}!")])

    def board(self, img, t, r, rt, fade):
        t0 = r['t0']; rev = t0 + r['rev']; sc, _ = pop(t, t0 + 0.3, 0.45); sc *= fade
        if sc <= 0.02: return
        cx, cy = 540, 790
        paper_circle(img, cx, cy, 310 * sc)
        if t < rev:
            silhouette(img, r['spec'], cx, cy, 215 * sc * (1 + 0.03 * math.sin(t * 4)), SIL)
        else:
            u = prog(t, rev, 0.55)
            icon(img, r['spec'], cx, cy, 215 * sc * (0.55 + 0.45 * eob(u)))
            circ(img, cx, cy, 300 * sc * eoc(u), GOLD, 14)
            burst(img, t, rev, cx, cy, 10, 330, 24)
            wash(img, 0.85 * (1 - prog(t, rev, 0.35)))


class Pattern(Quiz):
    FORMAT = 'pattern'; THEME = 'mint'
    TITLE = 'Pattern time\nwith Rayzie!'; INTRO_SAY = "It's pattern time with Rayzie!"
    OUTRO_TOP = 'Great patterns!'; OUTRO_BOT = 'Watch again and\nplay along!'; OUTRO_SAY = 'Great patterns! Watch again and play along!'
    CAPTION = 'What comes next? Spot the pattern with Rayzie! A pattern game for ages 3 to 6.'
    YT_TITLE = 'What Comes Next? | Pattern Game for Kids'; YT_DESC = 'Look at the pattern, think, and find what comes next. A pattern game for ages 3 to 6.'
    TAGS = '#patterns #kidslearning #preschool #kindergarten'
    SLOTS = [(240 + 300 * c, 650 + 310 * r) for r in range(2) for c in range(3)]

    def make_round(self, i, rs):
        seq, ans = rs['seq'], rs['ans']; assert len(seq) == 5, f'round {i}: show 5 pictures, the 6th is the answer'
        ph = phrase(ans); a = article(ph); rev = 4.5
        return dict(seq=seq, ans=ans, rev=rev, len=rev + 2.1, q_top='What comes\nnext?', pops=[0.3 + 0.25 * k for k in range(6)], top_ans='Yes!',
                    bot_ans=f'{a.capitalize()} {ph}!', cheer_t=rev, cues=[(0.3, 'What comes next? Think!'), (rev, f'Yes! {a.capitalize()} {ph}!')])

    def board(self, img, t, r, rt, fade):
        t0 = r['t0']; rev = t0 + r['rev']
        for k, (x, y) in enumerate(self.SLOTS):
            sc, _ = pop(t, t0 + r['pops'][k], 0.4); sc *= fade
            if sc <= 0.02: continue
            card(img, x, y, 136 * sc)
            if k < 5: icon(img, r['seq'][k], x, y, 104 * sc)
            elif t < rev:
                pline(img, rr_pts(x - 136 * sc, y - 136 * sc, 272 * sc, 272 * sc, 35 * sc), GOLD, 8, True); qmark(img, x, y, sc * (1 + 0.06 * math.sin(t * 5)))
            else:
                u = prog(t, rev, 0.5)
                icon(img, r['ans'], x, y, 104 * sc * (0.5 + 0.5 * eob(u)))
                pline(img, rr_pts(x - 148 * sc, y - 148 * sc, 296 * sc, 296 * sc, 38 * sc), GOLD, 12, True); burst(img, t, rev, x, y, 8, 220, 22)


class Missing(Quiz):
    FORMAT = 'whats_missing'; THEME = 'cream'
    TITLE = 'Look closely\nwith Rayzie!'; INTRO_SAY = 'Look closely with Rayzie!'
    OUTRO_TOP = 'Super memory!'; OUTRO_BOT = 'Watch again and\nplay along!'; OUTRO_SAY = 'Super memory! Watch again and play along!'
    CAPTION = "What's missing? Look closely and remember! A memory game with Rayzie for ages 3 to 6."
    YT_TITLE = "What's Missing? | Memory Game for Kids"; YT_DESC = 'Look closely, remember, and find the one that went away. A memory game for ages 3 to 6.'
    TAGS = '#memorygame #kidslearning #preschool #kindergarten'
    LAYOUT = {3: [(240, 760), (540, 760), (840, 760)], 4: [(340, 600), (740, 600), (340, 940), (740, 940)]}

    def make_round(self, i, rs):
        items, m = rs['items'], int(rs['missing'])
        assert len(items) in (3, 4) and 0 <= m < len(items), f'round {i}: 3 or 4 pictures and a valid missing index'
        names = [parse(x)[0] for x in items]; assert len(set(names)) == len(names), f'round {i}: use different pictures, not the same one in two colours'
        nm = rs.get('name', WORD[names[m]]); hide = 2.4; rev = hide + 3.2
        return dict(items=items, miss=m, hide=hide, rev=rev, len=rev + 2.0, q_t=hide + 0.2, q_top='Which one\nis missing?', pops=[0.3 + 0.2 * k for k in range(len(items))],
                    extra=[dict(text='Look\ncarefully!', t0=0.0, t1=hide - 0.05)], top_ans='Yes!', bot_ans=f'The {nm}!', cheer_t=rev, sheet_extra=[hide - 0.7],
                    cues=[(0.3, 'Look carefully!'), (hide + 0.4, 'Which one is missing? Think!'), (rev, f'Yes! The {nm}!')])

    def board(self, img, t, r, rt, fade):
        t0 = r['t0']; rev = t0 + r['rev']; hid = t0 + r['hide']; pos = self.LAYOUT[len(r['items'])]; R = 118
        m = r['miss']
        for i, spec in enumerate(r['items']):
            if i == m: continue
            sc, _ = pop(t, t0 + r['pops'][i], 0.4); sc *= fade
            if sc > 0.02: icon(img, spec, pos[i][0], pos[i][1] + 5 * math.sin(t * 3 + i), R * sc)
        x, y = pos[m]
        if t >= rev: wash(img, 0.55 * min(1.0, (t - rev) / 0.3) * fade)
        sc, _ = pop(t, t0 + r['pops'][m], 0.4); sc *= fade
        if t < hid:
            if sc > 0.02: icon(img, r['items'][m], x, y + 5 * math.sin(t * 3 + m), R * sc)
        elif t < rev:
            u = prog(t, hid, 0.35)
            if u < 1: icon(img, r['items'][m], x, y, R * sc * (1 - eio(u)))
            burst(img, t, hid, x, y, 8, 170, 18)
            s2, _ = pop(t, hid + 0.25, 0.4)
            if s2 > 0.02 and fade > 0.02:
                circ(img, x, y, R * 0.95 * s2 * fade, (255, 255, 255)); circ(img, x, y, R * 0.95 * s2 * fade, GOLD, 8)
                qmark(img, x, y, s2 * fade * (1 + 0.06 * math.sin(t * 5)))
        else:
            u = prog(t, rev, 0.5)
            icon(img, r['items'][m], x, y, R * 1.15 * sc * (0.5 + 0.5 * eob(u)))
            circ(img, x, y, R * 1.45 * eoc(u) * sc, GOLD, 12); burst(img, t, rev, x, y, 8, 230, 22)

    def round_audio(self, A, r, ri):
        hid = r['t0'] + r['hide']; super().round_audio(A, r, ri)
        A(whoosh(0.3, 0.2, seed=90 + ri), hid - 0.05); A(popfx(900, 0.4), hid + 0.1)


# =====================================================================================================  solo formats
class Feelings(Base):
    FORMAT = 'feelings'; THEME = 'lilac'
    TITLE = 'How does\nRayzie feel?'; INTRO_SAY = "Let's learn feelings with Rayzie!"
    OUTRO_TOP = 'Great job!'; OUTRO_BOT = 'Can you make\na happy face?'; OUTRO_SAY = 'Great job! Can you make a happy face?'
    CAPTION = 'How does Rayzie feel? Learn feeling words with Rayzie! For ages 2 to 5.'
    YT_TITLE = 'How Does Rayzie Feel? | Feelings for Kids'; YT_DESC = 'Look at Rayzie\'s face and learn feeling words: happy, excited, surprised and sleepy. For ages 2 to 5.'
    TAGS = '#feelings #kidslearning #toddlers #preschool'
    WORDS = {'happy': ('Happy', ((255, 150, 40), (150, 66, 8))), 'cheer': ('Excited', ((255, 92, 140), (150, 26, 70))),
             'wow': ('Surprised', ((60, 190, 170), (20, 100, 90))), 'sleepy': ('Sleepy', ((150, 120, 240), (70, 44, 150)))}
    LEN, REV, T0 = 5.4, 3.0, 3.0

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
        ts = [1.5]
        for i in range(len(self.moods)): ts += [self.T0 + i * self.LEN + 2.0, self.T0 + i * self.LEN + 4.0]
        return ts + [self.OUT0 + 1.6]

    def draw(self, t):
        img = self.bg.copy(); p = self.pose0(t)
        i = int((t - self.T0) // self.LEN) if t >= self.T0 else -1
        if 0 <= i < len(self.moods) and t < self.OUT0:
            m = self.moods[i]; t0 = self.T0 + i * self.LEN; rt = t - t0; rev = t0 + self.REV; end = t0 + self.LEN; word, (c1, c2) = self.WORDS[m]
            k = eio(prog(t, 2.7, 0.8)) if i == 0 else 1.0
            sq = 1 + 0.16 * math.sin(rt * math.pi * 4) * max(0.0, 1 - rt / 0.5)
            y = 900 + (-70 * abs(math.sin((t - rev) * math.pi * 1.6)) if (m == 'cheer' and rev <= t < rev + 1.8) else 0)
            p = dict(x=lerp(CENTER[0], 540, k), y=lerp(CENTER[1], y, k), R=lerp(CENTER[2], 270, k), mood=m, rot=0.0, sq=sq, wv=None, look=(0, 0))
            if m == 'sleepy': p['blink'] = 0.55 + 0.25 * math.sin(t * 1.5); p['rot'] = 4 * math.sin(t * 1.6) if t >= rev else 0.0
            fade = 1 - eio(prog(t, end - 0.35, 0.3)) if i < len(self.moods) - 1 else 1.0
            txt(img, 'How does\nRayzie feel?', 88, 540, 270, t, t0, rev, sw=10)
            if t < rev - 0.1:
                for q in range(3):
                    dx = 440 + 100 * q; circ(img, dx, 1285, 26, (232, 214, 196), 8)
                    if t >= rev - 1.8 + 0.7 * q: sc2, _ = pop(t, rev - 1.8 + 0.7 * q, 0.3); circ(img, dx, 1285, 22 * sc2, ORG)
                txt(img, 'Think!', 100, 540, 1385, t, rev - 2.2, rev - 0.1, col=PUR, stroke=(70, 40, 140), sw=10)
            txt(img, word + '!', 140, 540, 270, t, rev, end, col=c1, stroke=c2, sw=14)
            txt(img, f'Rayzie feels\n{word.lower()}!', 72, 540, 1385, t, rev + 0.2, end, sw=9)
            self.fx(img, t, m, rev, end, p['x'], p['y'], p['R'], i)
        self.intro_texts(img, t); self.outro_draw(img, t)
        if t >= self.OUT0:
            j = abs(math.sin((t - self.OUT0) * math.pi * 1.4)); p = dict(x=540, y=900 - 70 * j, R=270, mood='cheer', rot=6 * math.sin((t - self.OUT0) * 8), sq=1.0, wv=None, look=(0, 0))
        shadow(img, p['x'], 1175 if self.T0 <= t else 1290, 170 * (p['R'] / 270), 28)
        self.finish(img, t, p)
        return img

    def fx(self, img, t, m, rev, end, x, y, R, i):
        tr = t - rev
        if tr < 0 or t >= end: return
        if m == 'happy':
            for k in range(5):
                u = (tr * 0.45 + k * 0.2) % 1.0
                icon(img, 'heart:pink', x + (k - 2) * 135 + 18 * math.sin(tr * 3 + k), y - R * 0.9 - 250 * u, 36 * math.sin(math.pi * u) + 1)
        elif m == 'cheer':
            self.confs[i].draw(img, t); burst(img, t, rev, x, y, 10, 380, 24)
        elif m == 'wow':
            for k, (dx, dy) in enumerate(((-330, -230), (330, -250), (-380, 60), (380, 80))):
                txt(img, '!', 150, x + dx, y + dy + 8 * math.sin(tr * 8 + k), t, rev + 0.08 * k, end, col=GOLD, stroke=(196, 132, 20), sw=10)
            burst(img, t, rev, x, y, 8, 330, 22)
        else:
            for k in range(3):
                u = (tr * 0.4 + k * 0.33) % 1.0
                txt(img, 'Z', 70 + 36 * k, x + 270 + 26 * k + 14 * math.sin(tr * 2 + k), y - 120 - 360 * u, t, rev + 0.1 * k, end, col=(255, 255, 255), stroke=(70, 44, 150), sw=8)

    def audio(self):
        m = Mix(self.DUR); A = m.add; self.audio_open(A); A(whoosh(0.4, seed=2), 2.7)
        for i, mood in enumerate(self.moods):
            t0 = self.T0 + i * self.LEN; rev = t0 + self.REV
            A(popfx(700, 0.4), t0 + 0.05)
            for k in range(3): A(tick(0.35), rev - 1.8 + 0.7 * k); A(blip(520 + 60 * k, 0.12, 0.12), rev - 1.8 + 0.7 * k)
            A(whoosh(0.4, 0.2, seed=50 + i), rev - 0.1)
            if mood == 'cheer': A(tada(0.4), rev)
            elif mood == 'wow': A(boing(0.35), rev); A(sparkle(i, 7, 0.22), rev + 0.05)
            elif mood == 'sleepy': A(bell(midif(72), 1.6, 0.3, 2.5), rev); A(padn(midif(60), 2.0, 0.08), rev)
            else: A(sparkle(i, 9, 0.24), rev); A(bell(midif(88), 1.0, 0.3, 3.5), rev)
            if i < len(self.moods) - 1: A(whoosh(0.4, 0.15, seed=60 + i), t0 + self.LEN - 0.4)
        self.audio_close(A)
        return m.b


MOVES = {   # name: how Rayzie moves; tt is seconds into the move, B the length of a beat
    'jump': lambda tt, B: dict(y=-170 * abs(math.sin(math.pi * tt / B)), sq=1 - 0.14 * max(0.0, 1 - 6 * abs(math.sin(math.pi * tt / B)))),
    'wiggle': lambda tt, B: dict(x=34 * math.sin(2 * math.pi * tt / B), y=-18 * abs(math.sin(2 * math.pi * tt / B)), rot=15 * math.sin(2 * math.pi * tt / B), sq=1 + 0.08 * math.sin(4 * math.pi * tt / B)),
    'spin': lambda tt, B: dict(rot=360.0 * tt / (4 * B), y=-80 * abs(math.sin(math.pi * tt / (2 * B)))),
    'wave': lambda tt, B: dict(x=80 * math.sin(2 * math.pi * tt / (4 * B)), rot=8 * math.sin(2 * math.pi * tt / (2 * B)), y=-12 * abs(math.sin(2 * math.pi * tt / B)), wv=tt * 10),
    'sway': lambda tt, B: dict(x=150 * math.sin(2 * math.pi * tt / (4 * B)), rot=12 * math.sin(2 * math.pi * tt / (4 * B)), y=-14 * abs(math.sin(2 * math.pi * tt / (2 * B)))),
    'stomp': lambda tt, B: dict(y=-90 * max(0.0, math.sin(math.pi * ((tt / B) % 1) / 0.5)) if ((tt / B) % 1) < 0.5 else 0.0,
                                sq=1.05 - 0.22 * max(0.0, 1 - abs(((tt / B) % 1) - 0.55) / 0.12)),
    'grow': lambda tt, B: dict(Rk=1 + 0.24 * math.sin(2 * math.pi * tt / (4 * B)), sq=1 + 0.06 * math.sin(2 * math.pi * tt / (2 * B))),
}
MOVE_SFX = {'jump': 'thump', 'stomp': 'thump', 'wiggle': 'tick', 'spin': 'whoosh', 'wave': 'blip', 'sway': 'bell', 'grow': 'boing'}


class Move(Base):
    FORMAT = 'move_along'; THEME = 'sun'
    TITLE = 'Follow\nRayzie!'; SUB = 'Clear a safe space first!'; INTRO_SAY = 'Follow Rayzie! Move along with me!'
    OUTRO_TOP = 'Great moves!'; OUTRO_BOT = 'Play it again\nwith your family!'; OUTRO_SAY = 'Great moves! Play it again with your family!'
    CAPTION = 'Move along with Rayzie! A fun movement game for ages 2 to 5.'
    YT_TITLE = 'Follow Rayzie | Move Along for Kids'; YT_DESC = 'Jump, wiggle and spin along with Rayzie. A movement game for ages 2 to 5. Clear a safe space first.'
    TAGS = '#kidsdance #movementbreak #toddlers #preschool'
    BX, BY = 540, 880

    def __init__(self, spec):
        super().__init__(spec)
        self.moves = spec['moves']; assert 2 <= len(self.moves) <= 5 and all(m['move'] in MOVES for m in self.moves), f'moves must be from {sorted(MOVES)}'
        self.bpm = spec.get('bpm', 112); self.B = 60.0 / self.bpm; self.L = 8 * self.B; self.seg = self.L + 0.5
        themes = spec.get('themes', ['berry', 'mint', 'sun', 'sky', 'lilac'])
        self.bgs = [make_bg(themes[i % len(themes)], spec['id'] + i) for i in range(len(self.moves))]
        self.cues = []
        for i, mv in enumerate(self.moves):
            t0 = 3.2 + i * self.seg; self.cues.append((t0 + 0.1, mv['say']))
            if mv.get('say2'): self.cues.append((t0 + self.L / 2 + 0.2, mv['say2']))
        self.OUT0 = 3.2 + self.seg * len(self.moves); self.finish_setup()

    def sheet_times(self):
        return [1.5] + [3.2 + i * self.seg + d for i in range(len(self.moves)) for d in (1.2, 3.0)][:8] + [self.OUT0 + 1.6]

    def draw(self, t):
        i = int((t - 3.2) // self.seg) if t >= 3.2 else -1
        in_move = 0 <= i < len(self.moves) and t < self.OUT0
        img = (self.bgs[i] if in_move else self.bg).copy()
        p = self.pose0(t)
        if in_move:
            mv = self.moves[i]; t0 = 3.2 + i * self.seg; tt = t - t0
            ell(img, 540, 1190, 400, 74, 0, (255, 255, 255)); ell(img, 540, 1190, 330, 54, 0, (255, 240, 250))
            twinkle(img, t, 30 + i, 7, rmin=8, rmax=16, y0=380, y1=1150)
            k = eio(prog(t, 2.7, 0.8)) if i == 0 else 1.0
            d = MOVES[mv['move']](min(tt, self.L), self.B) if tt < self.L else {}
            p = dict(x=self.BX + d.get('x', 0.0), y=self.BY + d.get('y', 0.0), R=250 * d.get('Rk', 1.0), mood='cheer', rot=d.get('rot', 0.0), sq=d.get('sq', 1.0), wv=d.get('wv'), look=(0, 0))
            if i == 0:
                p['x'], p['y'], p['R'] = lerp(CENTER[0], p['x'], k), lerp(CENTER[1], p['y'], k), lerp(CENTER[2], p['R'], k)
            txt(img, mv['word'], 150, 540, 275, t, t0, t0 + self.seg - 0.1, col=(255, 255, 255), stroke=(150, 40, 120), sw=14)
            txt(img, wrap(mv['say']), 66, 540, 1405, t, t0 + 0.3, t0 + self.seg - 0.1, sw=9)
            beat = int(tt / self.B) % 4 if tt < self.L else -1
            for q in range(4):
                circ(img, 390 + 100 * q, 1285, 22, (232, 214, 196), 7)
                if q == beat: circ(img, 390 + 100 * q, 1285, 22 * (1 + 0.25 * (1 - (tt / self.B) % 1)), ORG)
        elif t >= self.OUT0:
            j = abs(math.sin((t - self.OUT0) * math.pi * 1.4)); p = dict(x=self.BX, y=self.BY - 100 * j, R=250, mood='cheer', rot=6 * math.sin((t - self.OUT0) * 8), sq=1.0, wv=None, look=(0, 0))
            ell(img, 540, 1190, 400, 74, 0, (255, 255, 255)); ell(img, 540, 1190, 330, 54, 0, (255, 240, 250))
        shadow(img, p['x'], 1200 if (in_move or t >= self.OUT0) else 1290, 150 * max(0.5, 1 - max(0, self.BY - p['y']) / 500.0), 26)
        self.intro_texts(img, t); self.outro_draw(img, t)
        self.finish(img, t, p)
        return img

    def audio(self):
        m = Mix(self.DUR); A = m.add; B = self.B
        A(music(self.DUR, bpm=self.bpm, seed=self.s.get('seed', self.s['id']), order=tuple(self.s.get('order', (0, 1, 2, 3))), density=self.s.get('density', 0.7)), 0, 0.5)
        A(whoosh(0.5, seed=1), 0.1); A(bell(midif(88), 1.0, 0.35, 3.5), 0.45); A(whoosh(0.4, seed=2), 2.7)
        for i, mv in enumerate(self.moves):
            t0 = 3.2 + i * self.seg; kind = MOVE_SFX[mv['move']]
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
    TITLE = 'Breathe with\nRayzie'; INTRO_SAY = "Let's take slow breaths with Rayzie."
    OUTRO_TOP = 'Nice and calm!'; OUTRO_BOT = 'Breathe again\nwith a grown-up!'; OUTRO_SAY = 'Nice and calm. Good job!'
    CAPTION = 'A calm breathing break with Rayzie. Breathe in, breathe out, with a grown-up. For ages 2 to 6.'
    YT_TITLE = 'Breathe With Rayzie | Calm Breathing for Kids'; YT_DESC = 'Take slow breaths with Rayzie: breathe in, breathe out. A calm moment for little ones, best with a grown-up. For ages 2 to 6.'
    TAGS = '#calmdown #breathing #bedtime #kidsmindfulness'
    PH = 3.6; T0 = 3.4; CONFETTI = False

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

    def sheet_times(self):
        return [1.5, self.T0 + 1.6, self.T0 + self.PH - 0.1, self.T0 + self.PH + 1.8, self.T0 + 2 * self.PH - 0.1, self.OUT0 + 1.6, self.DUR - 0.2]

    def level(self, t):
        """0 = lungs empty, 1 = full."""
        if t < self.T0 or t >= self.OUT0: return 0.0
        u = ((t - self.T0) % (2 * self.PH)) / self.PH
        return 0.5 - 0.5 * math.cos(math.pi * u) if u < 1 else 0.5 + 0.5 * math.cos(math.pi * (u - 1))

    def draw(self, t):
        img = self.bg.copy(); twinkle(img, t, 5, 14, col=(236, 240, 255), rmin=6, rmax=13, y0=60, y1=1450)
        e = self.level(t); breathing = self.T0 <= t < self.OUT0
        p = self.pose0(t)
        if breathing:
            ph = int((t - self.T0) // self.PH); inhale = ph % 2 == 0; a0 = self.T0 + ph * self.PH
            r = 190 + 200 * e
            for k, (f, al, col) in enumerate(((1.0, 0.16, (190, 200, 255)), (0.82, 0.2, (214, 220, 255)), (0.62, 0.26, (240, 242, 255)))): soft_circle(img, 540, 900, r * f, col, al)
            k = eio(prog(t, self.T0 - 0.7, 0.7))
            p = dict(x=lerp(CENTER[0], 540, k), y=lerp(CENTER[1], 900, k), R=lerp(CENTER[2], 215 + 50 * e, k), mood='sleepy', rot=0.0, sq=1.0, wv=None, look=(0, 0))
            word, col = ('Breathe in...', (255, 255, 255)) if inhale else ('Breathe out...', (226, 214, 255))
            txt(img, word, 100, 540, 270, t, a0, a0 + self.PH - 0.05, col=col, stroke=(60, 70, 170), sw=12)
            u = (t - a0) / self.PH
            for q in range(3):
                full = (u * 3 > q + 0.15) if inhale else ((1 - u) * 3 > q + 0.15)
                circ(img, 440 + 100 * q, 1290, 26, (150, 160, 230), 8)
                if full: circ(img, 440 + 100 * q, 1290, 21, (255, 214, 120))
            txt(img, 'Slowly...', 66, 540, 1385, t, a0 + 0.2, a0 + self.PH - 0.05, col=(255, 255, 255), stroke=(60, 70, 170), sw=8)
        elif t >= self.OUT0:
            j = abs(math.sin((t - self.OUT0) * math.pi * 1.2)); p = dict(x=540, y=900 - 40 * j, R=250, mood='cheer', rot=0.0, sq=1.0, wv=None, look=(0, 0))
            soft_circle(img, 540, 900, 330, (240, 242, 255), 0.25)
        self.intro_texts(img, t); self.outro_draw(img, t)
        if not breathing and t < self.OUT0: shadow(img, p['x'], 1290, 150 * (p['R'] / 250), 26, 0.22)
        self.finish(img, t, p)
        return img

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
