# kids-shorts-media
Public media host for Buffer-scheduled kids Shorts videos

## Make a video from narration

`tools/make_video.py` turns a narration audio file and a day from `scripts/curious-why-14-day-batch.md` into a vertical 1080x1920 captioned MP4 (H.264 + AAC), ready for TikTok and YouTube Shorts.

Needs Python 3, Pillow (`pip install pillow`) and ffmpeg.

```
# one day
python3 tools/make_video.py --day 1 --audio narration/day01.mp3 --out videos/day01.mp4

# every day that has narration/dayNN.mp3
python3 tools/make_video.py --all --audio-dir narration --out-dir videos
```

Caption timing is an estimate based on word counts. If your audio reads something different from the script, pass the exact words with `--text-file`. Keep narration over 61 seconds for TikTok Creator Rewards; the tool warns when it is shorter.
