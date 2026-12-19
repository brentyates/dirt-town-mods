#!/usr/bin/env python3
"""Dedicated, private Mac playtest session. Launch is an explicit subcommand."""
import argparse
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import re
import secrets
import socket
import stat
import struct
import subprocess
import tempfile
import time

from driver import Driver,Halt,VEHICLES

HOME=Path.home()/'Library/Application Support/Dirt Town'
LOADER=HOME/'macloader'
BUILD=Path(__file__).resolve().parents[1]/'build/playtest'
PACKET=struct.Struct('<4I3Q32f')
MAGIC=0x50544231
OBSERVE,AWAY,HERE,DRIVE,STOP=range(5)


BACKGROUND_ENV={
    'SDL_MAC_BACKGROUND_APP':'1',
    'SDL_MAC_REGISTER_ACTIVATION_HANDLERS':'0',
    'SDL_WINDOW_ACTIVATE_WHEN_SHOWN':'0',
    'SDL_WINDOW_ACTIVATE_WHEN_RAISED':'0',
    'SDL_WINDOW_ALLOW_TOPMOST':'0',
}


@contextlib.contextmanager
def windowed(settings,session):
    # Exclusive fullscreen can switch Spaces even if SDL never requests
    # focus. Change only this startup preference and preserve later edits.
    original=settings.read_bytes()
    modes=re.findall(rb'(?m)^fullscreen = (true|false)\r?$',original)
    if len(modes)!=1: raise Halt('Expected one fullscreen setting')
    if modes[0]==b'false':
        yield
        return
    patch=re.sub(rb'(?m)^fullscreen = true(?=\r?$)',b'fullscreen = false',original)
    backup=Path(session,'original.machine.toml')
    backup.write_bytes(original)
    def replace(expected,data):
        with tempfile.NamedTemporaryFile(dir=settings.parent,delete=False) as f:
            try:
                f.write(data)
                f.flush()
                os.fchmod(f.fileno(),settings.stat().st_mode&0o777)
                if settings.is_symlink() or settings.read_bytes()!=expected:
                    raise Halt(f'Settings changed during launch. Original retained at {backup}')
                os.replace(f.name,settings)
            finally:
                Path(f.name).unlink(missing_ok=True)
    replace(original,patch)
    try:
        yield
    finally:
        if settings.read_bytes()!=original: replace(patch,original)


def launch(background=False):
    game=Path((LOADER/'game_folder.txt').read_text().strip())/'Dirt Town'
    lib=LOADER/'libdtmodloader.dylib'
    mod=LOADER/'mods/prairie_playtest/prairie_playtest.dylib'
    if subprocess.run(['pgrep','-ix','Dirt Town|DirtTown|Dirt Town Mod Loader|macloader']).returncode!=1:
        raise Halt('Close other Dirt Town instances first')
    if subprocess.run(['pgrep','-ix','steam_osx|steam'],stdout=subprocess.DEVNULL).returncode:
        raise Halt('Start Steam first')
    if not lib.is_file() or mod.read_bytes()!=(BUILD/mod.name).read_bytes(): raise Halt('Check the playtest build and installation')
    if hashlib.sha256(game.read_bytes()).hexdigest()!='d0f3514eacdf82b1f18f396dafa2279f676096b360fa759e8c6e7d7367d93a00':
        raise Halt('Game updated, recheck the adapter')
    session=tempfile.mkdtemp(prefix='prairie-test-',dir='/tmp')
    env=dict(os.environ,PRAIRIE_PLAYTEST=session,SteamAppId='5275590',SteamGameId='5275590',
             DYLD_INSERT_LIBRARIES=str(lib))
    guard=contextlib.nullcontext()
    if background:
        choices=list(HOME.glob('*/settings.machine.toml'))
        if len(choices)!=1 or choices[0].is_symlink(): raise Halt('Expected one local settings file')
        env.update(BACKGROUND_ENV)
        guard=windowed(choices[0],session)
    with guard:
        proc=subprocess.Popen([game],cwd=game.parent,env=env,start_new_session=True,
                              stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        Path(session,'pid').write_text(str(proc.pid))
        print(session,flush=True)
        if background:
            for _ in range(150):
                if proc.poll() is not None: raise Halt('Game exited during launch')
                log=next(HOME.glob(f'*/log/run.*.{proc.pid}.log'),None)
                if log and b'window created:' in log.read_bytes(): break
                time.sleep(.1)
            else: raise Halt('No game window confirmation. Check the current session.')


class Link:
    def __init__(self,folder):
        root=Path(folder)
        mode=root.lstat()
        if not stat.S_ISDIR(mode.st_mode) or mode.st_uid!=os.getuid() or mode.st_mode&0o077:
            raise Halt('Expected a private session directory')
        self.pid=int((root/'pid').read_text())
        self.path=root/secrets.token_hex(6)
        self.conn=socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM)
        self.conn.settimeout(.22)
        self.conn.bind(str(self.path))
        try: self.conn.connect(str(root/'vehicle'))
        except Exception:
            self.close()
            raise
        self.client=secrets.randbits(63)+1
        self.seq=0
        self.frame={}
        self.epoch=None

    def close(self):
        self.conn.close()
        self.path.unlink(missing_ok=True)

    def send(self,op=OBSERVE,commands=None,aim=None):
        keys=self.frame.get('controls',[])
        values=[0.]*32
        for name,v in (commands or {}).items():
            index=2 if name=='brake' else keys.index(name)
            values[index]=v
        if aim is not None:
            values[0],values[1]=aim
            values[31]=1
        self.seq+=1
        self.conn.send(PACKET.pack(MAGIC,op,self.epoch or self.frame.get('epoch',0),self.frame.get('tick',0),
                                   time.time_ns()//1000000,self.client,self.seq,*values))
        r=json.loads(self.conn.recv(16384))
        if r['pid']!=self.pid or not r['ok'] or (self.epoch and op!=STOP and r['epoch']!=self.epoch):
            raise Halt('Request declined or seat changed, state '+r['state'])
        self.frame=r
        return r


def current_site(pid):
    logs=list(HOME.glob(f'*/log/run.*.{pid}.log'))
    if not logs: raise Halt('Waiting for the current game log')
    log=max(logs,key=lambda p:p.stat().st_mtime_ns)
    matches=re.findall(rb"site '([^'\r\n]+)' loaded in ",log.read_bytes())
    if not matches: raise Halt('No confirmed site')
    return matches[-1].decode()


def probe(link,args):
    start=None
    begin=time.monotonic()
    while time.monotonic()-begin<6:
        f=link.send()
        if f['ready'] and f['background']!=args.foreground and not f['active'] and f.get('engine')==2:
            if not start or start['epoch']!=f['epoch']: start=f
            if f['sample_ms']-start['sample_ms']>=2000:
                if f['tick']-start['tick']<45 or f['input_tick']-start['input_tick']<45:
                    raise Halt('Insufficient game and input ticks')
                if math.dist(f['position'],start['position'])>.4: raise Halt('Park before arming')
                if f['vehicle']!=args.vehicle: raise Halt('Unexpected vehicle')
                if args.site=='start' or current_site(f['pid'])!=args.site: raise Halt('Unexpected site')
                link.epoch=f['epoch']
                print(f"Confirmed {args.site}, {args.vehicle}, {f['tick']-start['tick']} ticks in two seconds",flush=True)
                return f
        else: start=None
        time.sleep(.04)
    raise Halt('No stable view of a parked, running vehicle in the requested focus mode')


@contextlib.contextmanager
def camera(folder,pid,wanted):
    if not wanted:
        yield None
        return
    proc=subprocess.Popen([BUILD/'capture',str(pid),str(folder)])
    try:
        for _ in range(60):
            if proc.poll() is not None: raise Halt('Window capture failed')
            if (folder/'latest.txt').exists(): break
            time.sleep(.05)
        else: raise Halt('No game image, check Screen Recording permission')
        yield proc
    finally:
        if proc.poll() is None: proc.terminate()
        proc.wait(timeout=2)
        # Share only immutable frames. The moving pointer is for the watchdog.
        frames=sorted(p for p in folder.glob('*.jpg') if p.stem.isdecimal())
        if frames: print('Final frame',frames[-1],flush=True)


def run(link,args):
    route=json.loads(args.route.read_text()) if args.action=='run' else None
    if args.action=='run' and not isinstance(route,list): raise Halt('Expected a route array')
    if args.action=='watch' and not 1<=args.seconds<=3600: raise Halt('Watch duration must be 1 to 3600 seconds')
    BUILD.mkdir(parents=True,exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='pass-',dir=BUILD))
    print('Recording',out,flush=True)
    with (out/'trace.jsonl').open('x') as trace,camera(out,link.pid,args.images) as cam:
        if route is not None:
            f=probe(link,args)
            driver=Driver(route,f)
            (out/'route.json').write_text(json.dumps(route))
        start=time.monotonic()
        armed=False
        try:
            if route is not None:
                f=link.send(HERE if args.foreground else AWAY)
                if not f['active']: raise Halt('Seat did not arm')
                armed=True
            while True:
                if cam and (cam.poll() is not None or time.time()-(out/'latest.txt').stat().st_mtime>1.5):
                    raise Halt('Lost game image')
                if route is None:
                    f=link.send()
                    row={'sample':f}
                    if time.monotonic()-start>=args.seconds: return
                else:
                    if (not f['active'] or f.get('engine')!=2 or f['vehicle']!=args.vehicle or
                            f['background']==args.foreground or f['ms']-f['sample_ms']>160):
                        raise Halt('Lost control or feedback')
                    commands=driver.next(f)
                    if commands is None: break
                    row={'segment':driver.index,'velocity':driver.velocity,'request':commands,'sample':f}
                    f=link.send(DRIVE,commands)
                trace.write(json.dumps(row,separators=(',',':'))+'\n')
                trace.flush()
                time.sleep(.018)
        finally:
            if armed:
                with contextlib.suppress(OSError,Halt): link.send(STOP)
            # Close the loop before doing any report work.
            trace.flush()
            from report import build
            with contextlib.suppress(OSError,ValueError):
                print('Replay',build(out),flush=True)


def main():
    parser=argparse.ArgumentParser()
    actions=parser.add_subparsers(dest='action',required=True)
    actions.add_parser('launch').add_argument('--background',action='store_true')
    for name in ('status','stop','watch','probe','run','aim'):
        sub=actions.add_parser(name)
        sub.add_argument('session')
        if name=='aim': sub.add_argument('pixel',type=float,nargs=2)
        if name in ('probe','run'):
            sub.add_argument('--site',required=True)
            sub.add_argument('--vehicle',choices=sorted(VEHICLES),required=True)
            sub.add_argument('--foreground',action='store_true')
        if name in ('watch','run'): sub.add_argument('--images',action='store_true')
        if name=='watch': sub.add_argument('--seconds',type=int,default=10)
        if name=='run': sub.add_argument('route',type=Path)
    args=parser.parse_args()
    if args.action=='launch': return launch(args.background)
    with contextlib.closing(Link(args.session)) as link:
        if args.action=='stop': print(link.send(STOP)['state'])
        elif args.action in ('status','aim'):
            link.send()
            time.sleep(.15)
            r=link.send(aim=getattr(args,'pixel',None))
            if args.action=='aim':
                if 'target' not in r: raise Halt('No terrain in reach')
                r={'to':r['target']}
            print(json.dumps(r,indent=2))
        elif args.action=='probe': probe(link,args)
        else: run(link,args)


if __name__=='__main__':
    try: main()
    except (OSError,Halt,ValueError,KeyboardInterrupt) as exc: raise SystemExit(f'Playtest stopped. {exc}')
