"""Perform one background station action via the Mac Loader development callback."""
import argparse
import contextlib
import math
import os
import tempfile
import time
from bridge import BUILD, LOADER, Link, current_site, VEHICLES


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
    if first['vehicle']!=last['vehicle'] or first['epoch']!=last['epoch']:
        return False
    if not last['vehicle']:
        return True  # The native callback must confirm a local walker.
    return (first['ready'] and last['ready'] and last['tick']-first['tick']>=8 and
            math.dist(first['position'],last['position'])<=.025)


def action(session,site,key,vehicle):
    if key not in ('status','exit','deliver','seat') or vehicle not in VEHICLES or site=='start':
        raise ValueError('Invalid station request')
    with contextlib.closing(Link(session)) as link:
        link.send()
        time.sleep(.6)
        state=link.send()
        time.sleep(.4)
        last=link.send()
        if not parked(state,last) or current_site(link.pid)!=site:
            raise RuntimeError('Check site, focus, driver and parking before a station action')
        if key=='exit' and last['vehicle']!=vehicle or key=='deliver' and last['vehicle']:
            raise RuntimeError('Unexpected vehicle at station')
        cmd=LOADER/'cmd.txt'
        if cmd.exists(): raise RuntimeError('Loader already busy')
        with publish(LOADER/'libdtdev.dylib',(BUILD/'controls.dylib').read_bytes()):
            deadline=time.time_ns()//1000000+750
            request=f'dev {link.pid} {last["tick"]} {deadline} {key} {vehicle}\n'
            with publish(cmd,request.encode('ascii')):
                for _ in range(40):
                    time.sleep(.05)
                    if not cmd.exists():
                        print('Station request consumed. Confirm the result in macloader.log and bridge status.')
                        return
                raise TimeoutError('No site callback')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('session')
    parser.add_argument('--site',required=True)
    parser.add_argument('key',choices=['status','deliver','seat','exit'])
    parser.add_argument('vehicle',choices=sorted(VEHICLES))
    args=parser.parse_args()
    action(args.session,args.site,args.key,args.vehicle)
