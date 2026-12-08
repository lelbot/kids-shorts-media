# Rayzie shorts

Short vertical videos (1080x1920, 22 to 33 seconds) starring Rayzie, a small star-shaped explorer, for ages 2 to 10.
Everything is original: the character, the drawing code, the music and the sound effects are all made in code.

The star was first called Zuzu, which clashed with an existing kids' channel, so it is now Rayzie. The folder, file and Action names still say zuzu because the tools use them.

| Folder | What is in it |
|---|---|
| `videos/` | Finished MP4s (`zuzu-NN-name.mp4`). Public links for Buffer come from here. |
| `posts/` | One JSON per video: TikTok caption, YouTube Shorts title and description, and the narration lines with their start times. |
| `links.json` | Written by the "Check Zuzu video links" Action. For each video it holds the public direct link (jsDelivr, pinned to a commit) and an alternate link, and whether the file served matches the file in the repo. |
| `voice/` | Narration: `lines.json` (every spoken line), then the clips, `clips.json` and a log once the "Make Zuzu narration" Action has run (Kokoro-82M, Apache-2.0, free). |
| `src/` | The code that draws and scores each video (`python3 -I src/vNN.py`, `python3 -I src/vNN.py sheet` for a contact sheet). Needs ffmpeg, OpenCV, numpy, scipy and Pillow. Set `ZUZU_OUT` to choose the output folder. |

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

Each video has original music, sound effects, big on-screen text and a narrator voice (AI-generated with Kokoro-82M, Apache-2.0 licence, free to use commercially). The narration lines and their start times are in `posts/*.json`; `src/add_voice.py` mixes them in. The versions without a voice are still in the history at commit 931438a (video 1 at 8078227).

Nothing in this folder is posted by itself. Posts are queued in Buffer only after the channel owner approves them.
