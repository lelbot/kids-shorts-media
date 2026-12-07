#!/usr/bin/env bash
# Runs the whole daily pipeline against a fake ElevenLabs server and checks the video that comes out.
# Needs python3, Pillow, ffmpeg. Uses a throwaway copy of the repo, so nothing here is changed.
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
work="$(mktemp -d)"
trap 'kill "${stub_pid:-0}" 2>/dev/null || true; rm -rf "$work"' EXIT
(cd "$repo" && tar --exclude=.git -cf - .) | tar -xf - -C "$work"
rm -rf "$work"/videos "$work"/posts "$work"/state "$work"/narration

port=8761
STUB_LOG="$work/stub.log" python3 "$repo/tests/stub_elevenlabs.py" "$port" normal &
stub_pid=$!
for _ in $(seq 1 20); do
  curl -sf -H "xi-api-key: test-key" "http://127.0.0.1:$port/v1/voices" >/dev/null && break
  sleep 0.5
done

cd "$work"
export ELEVENLABS_API_BASE="http://127.0.0.1:$port" ELEVENLABS_API_KEY=test-key RETRY_SLEEP_SCALE=0
unset GITHUB_OUTPUT GITHUB_STEP_SUMMARY

echo "== plan"
STUDIO_TODAY=2030-01-01 python3 tools/daily_short.py --plan
echo "== make day 1"
STUDIO_TODAY=2030-01-01 python3 tools/daily_short.py
echo "== second run the same day must do nothing"
STUDIO_TODAY=2030-01-01 python3 tools/daily_short.py | tee second.txt
grep -q "already made today" second.txt
echo "== make day 2 the next morning"
STUDIO_TODAY=2030-01-02 python3 tools/daily_short.py

for day in 01 02; do
  info="$(ffprobe -v error -show_entries stream=codec_name,width,height -of csv=p=0 "videos/day$day.mp4" | tr '\n' ' ')"
  echo "day$day: $info"
  [[ "$info" == *"h264,1080,1920"* && "$info" == *"aac"* ]]
  secs="$(ffprobe -v error -show_entries format=duration -of default=nw=1:nk=1 "videos/day$day.mp4")"
  python3 -c "import sys; s = float('$secs'); print(f'  {s:.1f} seconds'); sys.exit(0 if 50 <= s <= 120 else 1)"
  python3 - "$day" <<'PY'
import json, sys
m = json.load(open(f"posts/day{sys.argv[1]}.json"))
assert m["video"] == f"videos/day{sys.argv[1]}.mp4" and m["tiktok"]["caption"] and m["youtube"]["title"]
assert m["youtube"]["made_for_kids"] is True and m["ai_generated"] is True
print("  post details ok:", m["youtube"]["title"])
PY
done
echo "Smoke test passed."
