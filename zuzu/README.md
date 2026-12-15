# Rayzie shorts

Short vertical videos (1080x1920, 22 to 34 seconds) starring Rayzie, a small star-shaped explorer, for ages 2 to 10.
Everything is original: the character, the drawing code, the music and the sound effects are all made in code.

The star was first called Zuzu, which clashed with an existing kids' channel, so it is now Rayzie (her name is on screen in every new video). The folder, file and Action names still say zuzu because the tools use them.

| Folder | What is in it |
|---|---|
| `videos/` | Finished MP4s (`zuzu-NN-name.mp4`). Public links for Buffer come from here. |
| `posts/` | One JSON per video: TikTok caption, YouTube Shorts title and description, and the narration lines with their start times. |
| `links.json` | Written by the "Check Zuzu video links" Action. For each video it holds the public direct link (jsDelivr, pinned to a commit) and an alternate link, and whether the file served matches the file in the repo. |
| `voice/` | Narration: `lines.json` (every spoken line), then the clips, `clips.json` and a log once the "Make Zuzu narration" Action has run (Kokoro-82M, Apache-2.0, free). |
| `src/` | The code that draws and scores each video. Videos 01 to 12 are one script each (`python3 -I src/vNN.py`, `python3 -I src/vNN.py sheet` for a contact sheet). Videos 13 and later are made by the episode engine from a spec (`engine.py`, `icons.py`, `episode.py`) on the animation toolkit `stage.py` (springs, bouncy drops, soft shadows, a ground to stand on, Rayzie with arms and a mouth that follows the narration, 60 fps with motion blur). Needs ffmpeg, OpenCV, numpy, scipy and Pillow. Set `ZUZU_OUT` to choose the output folder. |
| `specs/` | One small JSON per engine video (`NN-slug.json`): the game format, the pictures, the words, the theme and the music settings. |
| `WEEKLY.md` | The runbook the weekly scheduled task follows: how to write specs, render, voice, check, publish and queue new videos in Buffer. |

| Video | Idea | Ages |
|---|---|---|
| 01 | Mystery box and baby penguin, counting snowballs | 2-5 |
| 03 | Paper snowman craft | 5-10 |
| 04 | Toy elf cereal tower (lands on pillows) | 4-9 |
| 06 | Color hunt | 2-5 |
| 07 | Shape snowflakes | 2-5 |
| 08 | Count to ten with twinkly stars | 2-5 |
| 09 | Paper snowflake craft | 5-10 |
| 10 | Why can you see your breath? | 6-10 |
| 11 | Find the different one | 3-6 |
| 12 | Freeze dance | 2-7 |
| 13 | Count with Rayzie (gifts, trees, snowflakes) | 2-5 |
| 14 | Guess the shadow | 2-5 |
| 15 | How does Rayzie feel? | 2-5 |
| 16 | What comes next? (patterns) | 3-6 |
| 17 | Follow Rayzie (jump, wiggle, spin, wave) | 2-5 |
| 18 | What's missing? (memory) | 3-6 |
| 19 | Breathe with Rayzie (calm) | 2-6 |

Since 14 Dec 2026 the engine videos (13 and later) are staged scenes: the pictures drop onto the ground before the question is asked, Rayzie stands beside them, points at what she counts and cheers, and everything moves with springs at 60 fps. Each video has original music, sound effects, big on-screen text and a narrator voice (AI-generated with Kokoro-82M, Apache-2.0 licence, free to use commercially). The narration lines and their start times are in `posts/*.json`; `src/add_voice.py` mixes them in. The versions without a voice are still in the history at commit 931438a (video 1 at 8078227).

Posts go to Buffer only through the steps in `WEEKLY.md`, which the channel owner asked for on 14 Dec 2026 (new videos added to the queue every week). Nobody has heard the final mixes yet: the narration is checked by software only (a speech recogniser on each clip), so a person should listen to each new video once.
