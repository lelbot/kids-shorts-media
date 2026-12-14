# Rayzie weekly runbook

The channel owner asked (14 Dec 2026) for new Rayzie videos to be added to the Buffer queue every week so the TikTok channel keeps posting daily.
The scheduled task "Rayzie weekly videos" follows this file. Do the steps in order. If a step fails twice, stop, change nothing else, and say what failed.

## Fixed facts

| What | Value |
|---|---|
| Repo | `lelbot/kids-shorts-media`, work only under `zuzu/` |
| Buffer organization | `6b1628c305e02246e9f5f304` (account timezone America/Detroit) |
| TikTok channel (`clipcontextdaily26`) | `6b1629bf5ead0a865d3df5d8` |
| Post time | 7:00 PM Central, one Rayzie post per day (that is 8:00 PM in the Buffer account timezone) |
| Scheduled-post cap | `get_account` `limits.scheduledPosts` (10). It counts every scheduled post in the organization, not only Rayzie's |
| Goal | At least 10 videos ready at all times: scheduled posts plus finished spare videos |

## Never touch

- `run-now/`, `videos/`, `posts/`, `scripts/`, `tools/` and every other file at the repo root (they belong to the "Curious Why" / AI Scout job), and `zuzu/qa/`.
- `/home/claude/work/make_manifests.py` if it exists (it overwrites `lines.json`).
- Any other scheduled task (Curious Why, Robinhood, Morning brief, Heartbeat, AI Scout). Do not write to memory.
- Rayzie posts must not be scheduled at 4:30 PM or 6:00 PM Central (Curious Why's slots).

## 1. Check the tools

```
git pull --rebase
python3 -I -c "import cv2, numpy, scipy, PIL"; ffmpeg -version | head -1; gh auth status
```

No package installs work in the sandbox. If a tool is missing, stop and say which. Buffer: `get_account` must answer and show the organization above.

## 2. Count the queue

`list_posts` for the TikTok channel (status scheduled) and for the whole organization. Let `free = cap - scheduled posts in the organization`.
Find the last Rayzie post date; new posts continue the day after it at 7 PM Central. Never schedule in the past.
Make `max(7, free)` videos only if they will be used within about 10 days; otherwise make exactly `free` (at least 1). Spare finished videos are kept, not posted early.

## 3. Write the specs

Next video number = highest NN in `zuzu/specs` and `zuzu/posts` plus 1. One file per video: `zuzu/specs/NN-slug.json` (slug is lower-case words joined by hyphens and must equal the file name).
Look at the last three weeks of specs first and do not repeat their content.

Variety rules (each video needs its own idea, not a near-duplicate):
- Use at least four different formats a week, never the same format two days in a row.
- New pictures, new numbers, new words, a different `theme` and a different `seed` and `bpm` every time.
- Match the season (see the theme calendar). Winter/holiday words are fine; no trademarked characters, brands, songs or shows (say "toy elf", not the brand).
- Kids' safety: nothing scary or unsafe to copy, no flashing, never ask children for names, ages, places or contact, no comment-bait (YouTube is "made for kids", comments off).
- Retention (from `claude/retention-playbook-and-coordination.md`): the first frame shows the thing, one idea per video, a 3 to 5 second think pause with ticking dots, a cheer for every answer, a replay line at the end, no dead air. The engine already does all of these.

Common fields: `id`, `slug`, `format`, `theme` (`cream` `mint` `sky` `berry` `lilac` `sun` `night`), `bpm`, `seed`, `order` (four numbers 0-3), `density` (0.2-0.8).
Optional: `title`, `sub`, `intro_say`, `outro_top`, `outro_bot`, `outro_say`, `tiktok_caption` (no hashtags), `hashtags`, `youtube_title`, `youtube_description`, `ages`.

| `format` | Fields | Example |
|---|---|---|
| `count_it` (2-4 rounds) | `rounds`: `target` icon, `n` 1-6, `others` icons, `n_others`; at most 9 pictures a round | `{"target":"gift:red","n":3,"others":["ball:blue"],"n_others":2}` |
| `silhouette` | `rounds`: `icon`, optional `name` | `{"icon":"tree"}` |
| `pattern` | `rounds`: `seq` (5 icons), `ans` (the 6th) | `{"seq":["ball:red","ball:blue","ball:red","ball:blue","ball:red"],"ans":"ball:blue"}` |
| `whats_missing` | `rounds`: `items` (3 or 4 different pictures), `missing` index | `{"items":["tree","gift:red","bell"],"missing":1}` |
| `feelings` | `rounds`: `mood` = `happy` `cheer` (excited) `wow` (surprised) `sleepy` | `{"mood":"wow"}` |
| `move_along` (2-5 moves) | `moves`: `move`, `word`, `say`, optional `say2` | `{"move":"jump","word":"Jump!","say":"Jump, jump, jump!"}` |
| `breathe` | `cycles` 2-4 | `{"format":"breathe","cycles":3}` |

Moves: `jump` `wiggle` `spin` `wave` `sway` `stomp` `grow`.
Icons (add `:color` to the colourable ones, e.g. `gift:blue`): `apple balloon bell boat candycane car circle cloud diamond fish flower gift hat heart hexagon mitten mug oval rocket snowflake snowman square star sun tree triangle`; `ball` is the tree ornament.
Colours: `red blue green yellow orange purple pink teal white brown`.
Only name a colour in a spec when it matters (the narrator then says it).

Theme calendar: Dec 14 to Jan 3 winter and New Year (tree, gift, bell, mitten, hat, mug, snowman, snowflake, star, balloon); Jan to Feb snow and hearts; Mar to May spring (flower, sun, cloud, apple, fish, balloon); Jun to Aug summer (sun, boat, fish, car, rocket, apple); Sep to Nov autumn and school (apple, car, hat, mug, cloud).
Need a new kind of game? Add a class to `src/engine.py` (copy the nearest one) and a row above.

## 4. Look, render, voice

```
export ZUZU_OUT=/home/claude/out; mkdir -p $ZUZU_OUT
python3 -I zuzu/src/episode.py list                 # every spec loads; lengths 22-33 s
python3 -I zuzu/src/episode.py NN sheet             # contact sheet in $ZUZU_OUT/vNN_sheet.png: open it with Read and check text fits, nothing overlaps
python3 -I zuzu/src/episode.py NN render            # picture + music -> $ZUZU_OUT/zuzu-NN-slug.mp4 and vNN.wav (about 12 s each)
python3 -I zuzu/src/episode.py NN prep              # zuzu/posts/zuzu-NN.json and the new lines in zuzu/voice/lines.json
```

Fix any layout problem in the spec (or the engine) and look again before rendering. Then commit the specs, posts and `zuzu/voice/lines.json` and push:
`git -c user.name=Claude -c user.email=noreply@anthropic.com commit` with the message ending in the two trailer lines
`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` and `Claude-Session: <this session's URL>`, then
`git pull --rebase` (stash first if needed) and `git -c push.negotiate=true push origin HEAD:main`.

The push starts the Action "Make Zuzu narration" (Kokoro voice, then a speech check). Wait for it:
`gh run list --repo lelbot/kids-shorts-media --workflow "Make Zuzu narration" --limit 1 --json databaseId,status,conclusion`, repeat every minute (it takes 5 to 15 minutes), then `git pull --rebase`.
If a clip in `zuzu/voice/check.json` scores under 0.8 and the heard text really differs (a heard "Razi" for Rayzie is expected), add an alternative take to `lines.json` (`NN-II-alt1` with a different `say` or `speed`) and name it in `zuzu/voice/pick.json`; push and wait again.

## 5. Mix and check

```
for n in ...; do python3 -I zuzu/src/add_voice.py $n --bed-dir $ZUZU_OUT --video-dir $ZUZU_OUT; done     # -> $ZUZU_OUT/voiced/zuzu-NN-slug.mp4
```

Read the printed table: no line may be "late" by more than 0.35 s or "runs past the end". Then for every finished video:
- duration matches `seconds` in its manifest (ffprobe), 1080x1920, h264 + aac, under 20 MB;
- loudness about -17 LUFS and true peak under -1.5 dB (`ffmpeg -i f.mp4 -af ebur128=peak=true -f null -`);
- three stills from the final file (`ffmpeg -ss T -i f.mp4 -frames:v 1 s.png`: one early, one mid, one at the end) opened with Read.

No speech recogniser is installed in the sandbox, so nobody has heard the final mixes. Say so in the report.

## 6. Publish the files

Copy each finished file from `$ZUZU_OUT/voiced/` to `zuzu/videos/` (same file name), commit, pull, push. The Action "Check Zuzu video links" writes `zuzu/links.json`; wait for it, `git pull --rebase`, and use only videos whose entry has `ok: true`. Use that entry's `url` (pinned to a commit).

## 7. Queue in Buffer

For each video, in order, one per day at 7:00 PM Central, `create_post` (it takes no organization id): TikTok `channelId` from the table, `schedulingType` `automatic`, `mode` `customScheduled`,
`dueAt` = that day 20:00 in the account timezone with the offset in force that day (America/Detroit: -05:00 in winter, -04:00 in summer),
`text` = `tiktok.caption` from the manifest, `assets` = `[{"video":{"url":"<url from links.json>"}}]`, `metadata.tiktok` = `{"title": <tiktok.title>, "isAiGenerated": true}`.
Do not use `upload_asset` (it fails until the connector is reconnected with more permissions); the URL form works.
Stop at the cap. Confirm every post shows status scheduled, with the right time, with `list_posts`. If a post fails, fix and retry it once; never schedule one twice.
Videos that did not fit under the cap stay finished and unscheduled; the next run schedules them first.

## 8. Record and report

- Set `status` in each new `zuzu/posts/zuzu-NN.json` to `Scheduled in Buffer for <date>, 7 PM Central`, and add rows for the new videos to the table in `zuzu/README.md`. Commit and push.
- Project "TikTok/youtube": `project_read` `claude/zuzu-queue-status.md`, update it (schedule, what is finished but unscheduled, next run date, open problems) and `project_write` the whole new text back.
- Final message, short: what was made and when each posts, how many scheduled, what is spare, and anything that failed. Always add that the audio was checked by software only and a person should listen to each new video once.
