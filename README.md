# kids-shorts-media
Public media host for the "Curious Why" kids Shorts. It also makes the videos by itself, once a day.

## How it runs by itself

1. **Every morning** (7:17 AM Central) a GitHub Actions workflow, `.github/workflows/daily-short.yml`, runs `tools/daily_short.py`. It takes the next day from `scripts/curious-why-14-day-batch.md`, has ElevenLabs read it aloud, and builds a 1080x1920 captioned video with a quiz countdown and an end card. The video is saved in `videos/`, with the narration in `narration/` and the post details in `posts/dayNN.json`.
2. **Every afternoon** a scheduled Claude task finds the new video, checks its public link, and queues it in Buffer: TikTok at 4:30 PM Central and YouTube Shorts at 6:00 PM Central.

## One-time setup

1. Create an ElevenLabs API key (elevenlabs.io, Developers, API Keys). Leave text-to-speech allowed. If you limit the key, also allow reading voices and reading the user.
2. In this repo open **Settings, Secrets and variables, Actions, New repository secret**. Name it `ELEVENLABS_API_KEY` and paste the key.

That is all. The first run after the secret exists makes Day 1.

Optional repository variables (same page, "Variables" tab): `ELEVENLABS_VOICE_ID` (use one specific voice), `ELEVENLABS_MODEL` (`eleven_multilingual_v2` or the cheaper `eleven_flash_v2_5`), `ELEVENLABS_SPEED` (0.7 to 1.2, default 0.92), `MIN_SECONDS` (default 61, `0` turns the end-card stretch off), `ELEVENLABS_PAID_PLAN` (only used if the key cannot read the plan: `1`, the default, means a paid plan and no credit line; `0` keeps the "AI voice by ElevenLabs" line).

## Run it right now

- **Actions tab, Daily short, Run workflow.** Leave the day empty for the next missing day, or type a number to remake that day (tick "force" to remake an existing one).
- Or change anything in `run-now/trigger.txt` and push.

The workflow makes at most one new day per calendar day, so extra runs are harmless.

## Credits and plan notes

- The ElevenLabs account is on the **Starter** plan (checked Dec 7, 2026: 39,074 credits this month). Starter allows commercial use and needs no credit line, so videos carry none. The tool reads the plan on every run; if it ever reads a free plan it puts the "AI voice by ElevenLabs" line back on its own.
- A day costs about 700 to 750 credits (one per character): the narration, the quiz question, the answer with a word of praise, and the closing line. All 14 days is about 9,700 credits, a quarter of the month. If credits ever run short, the tool switches to the cheaper model on its own and says so in the run log.
- Narration is saved, so remaking a video never spends credits again.

## Files

| Path | What it is |
| --- | --- |
| `scripts/curious-why-14-day-batch.md` | The 14 scripts (hook, voiceover, quiz, caption) |
| `tools/daily_short.py` | Picks the next day, gets narration from ElevenLabs, builds the video and post details |
| `tools/make_video.py` | Draws the caption, quiz and end cards and stitches the video with ffmpeg |
| `tools/commit_and_push.sh` | Saves the results to the repo from the workflow |
| `videos/dayNN.mp4` | The finished videos (public links used by Buffer) |
| `posts/dayNN.json` | Captions, YouTube title and description, and the verified public video link |
| `narration/` | Saved narration audio and word timing |
| `state/` | The chosen voice and a log of what was made |

## Make a video from your own narration

`tools/make_video.py` also works on its own. It turns a narration audio file and a day from the script file into a captioned MP4.

Needs Python 3, Pillow (`pip install pillow`) and ffmpeg.

```
# one day
python3 tools/make_video.py --day 1 --audio narration/day01.mp3 --out videos/day01.mp4

# every day that has narration/dayNN.mp3
python3 tools/make_video.py --all --audio-dir narration --out-dir videos

# with an end card stretched toward one minute and a credit line
python3 tools/make_video.py --day 1 --audio narration/day01.mp3 --out videos/day01.mp4 --end-card --min-seconds 61 --footer "AI voice by ElevenLabs"
```

Caption timing here is an estimate from word counts. If your audio reads something different from the script, pass the exact words with `--text-file`. Keep narration over 61 seconds for TikTok Creator Rewards; the tool warns when it is shorter.
