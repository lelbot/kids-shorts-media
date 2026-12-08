"""Listen to every narration clip with a speech recogniser and compare what it hears with the line it was meant to say.

Reads zuzu/voice/lines.json and zuzu/voice/clips/*.flac, writes zuzu/voice/check.json.
A low score means a clip may be garbled or mispronounced and is worth a human listen. Run by the "Check Zuzu narration" Action.
Needs faster-whisper.
"""
import difflib, json, pathlib, re, sys
from faster_whisper import WhisperModel

ROOT = pathlib.Path(__file__).resolve().parents[2]
NUM = {"0": "zero", "1": "one", "2": "two", "3": "three", "4": "four", "5": "five", "6": "six", "7": "seven", "8": "eight", "9": "nine", "10": "ten"}


def norm(s):
    s = s.lower().replace("-", " ").replace("’", "'")
    s = re.sub(r"[^a-z0-9' ]+", " ", s)
    return [NUM.get(w, w) for w in s.split()]


def main():
    lines = json.loads((ROOT / "zuzu" / "voice" / "lines.json").read_text())
    model = WhisperModel("base.en", device="cpu", compute_type="int8")
    res, low = {}, []
    for ln in lines:
        path = ROOT / "zuzu" / "voice" / "clips" / f"{ln['file']}.flac"
        segs, _ = model.transcribe(str(path), language="en", beam_size=5, vad_filter=False, condition_on_previous_text=False)
        heard = " ".join(s.text.strip() for s in segs).strip()
        a, b = norm(ln["text"]), norm(heard)
        score = round(difflib.SequenceMatcher(None, a, b).ratio(), 2)
        res[ln["file"]] = {"expected": ln["text"], "heard": heard, "score": score}
        if score < 0.8:
            low.append(ln["file"])
        print(f"{score:4.2f}  {ln['file']}  expected: {ln['text']!r}  heard: {heard!r}", flush=True)
    out = {"model": "faster-whisper base.en", "clips": res, "below_0_8": low,
           "mean_score": round(sum(r["score"] for r in res.values()) / max(len(res), 1), 3)}
    (ROOT / "zuzu" / "voice" / "check.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(f"mean {out['mean_score']}, below 0.8: {len(low)}")


if __name__ == "__main__":
    main()
