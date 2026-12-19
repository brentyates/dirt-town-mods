"""Perform one background station action via the Mac Loader development callback."""
import argparse
import contextlib
import math
import os
from pathlib import Path
import subprocess
import tempfile
import time
from bridge import BUILD, LOADER, Link, camera, current_site, VEHICLES


@contextlib.contextmanager
def publish(path,data):
    # The loader polls cmd.txt each tick. Only expose a complete file and
    # never replace an existing developer command or another user's library.
    with tempfile.NamedTemporaryFile(dir=path.parent) as tmp:
        tmp.write(data)
        tmp.flush()
        os.link(tmp.name,path)
        try:
            yield
        finally:
            with contextlib.suppress(FileNotFoundError):
                if os.path.samefile(path,tmp.name):
                    path.unlink()


def parked(first,last):
    if any(not s['background'] or s['active'] or s['braking'] for s in (first,last)):
        return False
    if first['vehicle']!=last['vehicle']:
        return False
    if not last['vehicle']:
        # The seat epoch resets every tick on foot. The callback also
        # checks for a local walker before issuing a station order.
        return all(not s['tick'] and not s['ready'] for s in (first,last))
    if first['epoch']!=last['epoch']: return False
    return (first['ready'] and last['ready'] and last['tick']-first['tick']>=8 and
            math.dist(first['position'],last['position'])<=.025)


def action(session,site,key,vehicle):
    allowed = VEHICLES | {'sc_b16'} if key in ('status','deliver') else VEHICLES
    if key not in ('status','exit','deliver','seat','close') or vehicle not in allowed or site=='start':
        raise ValueError('Invalid station request')
    with contextlib.closing(Link(session)) as link:
        link.send()
        time.sleep(.6)
        state=link.send()
        time.sleep(.4)
        last=link.send()
        if not parked(state,last) or current_site(link.pid)!=site:
            raise RuntimeError('Check site, focus, driver and parking before a station action')
        if (key in ('exit','close') and last['vehicle']!=vehicle) or (key=='deliver' and last['vehicle']):
            raise RuntimeError('Unexpected vehicle at station')
        request(link,last['tick'],key,vehicle)


def request(link,tick,key,vehicle):
    cmd=LOADER/'cmd.txt'
    if cmd.exists(): raise RuntimeError('Loader already busy')
    with publish(LOADER/'libdtdev.dylib',(BUILD/'controls.dylib').read_bytes()):
        deadline=time.time_ns()//1000000+750
        request=f'dev {link.pid} {tick} {deadline} {key} {vehicle}\n'
        with publish(cmd,request.encode('ascii')):
            for _ in range(40):
                time.sleep(.05)
                if not cmd.exists():
                    print('Request consumed. Confirm the result in macloader.log and bridge status.')
                    return
            raise TimeoutError('No site callback')


def menu(state):
    return (state['background'] and not state['active'] and not state['braking']
            and not state['vehicle'] and state['tick']==0)


def ticket(frame):
    # Fixed crops in the tested English 1440x903 window capture, including
    # its title bar. Never derive a click position from uncertain OCR.
    def words(crop):
        data=subprocess.run(['ffmpeg','-loglevel','error','-i',frame,'-vf',crop,
                             '-frames:v','1','-f','image2pipe','-vcodec','png','-'],
                            check=True,capture_output=True,timeout=2).stdout
        result=subprocess.run(['tesseract','stdin','stdout','--psm','7','tsv'],
                              input=data,check=True,capture_output=True,timeout=2)
        tokens=[]
        for line in result.stdout.decode().splitlines():
            row=line.split('\t')
            if row[0]=='5':
                if len(row)!=12 or float(row[10])<85: return []
                if row[11] not in ('—','–','-'): tokens.append(row[11])
        return tokens
    return (words('crop=270:34:776:710,scale=1080:136')==['JOB','TICKET','FLOWER','HILL']
            and words('crop=70:18:788:786,scale=350:90')==['CONTINUE'])


def resume(session,site):
    if site!='Flower Hill':
        raise ValueError('Only the Flower Hill ticket is supported')
    with contextlib.closing(Link(session)) as link:
        if not menu(link.send()) or current_site(link.pid)!='start':
            raise RuntimeError('Expected the inactive site register')
        folder=Path(tempfile.mkdtemp(prefix='menu-',dir=BUILD))
        with camera(folder,link.pid,True):
            pass
        frame=next(folder.glob('*.jpg'))
        if not ticket(frame): raise RuntimeError('Flower Hill Continue button not confirmed')
        if not menu(link.send()) or current_site(link.pid)!='start' or not 0<=time.time()-frame.stat().st_mtime<3:
            raise RuntimeError('Menu changed or image stale')
        request(link,0,'resume','flower')
        for _ in range(100):
            time.sleep(.2)
            actual=current_site(link.pid)
            if actual==site:
                print('Confirmed Flower Hill. Check the seat before driving.')
                return
            if actual!='start': raise RuntimeError('Unexpected site')
        raise TimeoutError('Could not confirm Flower Hill')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('session')
    parser.add_argument('--site',required=True)
    parser.add_argument('key',choices=['status','deliver','seat','close','exit','resume'])
    parser.add_argument('vehicle',nargs='?')
    args=parser.parse_args()
    if args.key=='resume':
        if args.vehicle: parser.error('Resume takes no vehicle')
        resume(args.session,args.site)
    else:
        action(args.session,args.site,args.key,args.vehicle)
