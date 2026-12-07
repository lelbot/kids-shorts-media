#!/usr/bin/env python3
"""A stand-in for the ElevenLabs API (and two static video hosts) so the daily pipeline can be tested
without an API key or spending credits.

    python3 tests/stub_elevenlabs.py PORT [MODE]

MODE: normal (default), library, no_timestamps, quota, quota_all, blocked, no_speed, raw_octet, missing.
The voice is a plain tone with realistic timing; set STUB_LOG, STUB_USED, STUB_LIMIT or STUB_TIER to change
what it records and reports. tests/smoke.sh runs the whole pipeline against it.
"""
import base64, json, os, subprocess, sys, tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

MODE = sys.argv[2] if len(sys.argv) > 2 else "normal"
PORT = int(sys.argv[1])
LOG = os.environ.get("STUB_LOG", os.path.join(tempfile.gettempdir(), "stub-requests.jsonl"))
USED = int(os.environ.get("STUB_USED", "711"))
LIMIT = int(os.environ.get("STUB_LIMIT", "10000"))
TIER = os.environ.get("STUB_TIER", "free")
VOICES = [
    {"voice_id": "LIBVOICE", "name": "Wren - library voice", "category": "professional"},
    {"voice_id": "SARAHID", "name": "Sarah", "category": "premade"},
    {"voice_id": "MATILDAID", "name": "Matilda - Knowledgable, Professional", "category": "premade"},
    {"voice_id": "ROGERID", "name": "Roger", "category": "premade"},
]

def make_mp3(seconds):
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f:
        path = f.name
    subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i",
                           f"sine=frequency=220:duration={seconds:.3f}", "-ac", "1", "-ar", "44100",
                           "-b:a", "128k", path])
    data = open(path, "rb").read(); os.unlink(path); return data

def timing(text, speed):
    t, starts, ends = 0.0, [], []
    for ch in text:
        d = 1 / (14.3 * speed)
        starts.append(round(t, 3)); t += d; ends.append(round(t, 3))
        if ch in ".!?:": t += 0.35
    return t, starts, ends

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, code, body, ctype="application/json", extra=None):
        if isinstance(body, (dict, list)): body = json.dumps(body).encode()
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        for k, v in (extra or {}).items(): self.send_header(k, v)
        self.end_headers(); self.wfile.write(body)
    def record(self, **kw):
        with open(LOG, "a") as f: f.write(json.dumps({"path": self.path, **kw}) + "\n")
    def do_GET(self):
        if self.path.startswith("/raw/") or self.path.startswith("/cdn/"):
            ctype = "application/octet-stream" if (self.path.startswith("/raw/") and MODE == "raw_octet") else "video/mp4"
            if MODE == "missing": return self.send(404, b"nope", "text/plain")
            body = b"\x00" * 5000
            rng = self.headers.get("Range")
            self.record(kind="host", range=rng)
            if rng: return self.send(206, body[:1], ctype, {"Content-Range": f"bytes 0-0/{len(body)}"})
            return self.send(200, body, ctype)
        key = self.headers.get("xi-api-key")
        self.record(kind="get", key=key)
        if key != "test-key": return self.send(401, {"detail": {"status": "invalid_api_key", "message": "Invalid API key"}})
        if self.path.startswith("/v1/voices"): return self.send(200, {"voices": VOICES})
        if self.path.startswith("/v1/user/subscription"):
            return self.send(200, {"tier": TIER, "character_count": USED, "character_limit": LIMIT})
        self.send(404, {"detail": "not found"})
    def do_POST(self):
        body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))) or b"{}")
        parts = self.path.split("?")[0].split("/")   # ['', 'v1', 'text-to-speech', voice, ('with-timestamps')]
        voice, stamped = parts[3], len(parts) > 4
        model = body.get("model_id"); speed = (body.get("voice_settings") or {}).get("speed", 1.0)
        key = self.headers.get("xi-api-key")
        self.record(kind="tts", voice=voice, model=model, speed=speed, chars=len(body["text"]), stamped=stamped, key=key,
                    ua=self.headers.get("User-Agent"))
        if MODE == "blocked": return self.send(401, {"detail": {"status": "detected_unusual_activity",
            "message": "Unusual activity detected. Free Tier usage disabled. If you are using proxy/VPN you might need to purchase a paid plan"}})
        if key != "test-key": return self.send(401, {"detail": {"status": "invalid_api_key", "message": "Invalid API key"}})
        if voice == "LIBVOICE" or (MODE == "library" and voice == "MATILDAID"):
            return self.send(402, {"detail": {"status": "payment_required", "message": "Library voices are not available for free users via the API"}})
        if MODE == "quota" and model == "eleven_multilingual_v2":
            return self.send(401, {"detail": {"status": "quota_exceeded", "message": "This request exceeds your quota of 10000."}})
        if MODE == "quota_all":
            return self.send(401, {"detail": {"status": "quota_exceeded", "message": "This request exceeds your quota of 10000."}})
        if MODE == "no_timestamps" and stamped:
            return self.send(500, {"detail": {"status": "internal", "message": "timestamps unavailable"}})
        if "speed" in str(body.get("voice_settings", "")) and MODE == "no_speed":
            return self.send(422, {"detail": [{"msg": "extra fields not permitted", "loc": ["voice_settings", "speed"]}]})
        total, starts, ends = timing(body["text"], speed)
        audio = make_mp3(total)
        if not stamped: return self.send(200, audio, "audio/mpeg")
        self.send(200, {"audio_base64": base64.b64encode(audio).decode(),
                        "alignment": {"characters": list(body["text"]), "character_start_times_seconds": starts, "character_end_times_seconds": ends},
                        "normalized_alignment": None})

ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
