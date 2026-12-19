"""Write a local, offline replay next to a bridge trace. No server or network."""
import bisect
import json
import math
from pathlib import Path
import sys


def highlights(rows):
    # Pick distinct viewpoints even on a round trip. A 30-degree pivot
    # counts like a metre of travel. Avoid claiming motion during a hold.
    def pose(row):
        f=row['sample']
        return (*f['position'],2*math.sin(f['yaw']),2*math.cos(f['yaw']))
    poses={r['image']:pose(r) for r in rows if 'image' in r and 'yaw' in r['sample']}
    if not poses: return []
    chosen=[min(poses)]
    while len(chosen)<3:
        distance,frame=max((min(math.dist(p,poses[i]) for i in chosen),t) for t,p in poses.items())
        if distance<.35: break
        chosen.append(frame)
    return sorted(chosen)


def build(folder):
    frames=sorted(int(p.stem) for p in folder.glob('*.jpg') if p.stem.isdecimal())
    rows=[]
    with (folder/'trace.jsonl').open() as data:
        for line in data:
            if not line.endswith('\n'): break
            row=json.loads(line)
            f=row['sample']
            if 'position' not in f or (rows and f['ms']-rows[-1]['sample']['ms']<80): continue
            index=bisect.bisect_right(frames,f['ms'])-1
            if index>=0 and f['ms']-frames[index]<1500:
                row['image']=frames[index]
            rows.append(row)
    if not rows: raise ValueError('No position samples yet')
    for stamp in highlights(rows):
        print('Viewpoint',folder/f'{stamp}.jpg',flush=True)
    html=Path(__file__).with_name('report.html').read_text()
    path=folder/'replay.html'
    path.write_text(html.replace('/*SAMPLES*/',json.dumps(rows,separators=(',',':'),allow_nan=False).replace('<','\\u003c')))
    return path


if __name__=='__main__': print(build(Path(sys.argv[1])))
