"""Write a local, offline replay next to a bridge trace. No server or network."""
import bisect
import json
from pathlib import Path
import sys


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
    html=Path(__file__).with_name('report.html').read_text()
    path=folder/'replay.html'
    path.write_text(html.replace('/*SAMPLES*/',json.dumps(rows,separators=(',',':'),allow_nan=False).replace('<','\\u003c')))
    return path


if __name__=='__main__': print(build(Path(sys.argv[1])))
