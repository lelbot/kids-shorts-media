"""Check the narration as viewers will hear it: in the finished videos, under the music.

    python zuzu/src/qa_final_mix.py

1. Every finished video in zuzu/videos is transcribed by two speech recognisers (faster-whisper small.en and
   medium.en) with word times. The words heard during each narration cue are compared with the line in
   zuzu/posts/zuzu-NN.json. A line both recognisers miss is a real problem; a line one of them misses is worth a listen.
2. The line "Six." in video 8 was misheard in every earlier take, so this also makes a few new takes with Kokoro
   (same voice) and tests every take, old and new, alone and in context ("Five!  Six.  Seven.").
Writes zuzu/qa/mix-check.json, zuzu/qa/six-check.json and the new takes in zuzu/qa/six/.
Run by the "Check Zuzu final mix" Action. Needs faster-whisper, ffmpeg, and for step 2 kokoro and soundfile.
"""
import difflib, json, pathlib, re, subprocess, sys, tempfile
import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[2]
QA = ROOT / "zuzu" / "qa"
CLIPS = ROOT / "zuzu" / "voice" / "clips"
NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven",
       "8": "eight", "9": "nine", "10": "ten"}
SR = 16000


def norm(s):
    s = s.lower().replace("-", " ").replace("’", "'")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    return [NUM.get(w, w) for w in s.split()]


def score(expected, heard):
    a, b = norm(expected), norm(heard)
    return round(difflib.SequenceMatcher(None, a, b).ratio(), 2) if a else 1.0


def audio_of(path, start=None, end=None):
    cmd = ["ffmpeg", "-v", "error"]
    if start is not None:
        cmd += ["-ss", f"{start:.3f}"]
    cmd += ["-i", str(path)]
    if end is not None:
        cmd += ["-t", f"{end - (start or 0):.3f}"]
    cmd += ["-vn", "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()


def words_of(model, audio):
    segs, _ = model.transcribe(audio, language="en", beam_size=5, word_timestamps=True, vad_filter=False,
                               condition_on_previous_text=False)
    out = []
    for s in segs:
        for w in (s.words or []):
            out.append((float(w.start), float(w.end), w.word.strip()))
    return out


def text_of(model, audio):
    segs, _ = model.transcribe(audio, language="en", beam_size=5, vad_filter=False, condition_on_previous_text=False)
    return " ".join(s.text.strip() for s in segs).strip()


def check_videos(models):
    report, problems = {}, []
    for post in sorted((ROOT / "zuzu" / "posts").glob("zuzu-*.json")):
        man = json.loads(post.read_text())
        video = ROOT / man["video"]
        if not video.exists():
            continue
        cues, dur = man["voice_cues"], float(man["seconds"])
        audio = audio_of(video)
        heard_by = {name: words_of(m, audio) for name, m in models.items()}
        lines = []
        for i, (t, text) in enumerate(cues):
            lo = t - 0.15
            hi = (cues[i + 1][0] if i + 1 < len(cues) else dur) - 0.02
            row = {"t": t, "expected": text}
            for name, words in heard_by.items():
                got = " ".join(w for s, e, w in words if lo <= (s + e) / 2 < hi)
                row[name] = {"heard": got, "score": score(text, got)}
            fails = [n for n in models if row[n]["score"] < 0.75]
            row["verdict"] = "ok" if not fails else ("missed by both" if len(fails) == len(models) else "missed by " + fails[0])
            lines.append(row)
            if fails:
                problems.append(f"{man['id']} {t:5.2f}s {text!r}: " + "; ".join(f"{n} heard {row[n]['heard']!r}" for n in models))
        full = " ".join(c[1] for c in cues)
        whole = {n: score(full, " ".join(w for _, _, w in ws)) for n, ws in heard_by.items()}
        report[man["id"]] = {"whole_video_score": whole, "lines": lines}
        print(f"{man['id']}: whole-video match " + ", ".join(f"{n} {v:.2f}" for n, v in whole.items()), flush=True)
        for r in lines:
            if r["verdict"] != "ok":
                print(f"   {r['t']:5.2f}s {r['verdict']:>18}  {r['expected']!r}  " +
                      "  ".join(f"{n}: {r[n]['heard']!r}" for n in models), flush=True)
    return report, problems


def make_six_takes():
    """New takes of 'Six' with the same voice. Returns {name: path}."""
    out = QA / "six"
    out.mkdir(parents=True, exist_ok=True)
    takes = {}
    try:
        import soundfile as sf
        from kokoro import KPipeline
    except Exception as e:
        print("kokoro not available, no new takes:", repr(e))
        return takes
    pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    plans = [
        ("qa-text-slow", "Six!", 0.85, "text"),
        ("qa-text-period-slow", "Six.", 0.85, "text"),
        ("qa-ipa-link", "[Six](/sˈɪks/)!", 0.9, "text"),
        ("qa-ipa-link-slow", "[Six](/sˈɪks/).", 0.8, "text"),
        ("qa-tokens", "sˈɪks!", 0.9, "tokens"),
        ("qa-tokens-slow", "sˈɪks.", 0.8, "tokens"),
    ]
    for name, text, speed, how in plans:
        try:
            parts = []
            gen = pipe.generate_from_tokens(text, voice="af_heart", speed=speed) if how == "tokens" else \
                pipe(text, voice="af_heart", speed=speed)
            for r in gen:
                a = r.audio if hasattr(r, "audio") else r[2]
                if a is not None:
                    a = a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)
                    parts.append(a.astype(np.float32).reshape(-1))
            if not parts:
                raise RuntimeError("no audio")
            p = out / f"zuzu-08-06-{name}.flac"
            sf.write(str(p), np.concatenate(parts), 24000, subtype="PCM_16")
            takes[name] = p
            print(f"made {p.name} from {text!r} speed {speed}", flush=True)
        except Exception as e:
            print(f"could not make {name}: {e!r}", flush=True)
    return takes


def check_six(models):
    takes = {p.stem.replace("zuzu-08-06", "take") or "take": p for p in sorted(CLIPS.glob("zuzu-08-06*.flac"))}
    takes.update({f"take-{k}": v for k, v in make_six_takes().items()})
    five, seven = audio_of(CLIPS / "zuzu-08-05.flac"), audio_of(CLIPS / "zuzu-08-07.flac")
    gap = np.zeros(int(0.45 * SR), np.float32)
    res = {}
    for name, path in takes.items():
        alone = audio_of(path)
        ctx = np.concatenate([gap, five, gap, alone, gap, seven, gap])
        row = {"file": str(path.relative_to(ROOT))}
        ok_all = True
        for mname, m in models.items():
            a, c = text_of(m, alone), text_of(m, ctx)
            cn = norm(c)
            in_order = "six" in cn and "five" in cn and "seven" in cn and cn.index("five") < cn.index("six") < cn.index("seven")
            bad = any(w.startswith("sex") for w in norm(a) + cn)
            row[mname] = {"alone": a, "in_context": c, "six_heard_in_context": in_order, "heard_sex": bad}
            ok_all = ok_all and in_order and not bad and "six" in norm(a)
        row["passes_all"] = ok_all
        res[name] = row
        print(f"{name:28} pass={ok_all}  " + "  ".join(
            f"{m}: alone {row[m]['alone']!r} / context {row[m]['in_context']!r}" for m in models), flush=True)
    return res


def main():
    from faster_whisper import WhisperModel
    models = {n: WhisperModel(n, device="cpu", compute_type="int8") for n in ("small.en", "medium.en")}
    QA.mkdir(parents=True, exist_ok=True)
    report, problems = check_videos(models)
    (QA / "mix-check.json").write_text(json.dumps(
        {"models": list(models), "problems": problems, "videos": report}, indent=1) + "\n")
    six = check_six(models)
    (QA / "six-check.json").write_text(json.dumps(six, indent=1) + "\n")
    print(f"{len(problems)} lines flagged in the finished videos")


if __name__ == "__main__":
    main()
