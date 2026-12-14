"""Command line for the Rayzie episode engine.

    python3 -I zuzu/src/episode.py list                     the specs and their lengths
    python3 -I zuzu/src/episode.py 13 sheet [times]         contact sheet of key moments  -> $ZUZU_OUT/v13_sheet.png
    python3 -I zuzu/src/episode.py 13 frame 4.5             one still                      -> $ZUZU_OUT/v13_f4.5.png
    python3 -I zuzu/src/episode.py 13 render                picture + music, no narration  -> $ZUZU_OUT/zuzu-13-<slug>.mp4 and v13.wav
    python3 -I zuzu/src/episode.py 13 prep                  write zuzu/posts/zuzu-13.json and add its narration lines to zuzu/voice/lines.json

The narration is mixed in later with add_voice.py (see zuzu/WEEKLY.md). Needs numpy, opencv, Pillow, scipy and ffmpeg.
"""
import glob, json, os, pathlib, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from engine import *

ROOT = pathlib.Path(__file__).resolve().parents[2]
SPECS = ROOT / 'zuzu' / 'specs'


def find(n):
    hits = sorted(glob.glob(str(SPECS / f'{int(n):02d}-*.json')))
    if len(hits) != 1: sys.exit(f'expected exactly one zuzu/specs/{int(n):02d}-*.json, found {len(hits)}')
    return hits[0]


def episode(n):
    path = find(n); spec = json.load(open(path))
    assert spec['id'] == int(n), f'{path}: "id" must be {int(n)}'
    assert os.path.basename(path) == f"{spec['id']:02d}-{spec['slug']}.json", f"{path}: the file name must be {spec['id']:02d}-{spec['slug']}.json"
    return load(spec)


def prep(ep):
    nn = f"{ep.s['id']:02d}"
    post = ROOT / 'zuzu' / 'posts' / f'zuzu-{nn}.json'
    post.write_text(json.dumps(ep.manifest(), indent=2, ensure_ascii=False) + '\n')
    lp = ROOT / 'zuzu' / 'voice' / 'lines.json'
    lines = json.loads(lp.read_text()); by = {l['file']: i for i, l in enumerate(lines)}
    added = changed = 0
    for e in ep.lines():
        if e['file'] in by:
            if lines[by[e['file']]] == e: continue
            lines[by[e['file']]] = e; changed += 1
            clip = ROOT / 'zuzu' / 'voice' / 'clips' / f"{e['file']}.flac"
            if clip.exists(): clip.unlink(); print('removed the old clip so the voice Action makes a new one:', clip.name)
        else:
            lines.append(e); added += 1
    lp.write_text(json.dumps(lines, indent=1, ensure_ascii=False) + '\n')
    print(f'wrote {post.relative_to(ROOT)}; narration lines: {added} added, {changed} changed')


def main():
    a = sys.argv[1:]
    if not a or a[0] == 'list':
        for p in sorted(glob.glob(str(SPECS / '*.json'))):
            ep = load(json.load(open(p))); print(f"{os.path.basename(p):42s} {ep.FORMAT:14s} {ep.DUR:5.1f}s  cues {len(ep.cues)}")
        return
    ep = episode(a[0]); mode = a[1] if len(a) > 1 else 'render'
    if mode == 'prep': return prep(ep)
    tag = f"v{ep.s['id']}"
    sys.argv = [sys.argv[0]] + a[1:]
    if mode == 'render': ep.mo(0.0)          # read the narration clips once, before the render splits into processes
    run2({'draw': ep.draw}, tag, ep.fname, ep.sheet_times(), ep.DUR, ep.audio)


if __name__ == '__main__':
    main()
