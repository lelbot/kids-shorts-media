"""Make the narration clips for the Zuzu shorts with Kokoro-82M (Apache-2.0 licence, free, runs on a plain CPU).

Reads zuzu/voice/lines.json ([{"file": "zuzu-01-00", "text": "...", "say": "optional spelling or [word](/phonemes/) hint for the voice"}]) and writes one FLAC per line to
zuzu/voice/clips/ plus zuzu/voice/clips.json with the length of each clip.
Run by the "Make Zuzu narration" Action. Needs kokoro, soundfile, torch (CPU build) and espeak-ng.
"""
import json, pathlib, sys, time
import numpy as np
import soundfile as sf
from kokoro import KPipeline

ROOT = pathlib.Path(__file__).resolve().parents[2]
VOICE = "af_heart"      # warm US English female voice, the model card's top-rated one
SPEED = 0.95            # a little slower than normal for young listeners
SR = 24000


def to_numpy(a):
    return a.detach().cpu().numpy() if hasattr(a, "detach") else np.asarray(a)


def main():
    lines = json.loads((ROOT / "zuzu" / "voice" / "lines.json").read_text())
    out = ROOT / "zuzu" / "voice" / "clips"
    out.mkdir(parents=True, exist_ok=True)
    pipe = KPipeline(lang_code="a", repo_id="hexgrad/Kokoro-82M")
    info, failed = {}, []
    t0 = time.time()
    for ln in lines:
        target = out / f"{ln['file']}.flac"
        if target.exists():  # keep the take that is already there
            n = sf.info(str(target))
            info[ln["file"]] = {"seconds": round(n.frames / n.samplerate, 3), "text": ln["text"]}
            continue
        try:
            parts = []
            for r in pipe(ln.get("say", ln["text"]), voice=ln.get("voice", VOICE), speed=ln.get("speed", SPEED)):
                audio = r.audio if hasattr(r, "audio") else r[2]
                if audio is not None:
                    parts.append(to_numpy(audio).astype(np.float32).reshape(-1))
            if not parts:
                raise RuntimeError("no audio came back")
            wav = np.concatenate(parts)
            sf.write(str(target), wav, SR, subtype="PCM_16")
            info[ln["file"]] = {"seconds": round(len(wav) / SR, 3), "peak": round(float(np.abs(wav).max()), 3), "text": ln["text"]}
            print(f"{ln['file']}  {len(wav) / SR:5.2f}s  {ln['text']}", flush=True)
        except Exception as e:  # keep going so one bad line does not lose the rest
            failed.append(ln["file"])
            print(f"FAILED {ln['file']}: {e!r}", flush=True)
    (ROOT / "zuzu" / "voice" / "clips.json").write_text(json.dumps(
        {"voice": VOICE, "speed": SPEED, "sample_rate": SR, "clips": info}, indent=1, sort_keys=True) + "\n")
    print(f"{len(info)} clips, {len(failed)} failed, {time.time() - t0:.0f}s")
    if failed:
        sys.exit(1)


if __name__ == "__main__":
    main()
