"""Quick checks on a finished video: stream facts, loudness, and a strip of frames to look at."""
import json, os, re, subprocess, sys, tempfile
from PIL import Image

def facts(path):
    j = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,codec_name,width,height,r_frame_rate,duration:format=size,duration',
                                   '-of', 'json', path], capture_output=True, text=True).stdout)
    v = next(s for s in j['streams'] if s['codec_type'] == 'video'); a = next((s for s in j['streams'] if s['codec_type'] == 'audio'), None)
    r = subprocess.run(['ffmpeg', '-hide_banner', '-i', path, '-af', 'volumedetect', '-vn', '-f', 'null', '-'], capture_output=True, text=True).stderr
    mean = re.search(r'mean_volume: (-?[\d.]+) dB', r); mx = re.search(r'max_volume: (-?[\d.]+) dB', r)
    return {'file': os.path.basename(path), 'video': f"{v['codec_name']} {v['width']}x{v['height']} {v['r_frame_rate']}", 'audio': a['codec_name'] if a else None,
            'seconds': round(float(j['format']['duration']), 2), 'MB': round(int(j['format']['size']) / 1e6, 2),
            'mean_dB': float(mean.group(1)) if mean else None, 'max_dB': float(mx.group(1)) if mx else None}

def strip(path, times, out, w=270):
    ims = []
    for t in times:
        tmp = tempfile.mktemp(suffix='.png')
        subprocess.run(['ffmpeg', '-y', '-loglevel', 'error', '-ss', str(t), '-i', path, '-frames:v', '1', '-vf', f'scale={w}:-1', tmp], check=True)
        ims.append(Image.open(tmp).convert('RGB')); os.remove(tmp)
    sh = Image.new('RGB', (len(ims) * (w + 6) + 6, ims[0].height + 12), (30, 30, 30))
    for i, im in enumerate(ims): sh.paste(im, (6 + i * (w + 6), 6))
    sh.save(out)

if __name__ == '__main__':
    p = sys.argv[1]; print(facts(p))
    if len(sys.argv) > 2: strip(p, [float(x) for x in sys.argv[2:]], p.rsplit('.', 1)[0] + '_qa.png')
