#!/usr/bin/env python3
"""Turn a narration audio file plus a "Curious Why" script into a vertical captioned video.

Usage (one day):
    python3 tools/make_video.py --day 1 --audio narration/day01.mp3 --out videos/day01.mp4

Usage (every day that has audio, files named day01.mp3, day02.mp3, ...):
    python3 tools/make_video.py --all --audio-dir narration --out-dir videos

Options:
    --end-card          add a short "follow for the next why" card after the narration
    --min-seconds 61    lengthen that card (by at most 8 seconds) so the video clears
                        TikTok Creator Rewards' one-minute rule
    --footer TEXT       small credit line near the bottom, e.g. "AI voice by ElevenLabs"
    --text-file FILE    exact words of the narration, if the audio differs from the script

Needs: python3, Pillow (pip install pillow) and ffmpeg on your PATH.

How it works: the day's hook and voiceover are split into short caption chunks, each chunk gets a
share of the audio length in proportion to its word count, and each chunk is drawn as a bright
1080x1920 frame. ffmpeg stitches the frames and the narration into an H.264 MP4. (tools/daily_short.py
uses the same drawing code but takes exact caption timing from ElevenLabs and adds a quiz.)
"""
import argparse
import functools
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

try:
    from PIL import Image, ImageDraw, ImageFont
except ImportError:  # the text helpers below still work without Pillow
    Image = ImageDraw = ImageFont = None

W, H = 1080, 1920
WHITE = (255, 255, 255)
OUTLINE = (38, 34, 72)   # dark outline so white text reads on every background, yellow included
PALETTE = [
    (255, 196, 61),   # sunny yellow
    (66, 165, 245),   # sky blue
    (102, 187, 106),  # leaf green
    (255, 112, 67),   # orange
    (171, 71, 188),   # purple
    (38, 198, 218),   # teal
]
COUNT_COLORS = [(255, 112, 67), (255, 196, 61), (102, 187, 106), (66, 165, 245), (171, 71, 188)]
FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
SCRIPT_DEFAULT = Path(__file__).resolve().parent.parent / "scripts" / "curious-why-14-day-batch.md"


# ---------------------------------------------------------------- script parsing

def read_script(script_path):
    return Path(script_path).read_text(encoding="utf-8")


def list_days(script_path):
    """Day numbers found in the script file, in order."""
    return [int(n) for n in re.findall(r"^### Day (\d+): ", read_script(script_path), flags=re.M)]


def read_day(script_path, day):
    """Return a dict with title, hook, voiceover, quiz and caption for one day of the script file."""
    parts = re.split(r"^### Day (\d+): ", read_script(script_path), flags=re.M)
    # parts = [preamble, "1", "title...body", "2", ...]
    for i in range(1, len(parts), 2):
        if int(parts[i]) == day:
            title, _, body = parts[i + 1].partition("\n")

            def field(name):
                m = re.search(r"\*\*" + name + r"[^*]*\*\*\s*(.+)", body)
                return m.group(1).strip().strip('"') if m else ""

            return {"title": title.strip(), "hook": field("Hook:"), "voiceover": field("Voiceover:"),
                    "quiz": field("Quiz pause"), "caption": field("Caption:")}
    sys.exit(f"Day {day} not found in {script_path}")


def parse_day(script_path, day):
    """Return (title, hook, voiceover, caption) for one day of the script file."""
    d = read_day(script_path, day)
    return d["title"], d["hook"], d["voiceover"], d["caption"]


def split_quiz(line):
    """'What color is sunlight really? Think... all of them!' -> ('What color is sunlight really?', 'All of them!')"""
    line = (line or "").strip()
    m = re.match(r"(.+?\?)\s*(.*)$", line, flags=re.S)
    if not m:
        return line, ""
    question, answer = m.group(1).strip(), m.group(2).strip()
    answer = re.sub(r"^think\.*\s*", "", answer, flags=re.I).strip()
    if answer:
        answer = answer[0].upper() + answer[1:]
    return question, answer


WEAK_END = {"a", "an", "the", "it", "and", "or", "but", "so", "of", "to", "in", "into", "on", "our", "your",
            "with", "that", "is", "are", "was", "at", "by", "for", "from", "its", "their", "his", "her", "my"}


def _phrases(sentence, max_words):
    """Split one sentence into caption-sized pieces at natural breaks: commas first, then balanced halves
    that never end on a small word like "the" or "it"."""
    words = sentence.split()
    if len(words) <= max_words + 2:   # a sentence only a little long reads better whole than cut in two
        return [sentence]
    groups, cur = [], []
    for w in words:
        cur.append(w)
        if w.endswith((",", ";")):
            groups.append(cur)
            cur = []
    if cur:
        groups.append(cur)
    merged = []
    for g in groups:
        if merged and len(merged[-1]) + len(g) <= max_words:
            merged[-1] = merged[-1] + g
        else:
            merged.append(g)
    out = []
    for g in merged:
        if len(g) <= max_words:
            out.append(g)
            continue
        parts = -(-len(g) // max_words)
        size = -(-len(g) // parts)
        i = 0
        while i < len(g):
            j = min(len(g), i + size)
            while j < len(g) and j - i > 2 and g[j - 1].lower().strip(",.;:!?") in WEAK_END:
                j -= 1
            out.append(g[i:j])
            i = j
    return [" ".join(x) for x in out]


def chunk_text(text, max_words=7):
    sentences = re.split(r"(?<=[.!?:])\s+", text.strip())
    chunks = []
    for s in sentences:
        chunks.extend(_phrases(s, max_words))
    # merge a tiny trailing chunk into the previous one
    merged = []
    for c in chunks:
        if merged and len(c.split()) <= 2:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged


def chunk_spans(text, chunks):
    """(start, end) character positions of each chunk inside text, or None if one can't be found."""
    spans, pos = [], 0
    for chunk in chunks:
        end = None
        first = None
        for word in chunk.split():
            i = text.find(word, pos if end is None else end)
            if i < 0:
                return None
            if first is None:
                first = i
            end = i + len(word)
        if first is None:
            return None
        spans.append((first, end))
        pos = end
    return spans


def normalize_durations(durations, total, floor=0.3):
    """Keep every caption on screen at least `floor` seconds and make the sum equal `total`."""
    durations = [max(floor, d) for d in durations]
    k = total / sum(durations)
    return [d * k for d in durations]


def end_card_seconds(content_seconds, base=3.0, min_seconds=0, cap=8.0):
    """Length of the end card: `base`, stretched (by at most `cap`) so the whole video reaches min_seconds."""
    need = min_seconds - (content_seconds + base)
    return base + (min(cap, need + 0.25) if need > 0 else 0.0)


def end_card_text(script_path, day):
    days = list_days(script_path)
    later = [d for d in days if d > day]
    if later:
        return "Play again tomorrow!", "Next: " + read_day(script_path, later[0])["title"]
    return "Play again soon!", "Follow for more whys!"


# ---------------------------------------------------------------- audio

def audio_seconds(audio):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(audio)], text=True)
    return float(out.strip())


# ---------------------------------------------------------------- drawing

def need_pillow():
    if Image is None:
        sys.exit("Pillow is required to draw frames: pip install pillow")


@functools.lru_cache(maxsize=None)
def load_font(size):
    need_pillow()
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    sys.exit("No bold font found. Edit FONT_CANDIDATES in tools/make_video.py to point at one.")


def wrap(draw, text, font, max_width):
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            line = trial
        else:
            if line:
                lines.append(line)
            line = word
    lines.append(line)
    return lines


def draw_centered(d, text, sizes, y_mid, max_h=900, fill=WHITE, shadow=True):
    """Draw wrapped, centered text, trying the font sizes in order until it fits. Returns the bottom y."""
    font, lines, line_h = None, [], 0
    for size in sizes:
        font = load_font(size)
        lines = wrap(d, text, font, W - 160)
        line_h = int(size * 1.25)
        if len(lines) * line_h <= max_h:
            break
    y = int(y_mid - len(lines) * line_h / 2)
    stroke = max(3, font.size // 13) if shadow else 0
    for line in lines:
        x = (W - d.textlength(line, font=font)) / 2
        if shadow:
            d.text((x + 4, y + 6), line, font=font, fill=OUTLINE, stroke_width=stroke, stroke_fill=OUTLINE)
        d.text((x, y), line, font=font, fill=fill, stroke_width=stroke, stroke_fill=OUTLINE)
        y += line_h
    return y


def draw_frame(path, title, scene, color, progress, footer=""):
    """Draw one 1080x1920 card. `scene` has kind (caption, quiz, count, answer, end), text, and
    optionally kicker (small heading) and sub (small line under an end card)."""
    need_pillow()
    kind, text = scene.get("kind", "caption"), scene["text"]
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    # a lighter and a darker circle for a friendly look
    d.ellipse((-300, -300, 700, 700), fill=tuple(min(255, c + 25) for c in color))
    d.ellipse((600, 1300, 1500, 2200), fill=tuple(max(0, c - 25) for c in color))
    title_font = load_font(54)
    for k, line in enumerate(wrap(d, title, title_font, W - 160)[:3]):
        d.text((80, 110 + k * 70), line, font=title_font, fill=WHITE, stroke_width=4, stroke_fill=OUTLINE)
    if kind == "caption":
        draw_centered(d, text, (96, 88, 80, 72, 64, 56), H / 2)
    elif kind == "count":
        draw_centered(d, scene.get("kicker", "THINK..."), (92,), 600)
        draw_centered(d, text, (520,), H / 2 + 120, max_h=800)
    elif kind in ("quiz", "answer"):
        draw_centered(d, scene.get("kicker", ""), (92,), 600)
        draw_centered(d, text, (108, 96, 84, 72, 64), H / 2 + 120, max_h=800)
    elif kind == "end":
        bottom = draw_centered(d, text, (104, 92, 80, 68), H / 2 - 40, max_h=500)
        if scene.get("sub"):
            draw_centered(d, scene["sub"], (60, 52, 44), bottom + 110, max_h=300)
    if footer:
        draw_centered(d, footer, (38,), H - 215, max_h=100, shadow=False)
    # progress bar
    d.rectangle((80, H - 140, W - 80, H - 120), fill=tuple(max(0, c - 70) for c in color))
    d.rectangle((80, H - 140, 80 + int((W - 160) * progress), H - 120), fill=WHITE)
    img.save(path)


# ---------------------------------------------------------------- scenes and rendering

def caption_scenes(chunks, durations):
    return [{"kind": "caption", "text": c, "seconds": s} for c, s in zip(chunks, durations)]


def quiz_scenes(question, answer, q_seconds, a_seconds, pause=5):
    """Quiz card while the question is read, a 5-4-3-2-1 countdown, then the answer card."""
    pause = max(1, int(pause))
    scenes = [{"kind": "quiz", "kicker": "QUIZ TIME!", "text": question, "seconds": q_seconds,
               "color": (171, 71, 188)}]
    for k in range(pause, 0, -1):
        scenes.append({"kind": "count", "kicker": "THINK...", "text": str(k), "seconds": 1.0,
                       "color": COUNT_COLORS[(pause - k) % len(COUNT_COLORS)]})
    if answer:
        scenes.append({"kind": "answer", "kicker": "THE ANSWER", "text": answer, "seconds": a_seconds,
                       "color": (102, 187, 106)})
    return scenes


def end_scene(text, sub, seconds):
    return {"kind": "end", "text": text, "sub": sub, "seconds": seconds, "color": PALETTE[0]}


def render(title, scenes, audio, out, footer=""):
    """Draw every scene, then have ffmpeg stitch frames and narration into an H.264/AAC MP4.
    The audio is padded with silence (or cut) to match the total length of the scenes."""
    need_pillow()
    total = sum(s["seconds"] for s in scenes)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        concat, done, caption_no, frame = [], 0.0, 0, None
        for i, scene in enumerate(scenes):
            done += scene["seconds"]
            color = scene.get("color")
            if color is None:
                color = PALETTE[caption_no % len(PALETTE)]
            if scene.get("kind", "caption") == "caption":
                caption_no += 1
            frame = tmp / f"f{i:03d}.png"
            draw_frame(frame, title, scene, color, done / total, footer)
            concat += [f"file '{frame.as_posix()}'", f"duration {scene['seconds']:.3f}"]
        concat.append(f"file '{frame.as_posix()}'")  # concat demuxer quirk: repeat the last frame
        listing = tmp / "list.txt"
        listing.write_text("\n".join(concat))
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
            "-i", str(audio), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
            "-c:a", "aac", "-b:a", "160k", "-af", "apad", "-t", f"{total:.3f}",
            "-movflags", "+faststart", str(out)])
    return total


def build(day, audio, out, script, text_override=None, end_card=False, min_seconds=0, footer=""):
    info = read_day(script, day)
    narration = text_override or f"{info['hook']} {info['voiceover']}"
    chunks = chunk_text(narration)
    total_s = audio_seconds(audio)
    words = [max(1, len(c.split())) for c in chunks]
    scale = total_s / sum(words)
    scenes = caption_scenes(chunks, [n * scale for n in words])
    if end_card:
        text, sub = end_card_text(script, day)
        scenes.append(end_scene(text, sub, end_card_seconds(total_s, min_seconds=min_seconds)))
    length = render(info["title"], scenes, audio, out, footer)
    print(f"Day {day}: {out} ({length:.0f}s, {len(scenes)} cards)")
    if length < 61:
        print(f"  Note: {length:.0f}s is under 61s. TikTok Creator Rewards counts only videos over one minute.")


def main():
    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        sys.exit("ffmpeg and ffprobe must be installed and on your PATH.")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--day", type=int, help="day number from the script file (1-14)")
    p.add_argument("--audio", help="narration audio file for --day")
    p.add_argument("--out", help="output mp4 for --day")
    p.add_argument("--all", action="store_true", help="build every day that has dayNN.mp3 in --audio-dir")
    p.add_argument("--audio-dir", default="narration")
    p.add_argument("--out-dir", default="videos")
    p.add_argument("--script", default=str(SCRIPT_DEFAULT))
    p.add_argument("--text-file", help="exact narration text, if the audio differs from the script")
    p.add_argument("--end-card", action="store_true", help="add a short follow card at the end")
    p.add_argument("--min-seconds", type=float, default=0, help="stretch the end card so the video reaches this length")
    p.add_argument("--footer", default="", help="small credit line, e.g. 'AI voice by ElevenLabs'")
    a = p.parse_args()
    override = Path(a.text_file).read_text(encoding="utf-8") if a.text_file else None
    extra = {"end_card": a.end_card or a.min_seconds > 0, "min_seconds": a.min_seconds, "footer": a.footer}
    if a.all:
        found = False
        for day in range(1, 15):
            for ext in ("mp3", "wav", "m4a"):
                audio = Path(a.audio_dir) / f"day{day:02d}.{ext}"
                if audio.exists():
                    build(day, audio, Path(a.out_dir) / f"day{day:02d}.mp4", a.script, override, **extra)
                    found = True
                    break
        if not found:
            sys.exit(f"No dayNN.mp3 files found in {a.audio_dir}")
    elif a.day and a.audio and a.out:
        build(a.day, a.audio, a.out, a.script, override, **extra)
    else:
        p.error("give --day, --audio and --out, or use --all")


if __name__ == "__main__":
    main()
