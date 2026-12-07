#!/usr/bin/env python3
"""Turn a narration audio file plus a "Curious Why" script into a vertical captioned video.

Usage (one day):
    python3 tools/make_video.py --day 1 --audio narration/day01.mp3 --out videos/day01.mp4

Usage (every day that has audio, files named day01.mp3, day02.mp3, ...):
    python3 tools/make_video.py --all --audio-dir narration --out-dir videos

Needs: python3, Pillow (pip install pillow) and ffmpeg on your PATH.

How it works: the day's hook and voiceover are split into short caption chunks, each chunk
gets a share of the audio length in proportion to its word count, and each chunk is drawn as a
bright 1080x1920 frame. ffmpeg stitches the frames and the narration into an H.264 MP4.
Caption timing is an estimate, so listen once and use --text-file if your audio says
something different from the script.
"""
import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
PALETTE = [
    (255, 196, 61),   # sunny yellow
    (66, 165, 245),   # sky blue
    (102, 187, 106),  # leaf green
    (255, 112, 67),   # orange
    (171, 71, 188),   # purple
    (38, 198, 218),   # teal
]
FONT_CANDIDATES = [
    "/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf",
    "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
    "C:/Windows/Fonts/arialbd.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
]
SCRIPT_DEFAULT = Path(__file__).resolve().parent.parent / "scripts" / "curious-why-14-day-batch.md"


def load_font(size):
    for path in FONT_CANDIDATES:
        if Path(path).exists():
            return ImageFont.truetype(path, size)
    sys.exit("No bold font found. Edit FONT_CANDIDATES in tools/make_video.py to point at one.")


def parse_day(script_path, day):
    """Return (title, hook, voiceover, caption) for one day of the script file."""
    text = Path(script_path).read_text(encoding="utf-8")
    parts = re.split(r"^### Day (\d+): ", text, flags=re.M)
    # parts = [preamble, "1", "title...body", "2", ...]
    for i in range(1, len(parts), 2):
        if int(parts[i]) == day:
            title, _, body = parts[i + 1].partition("\n")

            def field(name):
                m = re.search(r"\*\*" + name + r"[^*]*\*\*\s*(.+)", body)
                return m.group(1).strip().strip('"') if m else ""

            return title.strip(), field("Hook:"), field("Voiceover:"), field("Caption:")
    sys.exit(f"Day {day} not found in {script_path}")


def chunk_text(text, max_words=7):
    sentences = re.split(r"(?<=[.!?:])\s+", text.strip())
    chunks = []
    for s in sentences:
        words = s.split()
        for i in range(0, len(words), max_words):
            chunks.append(" ".join(words[i:i + max_words]))
    # merge a tiny trailing chunk into the previous one
    merged = []
    for c in chunks:
        if merged and len(c.split()) <= 2:
            merged[-1] += " " + c
        else:
            merged.append(c)
    return merged


def audio_seconds(audio):
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=nw=1:nk=1", str(audio)], text=True)
    return float(out.strip())


def wrap(draw, text, font, max_width):
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= max_width:
            line = trial
        else:
            lines.append(line)
            line = word
    lines.append(line)
    return lines


def draw_frame(path, title, chunk, color, index, total):
    img = Image.new("RGB", (W, H), color)
    d = ImageDraw.Draw(img)
    # soft darker band at the bottom and a lighter circle for a friendly look
    d.ellipse((-300, -300, 700, 700), fill=tuple(min(255, c + 25) for c in color))
    d.ellipse((600, 1300, 1500, 2200), fill=tuple(max(0, c - 25) for c in color))
    title_font, body_font = load_font(54), load_font(96)
    for k, line in enumerate(wrap(d, title, title_font, W - 160)):
        d.text((80, 110 + k * 70), line, font=title_font, fill=(255, 255, 255))
    lines = wrap(d, chunk, body_font, W - 160)
    line_h = 120
    y = (H - len(lines) * line_h) // 2
    for line in lines:
        x = (W - d.textlength(line, font=body_font)) // 2
        d.text((x + 5, y + 5), line, font=body_font, fill=(0, 0, 0))  # shadow
        d.text((x, y), line, font=body_font, fill=(255, 255, 255))
        y += line_h
    # progress bar
    d.rectangle((80, H - 140, W - 80, H - 120), fill=tuple(max(0, c - 70) for c in color))
    d.rectangle((80, H - 140, 80 + int((W - 160) * (index + 1) / total), H - 120), fill=(255, 255, 255))
    img.save(path)


def build(day, audio, out, script, text_override=None):
    title, hook, voiceover, _caption = parse_day(script, day)
    narration = text_override or f"{hook} {voiceover}"
    chunks = chunk_text(narration)
    total_s = audio_seconds(audio)
    words = [max(1, len(c.split())) for c in chunks]
    scale = total_s / sum(words)
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        concat = []
        for i, (chunk, n) in enumerate(zip(chunks, words)):
            frame = tmp / f"f{i:03d}.png"
            draw_frame(frame, title, chunk, PALETTE[i % len(PALETTE)], i, len(chunks))
            concat += [f"file '{frame.as_posix()}'", f"duration {n * scale:.3f}"]
        concat.append(f"file '{(tmp / f'f{len(chunks) - 1:03d}.png').as_posix()}'")  # concat quirk
        listing = tmp / "list.txt"
        listing.write_text("\n".join(concat))
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        subprocess.check_call([
            "ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(listing),
            "-i", str(audio), "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-preset", "veryfast",
            "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", str(out)])
    print(f"Day {day}: {out} ({total_s:.0f}s, {len(chunks)} caption cards)")
    if total_s < 61:
        print(f"  Note: {total_s:.0f}s is under 61s. TikTok Creator Rewards counts only videos over one minute.")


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
    a = p.parse_args()
    override = Path(a.text_file).read_text(encoding="utf-8") if a.text_file else None
    if a.all:
        found = False
        for day in range(1, 15):
            for ext in ("mp3", "wav", "m4a"):
                audio = Path(a.audio_dir) / f"day{day:02d}.{ext}"
                if audio.exists():
                    build(day, audio, Path(a.out_dir) / f"day{day:02d}.mp4", a.script, override)
                    found = True
                    break
        if not found:
            sys.exit(f"No dayNN.mp3 files found in {a.audio_dir}")
    elif a.day and a.audio and a.out:
        build(a.day, a.audio, a.out, a.script, override)
    else:
        p.error("give --day, --audio and --out, or use --all")


if __name__ == "__main__":
    main()
