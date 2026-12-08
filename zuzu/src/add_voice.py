"""Mix the narration clips into one Zuzu short.

    python3 -I add_voice.py 7 [--bed-dir DIR] [--video-dir DIR] [--out DIR]

For video NN it reads the narration cues from zuzu/posts/zuzu-NN.json and the clips from zuzu/voice/clips/,
takes the music and effects track DIR/vNN.wav that the video script wrote when it rendered, lowers that track
while someone is speaking, adds the voice, and puts the result under the existing picture without re-encoding it.
Each clip is placed at its cue time; a clip that would run into the next cue is sped up a little (at most 20 percent),
and if it still does not fit it starts a little late. A table of what was done is printed.
Needs numpy and ffmpeg.
"""
import argparse, glob, json, os, pathlib, subprocess, sys, wave
import numpy as np

SR = 44100
ROOT = pathlib.Path(__file__).resolve().parents[2]
VOICE_RMS_DB = -20.0      # loudness of the speech before the final loudness step
DUCK_DB = 7.0             # least the music and effects drop under speech
TARGET_ABOVE_DB = 9.0     # how far above the music the speech should sit; the drop deepens (to 14 dB) until it does
MAX_TEMPO = 1.2
GAP = 0.06                # quiet gap kept between two clips


def decode(path, tempo=1.0):
    cmd = ["ffmpeg", "-v", "error", "-i", str(path)]
    if abs(tempo - 1.0) > 0.005:
        cmd += ["-af", f"atempo={tempo:.4f}"]
    cmd += ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def trim(x):
    """Cut the silence Kokoro leaves around a clip and fade the edges so nothing clicks."""
    a = np.abs(x)
    if a.size == 0 or a.max() <= 0:
        return x
    loud = np.where(a > a.max() * 0.012)[0]
    lo, hi = max(loud[0] - int(0.02 * SR), 0), min(loud[-1] + int(0.07 * SR), x.size)
    y = x[lo:hi].copy()
    n = min(int(0.008 * SR), y.size // 2)
    if n:
        ramp = np.linspace(0, 1, n, dtype=np.float32)
        y[:n] *= ramp
        y[-n:] *= ramp[::-1]
    return y


def level(x):
    """Bring a clip to the same speech loudness, with a cap so short words are not shouted."""
    act = x[np.abs(x) > np.abs(x).max() * 0.08]
    rms = float(np.sqrt(np.mean(act ** 2))) if act.size else 1.0
    gain = 10 ** (VOICE_RMS_DB / 20) / max(rms, 1e-6)
    gain = float(np.clip(gain, 0.35, 3.0))
    peak = float(np.abs(x).max()) * gain
    if peak > 0.85:
        gain *= 0.85 / peak
    return x * gain


def read_wav(path):
    with wave.open(str(path), "rb") as w:
        assert w.getframerate() == SR and w.getsampwidth() == 2, "expected a 44.1 kHz 16-bit track"
        ch = w.getnchannels()
        data = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
    return data.reshape(-1, ch) if ch > 1 else np.stack([data, data], 1)


def write_wav(path, x):
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x, -1, 1) * 32767).astype(np.int16).tobytes())


def duck_curve(voice, n, duck_db=DUCK_DB):
    """1.0 where nobody speaks, down to the duck level while someone does, with soft edges."""
    ctl = 1000
    env = np.abs(voice)
    env = np.convolve(env, np.ones(int(0.03 * SR)) / int(0.03 * SR), mode="same")
    active = np.array([env[i * SR // ctl:(i + 1) * SR // ctl].max() if i * SR // ctl < env.size else 0 for i in range(n * ctl // SR + 2)]) > 0.012
    k = int(0.18 * ctl)
    held = np.convolve(active.astype(np.float32), np.ones(k), mode="same") > 0
    hann = np.hanning(int(0.24 * ctl)); hann /= hann.sum()
    smooth = np.clip(np.convolve(held.astype(np.float32), hann, mode="same"), 0, 1)
    full = np.interp(np.arange(n) / SR, np.arange(smooth.size) / ctl, smooth)
    return 1.0 - (1.0 - 10 ** (-duck_db / 20)) * full


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("number", type=int)
    ap.add_argument("--bed-dir", default=os.environ.get("ZUZU_OUT", "/home/claude/out"))
    ap.add_argument("--video-dir", default=str(ROOT / "zuzu" / "videos"))
    ap.add_argument("--out", default=os.environ.get("ZUZU_OUT", "/home/claude/out") + "/voiced")
    a = ap.parse_args()
    nn = f"{a.number:02d}"
    man = json.loads((ROOT / "zuzu" / "posts" / f"zuzu-{nn}.json").read_text())
    cues, dur = man["voice_cues"], float(man["seconds"])
    src = pathlib.Path(a.video_dir) / pathlib.Path(man["video"]).name
    bed = read_wav(pathlib.Path(a.bed_dir) / f"v{a.number}.wav")
    n = bed.shape[0]
    assert abs(n / SR - dur) < 0.1, f"music track is {n / SR:.2f}s but the video is {dur}s"
    voice = np.zeros(n, np.float32)
    prev_end, rows = 0.0, []
    pick_file = ROOT / "zuzu" / "voice" / "pick.json"      # {"zuzu-08-06": "zuzu-08-06-alt1"}: use another take of a line
    pick = json.loads(pick_file.read_text()) if pick_file.exists() else {}
    for i, (t, text) in enumerate(cues):
        name = f"zuzu-{nn}-{i:02d}"
        clip = ROOT / "zuzu" / "voice" / "clips" / f"{pick.get(name, name)}.flac"
        x = trim(decode(clip))
        d = x.size / SR
        start = max(t, prev_end + GAP)
        limit = (cues[i + 1][0] if i + 1 < len(cues) else dur - 0.15) - 0.05
        avail = max(limit - start, 0.3)
        tempo = min(d / avail, MAX_TEMPO) if d > avail else 1.0
        if tempo > 1.005:
            x = trim(decode(clip, tempo))
        x = level(x)
        s0 = int(start * SR)
        e0 = min(s0 + x.size, n)
        voice[s0:e0] += x[:e0 - s0]
        prev_end = start + x.size / SR
        rows.append((t, start, start - t, tempo, prev_end, text))
    print(f"zuzu-{nn}: {len(cues)} lines")
    for t, s, late, tempo, e, text in rows:
        flag = "  <-- late" if late > 0.35 else ("  <-- runs past the end" if e > dur else "")
        print(f"  cue {t:5.2f}  start {s:5.2f}  late {late:4.2f}  speed x{tempo:4.2f}  end {e:5.2f}  {text}{flag}")
    sel = np.abs(voice) > 0.01
    sp = float(np.sqrt(np.mean(voice[sel] ** 2))) if sel.any() else 0.0
    duck_db = DUCK_DB
    for _ in range(3):
        duck = duck_curve(voice, n, duck_db)
        mu = float(np.sqrt(np.mean((bed.mean(1) * duck)[sel] ** 2))) if sel.any() else 1e-6
        above = 20 * np.log10(max(sp, 1e-6) / max(mu, 1e-6))
        want = float(np.clip(duck_db + (TARGET_ABOVE_DB - above), DUCK_DB, 14.0))
        if abs(want - duck_db) < 0.3:
            break
        duck_db = want
    mix = bed * duck[:, None] + voice[:, None]
    print(f"  music drops {duck_db:.1f} dB under speech; speech is {above:.1f} dB above it")
    peak = float(np.abs(mix).max())
    if peak > 0.97:
        mix *= 0.97 / peak
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    wav = out / f"mix{nn}.wav"
    write_wav(wav, mix)
    final = out / src.name
    part = out / (src.stem + ".part.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(src), "-i", str(wav), "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-af", "loudnorm=I=-17:TP=-2:LRA=8", "-c:a", "aac", "-b:a", "128k", "-shortest",
                    "-movflags", "+faststart", str(part)], check=True)
    part.replace(final)
    print("wrote", final)


if __name__ == "__main__":
    main()
