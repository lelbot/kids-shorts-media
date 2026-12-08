#!/usr/bin/env python3
"""Make the next "Curious Why" short from start to finish, with no one at the keyboard.

    script day  ->  ElevenLabs narration  ->  captioned 1080x1920 video  ->  posts/dayNN.json

Run by .github/workflows/daily-short.yml once a day. A scheduled Claude task then queues each new
video in Buffer for TikTok and YouTube Shorts.

Usage:
    python3 tools/daily_short.py                  # make the next missing day (at most one per day)
    python3 tools/daily_short.py --day 3 --force  # (re)make a specific day
    python3 tools/daily_short.py --plan           # only say what would run (used by the workflow)
    python3 tools/daily_short.py --finalize       # after pushing, record each video's public URL

Needs: python3, Pillow, ffmpeg, and the ELEVENLABS_API_KEY environment variable.
Optional environment variables:
    ELEVENLABS_VOICE_ID   use this voice instead of picking a friendly built-in one
    ELEVENLABS_MODEL      auto (default), eleven_multilingual_v2, or eleven_flash_v2_5 (half the credits)
    ELEVENLABS_SPEED      speaking speed, 0.7 to 1.2 (default 0.92, a calm pace for kids)
    ELEVENLABS_PAID_PLAN  1 = the account is on a paid plan (Starter or higher), so no "AI voice by ElevenLabs"
                          credit line; 0 = keep it. Only used when the key cannot read the plan: a plan the
                          tool reads itself always wins, and a free plan always keeps the credit line.
    MIN_SECONDS           stretch the end card so videos clear one minute (default 61, 0 turns it off)

Narration is saved in narration/ (so a video can be rebuilt without spending credits again),
videos in videos/, post details in posts/, and the run log and chosen voice in state/.
"""
import argparse
import base64
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import make_video as mv  # noqa: E402

SCRIPT = mv.SCRIPT_DEFAULT
VIDEOS, NARRATION, POSTS, STATE = (ROOT / n for n in ("videos", "narration", "posts", "state"))
API_BASE = os.environ.get("ELEVENLABS_API_BASE", "https://api.elevenlabs.io").rstrip("/")
RAW_BASE = os.environ.get("HOSTING_RAW_BASE", "https://raw.githubusercontent.com").rstrip("/")
CDN_BASE = os.environ.get("HOSTING_CDN_BASE", "https://cdn.jsdelivr.net/gh").rstrip("/")
REPO = os.environ.get("GITHUB_REPOSITORY", "lelbot/kids-shorts-media")
USER_AGENT = "kids-shorts-media/1.0 (+https://github.com/lelbot/kids-shorts-media)"
SLEEP_SCALE = float(os.environ.get("RETRY_SLEEP_SCALE", "1"))

MODEL_BEST, MODEL_CHEAP = "eleven_multilingual_v2", "eleven_flash_v2_5"
# Friendly built-in ("premade") voices work on every plan, including free through the API.
VOICE_PREFERENCE = ["Matilda", "Jessica", "Sarah", "Alice", "Lily", "Laura", "Rachel"]
FALLBACK_VOICES = [("Rachel", "21m00Tcm4TlvDq8ikWAM"), ("Sarah", "EXAVITQu4vr4xnSDxMaL"),
                   ("George", "JBFqnCBsd6RMkjVDRZzb")]
GAP_AFTER_NARRATION, QUIZ_PAUSE, GAP_AFTER_ANSWER = 0.7, 5, 0.5
# Spoken after the quiz answer (one per day, in turn) and over the end card, to reward the guess and invite a replay.
PRAISE = ["Great job!", "You got it!", "Nice thinking!", "Super smart!", "Well done!"]
OUTRO_MORE, OUTRO_LAST = "Come back tomorrow and play again!", "Come back soon and play again!"


# ---------------------------------------------------------------- small helpers

def read_json(path, default):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return default


def write_json(path, obj):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def today_local():
    if os.environ.get("STUDIO_TODAY"):
        return os.environ["STUDIO_TODAY"]
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("America/Chicago")).date().isoformat()
    except Exception:
        return (datetime.now(timezone.utc) - timedelta(hours=6)).date().isoformat()


def annotate(level, title, message):
    if os.environ.get("GITHUB_ACTIONS"):
        print(f"::{level} title={title}::{message}")
    else:
        print(f"{level.upper()}: {title}: {message}")


def step_summary(markdown):
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            f.write(markdown.rstrip() + "\n")


def set_outputs(**values):
    path = os.environ.get("GITHUB_OUTPUT")
    if path:
        with open(path, "a", encoding="utf-8") as f:
            for k, v in values.items():
                f.write(f"{k}={v}\n")


class Fatal(Exception):
    """Something a person has to fix (bad key, no credits, blocked account)."""


# ---------------------------------------------------------------- ElevenLabs API

class ApiError(Exception):
    def __init__(self, status, code, message):
        super().__init__(f"HTTP {status} {code}: {message}")
        self.status, self.code, self.message = status, code, message


def parse_error(status, raw):
    code, message = "", raw[:300].decode("utf-8", "replace")
    try:
        detail = json.loads(raw).get("detail")
        if isinstance(detail, dict):
            code = str(detail.get("status") or detail.get("code") or "")
            message = str(detail.get("message") or message)
        elif isinstance(detail, list):
            message = "; ".join(str(x.get("msg", x)) if isinstance(x, dict) else str(x) for x in detail)
        elif isinstance(detail, str):
            message = detail
    except (ValueError, AttributeError):
        pass
    return ApiError(status, code, message)


def http(method, url, headers=None, body=None, timeout=180, tries=3):
    """One HTTP call. Retries network errors, 429 and 5xx; raises ApiError for everything else."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    hdrs = {"User-Agent": USER_AGENT, **(headers or {})}
    if data is not None:
        hdrs["Content-Type"] = "application/json"
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, headers=hdrs, method=method)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            err = parse_error(e.code, e.read())
            if e.code in (429, 500, 502, 503, 504) and attempt < tries - 1:
                time.sleep((3, 10)[attempt % 2] * SLEEP_SCALE)
                continue
            raise err
        except (urllib.error.URLError, TimeoutError, ConnectionError, OSError) as e:
            if attempt < tries - 1:
                time.sleep((3, 10)[attempt % 2] * SLEEP_SCALE)
                continue
            raise ApiError(0, "network", str(e))


def classify(e):
    """blocked / quota / auth / voice / other"""
    code, msg = (e.code or "").lower(), (e.message or "").lower()
    if "unusual_activity" in code or "unusual activity" in msg or "free tier usage disabled" in msg:
        return "blocked"
    if "quota" in code or "exceeds your quota" in msg or "not enough credits" in msg:
        return "quota"
    if e.status == 401 or code in ("invalid_api_key", "missing_permissions", "needs_authorization"):
        return "auth"
    if (e.status == 402 or "voice" in code or "paid_plan" in code or "payment_required" in code
            or "plan" in msg or "voice" in msg):
        return "voice"
    return "other"


def explain(e, kind):
    if kind == "blocked":
        return ("ElevenLabs blocked the request as 'unusual activity'. This happens when a free-plan key is used "
                "from a cloud server such as GitHub Actions. A paid plan (Starter is $5 a month) removes the "
                f"block, and the pipeline then works unchanged. Details: {e}")
    if kind == "quota":
        return f"ElevenLabs credits for this month are used up. They reset on your billing date. Details: {e}"
    if kind == "auth":
        return ("ElevenLabs rejected the API key. Check that the ELEVENLABS_API_KEY repository secret holds a "
                f"valid key with text-to-speech access. Details: {e}")
    return f"ElevenLabs request failed: {e}"


class Speaker:
    """Turns text into narration, falling back to other voices and the cheaper model when needed."""

    def __init__(self, key, speed, voices, models):
        self.key, self.speed = key, speed
        self.voices = list(voices)   # [(name, voice_id), ...] best first
        self.models = list(models)   # model ids, best first
        self.used = None             # (voice_name, voice_id, model_id) of the last success

    def _call(self, voice_id, model, text, align):
        body = {"text": text, "model_id": model}
        if abs(self.speed - 1.0) > 1e-6:
            body["voice_settings"] = {"speed": self.speed}
        suffix = "/with-timestamps" if align else ""
        url = f"{API_BASE}/v1/text-to-speech/{voice_id}{suffix}?output_format=mp3_44100_128"
        headers = {"xi-api-key": self.key, "Accept": "application/json" if align else "audio/mpeg"}
        try:
            _, _, raw = http("POST", url, headers, body)
        except ApiError as e:
            if e.status == 422 and "voice_settings" in body:  # an older API that does not know `speed`
                body.pop("voice_settings")
                self.speed = 1.0  # stop sending it for the remaining parts
                _, _, raw = http("POST", url, headers, body)
            else:
                raise
        if not align:
            return raw, None
        data = json.loads(raw)
        alignment = data.get("alignment") or data.get("normalized_alignment")
        if alignment:
            alignment = {"characters": "".join(alignment["characters"]),
                         "starts": [round(x, 3) for x in alignment["character_start_times_seconds"]],
                         "ends": [round(x, 3) for x in alignment["character_end_times_seconds"]]}
        return base64.b64decode(data["audio_base64"]), alignment

    def speak(self, text, align=True):
        last = None
        for model in list(self.models):
            for name, voice_id in list(self.voices):
                try:
                    try:
                        audio, alignment = self._call(voice_id, model, text, align)
                    except ApiError as e:
                        # The timing endpoint failed for a reason that is not about the key, credits or voice:
                        # fall back to plain audio, and caption timing will be estimated instead.
                        if align and classify(e) == "other":
                            print(f"  Timing endpoint failed ({e}); using plain audio.")
                            audio, alignment = self._call(voice_id, model, text, False)
                        else:
                            raise
                except ApiError as e:
                    last, kind = e, classify(e)
                    if kind in ("blocked", "auth"):
                        raise Fatal(explain(e, kind))
                    if kind == "quota":
                        self.models = [m for m in self.models if m != model]  # do not retry it for later parts
                        print(f"  Out of credits for {model}; "
                              + ("trying the cheaper model." if self.models else "no cheaper model left."))
                        break
                    if kind == "voice":
                        print(f"  Voice {name} ({voice_id}) is not usable here: {e}")
                        self.voices = [v for v in self.voices if v[1] != voice_id]
                        continue
                    raise Fatal(explain(e, kind))
                self.used = (name, voice_id, model)
                return audio, alignment
        if last is not None and classify(last) == "quota" or not self.models:
            raise Fatal(explain(last, "quota") if last else "ElevenLabs credits for this month are used up.")
        raise Fatal("No usable ElevenLabs voice was found. Set the ELEVENLABS_VOICE_ID variable to a voice "
                    f"your plan can use. Last error: {last}")


def list_voices(key):
    try:
        _, _, raw = http("GET", f"{API_BASE}/v1/voices", {"xi-api-key": key}, tries=2)
        return json.loads(raw).get("voices", [])
    except (ApiError, ValueError):
        return []


def candidate_voices(key, config):
    out = []
    if os.environ.get("ELEVENLABS_VOICE_ID", "").strip():
        out.append(("custom voice", os.environ["ELEVENLABS_VOICE_ID"].strip()))
    elif config.get("voice_id"):
        out.append((config.get("voice_name", "saved voice"), config["voice_id"]))
    premade = [v for v in list_voices(key) if v.get("category") == "premade"]

    def short(v):
        return (v.get("name") or "").split(" - ")[0].strip()

    ordered = [v for pref in VOICE_PREFERENCE for v in premade if short(v).lower() == pref.lower()]
    ordered += [v for v in premade if v not in ordered]
    out += [(short(v) or "voice", v["voice_id"]) for v in ordered]
    out += FALLBACK_VOICES
    seen, unique = set(), []
    for name, vid in out:
        if vid not in seen:
            seen.add(vid)
            unique.append((name, vid))
    return unique


def credits_left(key):
    """(credits remaining this month, plan tier), or (None, None) if the key may not read the account."""
    try:
        _, _, raw = http("GET", f"{API_BASE}/v1/user/subscription", {"xi-api-key": key}, tries=2)
        data = json.loads(raw)
        return int(data["character_limit"]) - int(data["character_count"]), data.get("tier")
    except (ApiError, ValueError, KeyError, TypeError):
        return None, None


def is_paid_plan(tier):
    """True on Starter or any higher plan. A free plan must show the ElevenLabs credit line, so a plan read
    from the account decides; ELEVENLABS_PAID_PLAN is only used when the key may not read the plan."""
    if tier:
        return str(tier).lower() != "free"
    return os.environ.get("ELEVENLABS_PAID_PLAN", "").strip() == "1"


def choose_models(config, left, remaining_chars):
    wanted = os.environ.get("ELEVENLABS_MODEL", "auto").strip() or "auto"
    if wanted != "auto":
        first = wanted
    elif config.get("model_id"):
        first = config["model_id"]
    elif left is not None and left < remaining_chars * 1.02:
        first = MODEL_CHEAP  # not enough credits for the best model on every remaining day
    else:
        first = MODEL_BEST
    return [first] + ([MODEL_CHEAP] if first != MODEL_CHEAP else [])


# ---------------------------------------------------------------- days, cache and audio

def made_days():
    return {int(m.group(1)) for p in POSTS.glob("day*.json") if (m := re.fullmatch(r"day(\d+)\.json", p.name))
            and (VIDEOS / f"day{int(m.group(1)):02d}.mp4").exists()}


def decide(day, force):
    """(day to make or None, reason)"""
    days = mv.list_days(SCRIPT)
    done = made_days()
    if day:
        if day not in days:
            return None, f"Day {day} is not in the script"
        if day in done and not force:
            return None, f"Day {day} already exists (use force to make it again)"
        return day, "requested"
    todo = [d for d in days if d not in done]
    if not todo:
        return None, "all days are made"
    if not force and any(e.get("date") == today_local() for e in read_json(STATE / "log.json", [])):
        return None, f"a video was already made today ({today_local()})"
    return todo[0], "next missing day"


def narration_parts(info, day):
    """The pieces read aloud: main narration, quiz question, answer with a little praise, and a closing line."""
    question, answer = mv.split_quiz(info["quiz"])
    parts = {"main": f"{info['hook']} {info['voiceover']}".strip()}
    if question:
        parts["q"] = question
    if answer:
        parts["a"] = f"{answer} {PRAISE[(day - 1) % len(PRAISE)]}"
    later = [d for d in mv.list_days(SCRIPT) if d > day]
    parts["outro"] = OUTRO_MORE if later else OUTRO_LAST
    return parts


def part_file(day, name):
    return NARRATION / f"day{day:02d}-{name}.mp3"


def load_cache(day, parts):
    meta = read_json(NARRATION / f"day{day:02d}.json", {})
    saved = meta.get("parts", {})
    return meta, {n: saved[n] for n, text in parts.items()
                  if n in saved and saved[n].get("text") == text and part_file(day, n).exists()}


def assemble_audio(items, out):
    """Join ("file", path) and ("silence", seconds) items into one mono mp3."""
    cmd = ["ffmpeg", "-y", "-v", "error"]
    for kind, value in items:
        if kind == "file":
            cmd += ["-i", str(value)]
        else:
            cmd += ["-f", "lavfi", "-t", f"{value:.3f}", "-i", "anullsrc=r=44100:cl=mono"]
    n = len(items)
    chains = ";".join(f"[{i}:a]aresample=44100,aformat=sample_fmts=fltp:channel_layouts=mono[a{i}]"
                      for i in range(n))
    joined = "".join(f"[a{i}]" for i in range(n))
    cmd += ["-filter_complex", f"{chains};{joined}concat=n={n}:v=0:a=1[out]", "-map", "[out]",
            "-c:a", "libmp3lame", "-b:a", "128k", str(out)]
    subprocess.check_call(cmd)


def caption_durations(text, chunks, alignment, total):
    """Seconds each caption chunk stays on screen, from ElevenLabs' per-character timing."""
    spans = mv.chunk_spans(text, chunks)
    if not spans or not alignment or not alignment.get("starts"):
        return None
    starts = alignment["starts"]
    exact = len(alignment.get("characters", "")) == len(text)

    def at(index):
        j = index if exact else round(index * (len(starts) - 1) / max(1, len(text) - 1))
        return starts[min(max(j, 0), len(starts) - 1)]

    marks = [0.0] + [at(s) for s, _ in spans[1:]] + [total]
    return mv.normalize_durations([marks[i + 1] - marks[i] for i in range(len(spans))], total)


def build_timeline(day, parts, files, alignments, min_seconds):
    """Scenes for the video plus the audio pieces (narration, quiz, silences) that go with them."""
    dur = {n: mv.audio_seconds(f) for n, f in files.items()}
    chunks = mv.chunk_text(parts["main"])
    caps = caption_durations(parts["main"], chunks, alignments.get("main"), dur["main"])
    exact = caps is not None
    if caps is None:
        words = [max(1, len(c.split())) for c in chunks]
        caps = [w * dur["main"] / sum(words) for w in words]
    caps[-1] += GAP_AFTER_NARRATION
    scenes = mv.caption_scenes(chunks, caps)
    audio = [("file", files["main"]), ("silence", GAP_AFTER_NARRATION)]
    content = dur["main"] + GAP_AFTER_NARRATION
    if "q" in parts:
        answer_s = dur.get("a", 0) + GAP_AFTER_ANSWER
        scenes += mv.quiz_scenes(parts["q"], parts.get("a", ""), dur["q"], answer_s, QUIZ_PAUSE)
        audio += [("file", files["q"]), ("silence", QUIZ_PAUSE)]
        content += dur["q"] + QUIZ_PAUSE
        if "a" in parts:
            audio += [("file", files["a"]), ("silence", GAP_AFTER_ANSWER)]
            content += answer_s
    text, sub = mv.end_card_text(SCRIPT, day)
    end_s = mv.end_card_seconds(content, min_seconds=min_seconds)
    if "outro" in parts:
        audio.append(("file", files["outro"]))   # read at the start of the end card
        end_s = max(end_s, dur["outro"] + 0.8)
    scenes.append(mv.end_scene(text, sub, end_s))
    return scenes, audio, content + end_s, exact


# ---------------------------------------------------------------- the daily run

def plan(args):
    day, why = decide(args.day, args.force)
    run = day is not None
    if run:
        info = mv.read_day(SCRIPT, day)
        _, cached = load_cache(day, narration_parts(info, day))
        have_key = bool(os.environ.get("ELEVENLABS_API_KEY", "").strip())
        if not have_key and len(cached) < len(narration_parts(info, day)):
            run = False
            why = "the ELEVENLABS_API_KEY secret is not set yet"
            annotate("warning", "ElevenLabs key missing",
                     "Add a repository secret named ELEVENLABS_API_KEY (Settings > Secrets and variables > Actions) "
                     "and the next run will make the next video.")
            step_summary("### Waiting for the ElevenLabs key\nAdd a repository secret named `ELEVENLABS_API_KEY`; "
                         "the next run will make the next video.")
    arg_text = (f"--day {day}" + (" --force" if args.force else "")) if run else ""
    print(f"Plan: {'make day ' + str(day) if run else 'nothing to do'} ({why})")
    set_outputs(run="true" if run else "false", day=day or "", args=arg_text)


def run(args):
    day, why = decide(args.day, args.force)
    if day is None:
        print(f"Nothing to make: {why}.")
        return
    key = os.environ.get("ELEVENLABS_API_KEY", "").strip()
    info = mv.read_day(SCRIPT, day)
    parts = narration_parts(info, day)
    meta, cached = load_cache(day, parts)
    config = read_json(STATE / "config.json", {})
    print(f"Making day {day}: {info['title']} ({why})")

    voice_used = (meta.get("voice_name"), meta.get("voice_id"), meta.get("model_id"))
    chars_spent, tier, left = 0, None, None
    missing = [n for n in parts if n not in cached]
    if missing:
        if not key:
            raise Fatal("ELEVENLABS_API_KEY is not set, and this day has no saved narration yet.")
        left, tier = credits_left(key)
        remaining_chars = sum(len(t) for d in mv.list_days(SCRIPT) if d not in made_days()
                              for t in narration_parts(mv.read_day(SCRIPT, d), d).values())
        models = choose_models(config, left, remaining_chars)
        speed = float(os.environ.get("ELEVENLABS_SPEED") or "0.92")
        speaker = Speaker(key, speed, candidate_voices(key, config), models)
        print(f"  Credits left this month: {left if left is not None else 'unknown'}; plan: {tier or 'unknown'}; "
              f"model: {models[0]}")
        saved = dict(meta.get("parts", {}))
        saved.update(cached)
        for name in missing:
            audio, alignment = speaker.speak(parts[name], align=(name == "main"))
            part_file(day, name).parent.mkdir(parents=True, exist_ok=True)
            part_file(day, name).write_bytes(audio)
            saved[name] = {"text": parts[name], "alignment": alignment}
            chars_spent += len(parts[name])
        voice_used = speaker.used
        meta = {"day": day, "voice_name": voice_used[0], "voice_id": voice_used[1], "model_id": voice_used[2],
                "speed": speed, "parts": saved}
        write_json(NARRATION / f"day{day:02d}.json", meta)
        # Remember the voice (and model) that worked so the whole series sounds the same.
        model_forced = os.environ.get("ELEVENLABS_MODEL", "auto") not in ("", "auto")
        write_json(STATE / "config.json", {
            "voice_name": voice_used[0], "voice_id": voice_used[1],
            "model_id": config.get("model_id", "") if model_forced else voice_used[2]})
    else:
        print("  Narration already saved; no credits spent.")

    files = {n: part_file(day, n) for n in parts}
    alignments = {n: meta.get("parts", {}).get(n, {}).get("alignment") for n in parts}
    if tier is None and key:
        _, tier = credits_left(key)
    paid_plan = is_paid_plan(tier)
    footer = "" if paid_plan else "AI voice by ElevenLabs"
    print(f"  Plan: {tier or 'not readable with this key'}; credit line: {'none (paid plan)' if paid_plan else footer}")
    min_seconds = float(os.environ.get("MIN_SECONDS") or "61")
    scenes, audio_items, total, exact_timing = build_timeline(day, parts, files, alignments, min_seconds)
    VIDEOS.mkdir(parents=True, exist_ok=True)
    out = VIDEOS / f"day{day:02d}.mp4"
    with tempfile.TemporaryDirectory() as tmp:
        mixed = Path(tmp) / "audio.mp3"
        assemble_audio(audio_items, mixed)
        seconds = mv.render(info["title"], scenes, mixed, out, footer)
    print(f"  Video: {out.relative_to(ROOT)} ({seconds:.0f}s, "
          f"{'exact' if exact_timing else 'estimated'} caption timing)")
    if seconds < 61:
        annotate("notice", "Under one minute", f"Day {day} is {seconds:.0f}s; TikTok Creator Rewards needs over 60s.")

    description = info["caption"] + "\n\nNew \"why\" every day. The narration is AI-generated."
    write_json(POSTS / f"day{day:02d}.json", {
        "day": day,
        "title": info["title"],
        "generated_on": today_local(),
        "video": f"videos/day{day:02d}.mp4",
        "video_seconds": round(seconds, 1),
        "tiktok": {"caption": info["caption"]},
        "youtube": {"title": info["title"][:100], "description": description, "category_id": "27",
                    "made_for_kids": True},
        "ai_generated": True,
        "voice": {"provider": "ElevenLabs", "name": voice_used[0], "voice_id": voice_used[1],
                  "model_id": voice_used[2]},
        "credit_line": footer,
        "elevenlabs_plan": tier or ("paid (from ELEVENLABS_PAID_PLAN)" if paid_plan else "unknown"),
    })
    log = [e for e in read_json(STATE / "log.json", []) if e.get("day") != day]
    log.append({"day": day, "date": today_local(), "made_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "voice": voice_used[0], "model": voice_used[2], "credits_spent": chars_spent,
                "credits_left_before": left, "plan": tier, "video_seconds": round(seconds, 1),
                "caption_timing": "exact" if exact_timing else "estimated"})
    write_json(STATE / "log.json", sorted(log, key=lambda e: e["day"]))
    step_summary(f"### Day {day}: {info['title']}\n- Video length: {seconds:.0f}s ({'exact' if exact_timing else 'estimated'} "
                 f"caption timing)\n- Voice: {voice_used[0]} on `{voice_used[2]}`; credits spent: {chars_spent}; "
                 f"credits left before: {left if left is not None else 'unknown'}")


# ---------------------------------------------------------------- hosting check

def probe(url):
    """Status, content type and size of a public URL, asking for one byte so no video is downloaded."""
    last = {"url": url, "status": 0, "content_type": "", "length": None, "error": ""}
    for attempt in range(4):
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Range": "bytes=0-0"})
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                length = None
                if r.headers.get("Content-Range", "").count("/"):
                    length = r.headers["Content-Range"].rsplit("/", 1)[1]
                elif r.headers.get("Content-Length"):
                    length = r.headers["Content-Length"]
                return {"url": url, "status": r.status, "content_type": r.headers.get("Content-Type", ""),
                        "length": int(length) if length and length.isdigit() else None, "error": ""}
        except urllib.error.HTTPError as e:
            last = {"url": url, "status": e.code, "content_type": e.headers.get("Content-Type", ""),
                    "length": None, "error": ""}
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last = {"url": url, "status": 0, "content_type": "", "length": None, "error": str(e)}
        time.sleep(4 * SLEEP_SCALE)
    return last


def finalize():
    """Find the commit each new video is in, test its public URLs, and record the best one."""
    changed = False
    for manifest_path in sorted(POSTS.glob("day*.json")):
        manifest = read_json(manifest_path, {})
        if manifest.get("hosting") or not manifest.get("video"):
            continue
        sha = subprocess.run(["git", "log", "-1", "--format=%H", "--", manifest["video"]], cwd=ROOT,
                             capture_output=True, text=True).stdout.strip()
        if not sha:
            print(f"{manifest_path.name}: video is not committed yet; skipping.")
            continue
        candidates = [f"{RAW_BASE}/{REPO}/{sha}/{manifest['video']}",
                      f"{CDN_BASE}/{REPO}@{sha}/{manifest['video']}"]
        checks = [probe(u) for u in candidates]
        good = [c for c in checks if c["status"] in (200, 206) and c["content_type"].lower().startswith("video/")]
        ok = [c for c in checks if c["status"] in (200, 206)]
        best = (good or ok or checks)[0]
        manifest["hosting"] = {"commit": sha, "url": best["url"],
                               "alternate_url": next((c["url"] for c in checks if c["url"] != best["url"]), ""),
                               "verified_video_content_type": bool(good), "checks": checks,
                               "checked_at": datetime.now(timezone.utc).isoformat(timespec="seconds")}
        write_json(manifest_path, manifest)
        changed = True
        for c in checks:
            print(f"{manifest_path.name}: {c['status']} {c['content_type'] or '-'} {c['length'] or '-'} bytes  {c['url']}")
        if not ok:
            annotate("warning", "Video URL not reachable", f"{manifest['video']} could not be fetched from "
                     "raw.githubusercontent.com or jsDelivr. The Buffer step will retry later.")
    set_outputs(changed="true" if changed else "false")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--day", type=int, help="make this day instead of the next missing one")
    p.add_argument("--force", action="store_true", help="ignore the once-a-day limit, or remake an existing day")
    p.add_argument("--plan", action="store_true", help="only report what would run")
    p.add_argument("--finalize", action="store_true", help="record each new video's public URL")
    a = p.parse_args()
    try:
        if a.plan:
            plan(a)
        elif a.finalize:
            finalize()
        else:
            for tool in ("ffmpeg", "ffprobe"):
                if not shutil.which(tool):
                    raise Fatal(f"{tool} must be installed and on your PATH.")
            run(a)
    except Fatal as e:
        annotate("error", "Daily short stopped", str(e))
        step_summary(f"### Daily short stopped\n{e}")
        sys.exit(2)


if __name__ == "__main__":
    main()
