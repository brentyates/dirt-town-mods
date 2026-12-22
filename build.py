"""Package fleet vehicles for Dirt Town. Python 3.11+."""
from pathlib import Path
import tomllib
import os
import shutil
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parent
SRC = ROOT / 'src'
DIST = ROOT / 'dist'


def package(name, contents):
    DIST.mkdir(exist_ok=True)
    path = DIST / (name + '.zip')
    with ZipFile(path, 'w') as archive:
        for key, data in sorted(contents.items()):
            info = ZipInfo(key)
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data, compress_type=ZIP_DEFLATED, compresslevel=9)
    print(path.relative_to(ROOT))
    return path


PB_FILES = ('pb600.mesh','snowcat_rig.toml','sc_pb600.jpg')
PB_CACHE = ROOT / 'build/models'

def pb_assets():
    # The RC simulator's assets are local to their owner. Never fetch or
    # publish the model. A checkout without those files builds the rest.
    source=Path(os.getenv('PB600_MODELS',Path.home()/'projects/pistenbully/sim/assets/models'))
    inputs=[ROOT/'models/pb600.py',ROOT/'models/tracked.py',ROOT/'models/separate.py',source/'rig.json',*source.glob('*.glb')]
    outputs=[PB_CACHE/name for name in PB_FILES]
    complete=all(f.is_file() for f in outputs)
    if not (source/'rig.json').is_file():
        if not complete:
            print('Skipping private PB600 geometry (set PB600_MODELS to the simulator export).')
        return complete
    if not complete or max(f.stat().st_mtime for f in inputs)>min(f.stat().st_mtime for f in outputs):
        blender=os.getenv('BLENDER') or shutil.which('blender') or '/Applications/Blender.app/Contents/MacOS/Blender'
        subprocess.run([blender,'-b','-t','6','--python-exit-code','1','-P','models/pb600.py'],
                       cwd=ROOT,check=True)
    return True

def vehicle(folder):
    base = SRC / folder
    version = tomllib.loads((base / 'mod.toml').read_text())['version']
    instruments = (SRC / 'hydraulics.luau').read_text() + '\n'
    if folder in {'sc_iron','sc_b410'}:
        files = {folder+'/'+f.name:f.read_bytes() for f in base.iterdir()
                 if f.suffix in {'.toml','.mesh','.jpg','.luau'}}
        label='Prairie-Iron-C600-B16' if folder=='sc_iron' else 'Prairie-Dig-B410'
        return package(f'{label}-v{version}-Mac', files)
    if folder == 'sc_m800':
        files = {f.name: f.read_bytes() for f in base.iterdir()
                 if f.suffix in {'.toml','.mesh','.jpg','.luau'}}
        files['mulcher.luau'] = instruments.encode() + files['mulcher.luau']
        return package(f'Prairie-Breaker-M800-v{version}-Mac',
                       {folder + '/' + k:v for k,v in files.items()})
    if folder == 'sc_r30':
        files = {f.name: f.read_bytes() for f in base.iterdir() if f.suffix in {'.toml','.mesh','.jpg'}}
        files['picker.luau'] = (instruments + (SRC / 'picker.luau').read_text()).encode()
        return package(f'Prairie-Rockhound-R30-v{version}-Mac',
                       {folder + '/' + k:v for k,v in files.items()})
    source = instruments + (SRC / 'grade_core.luau').read_text() + '\n'
    if folder != 'sc_t320':
        source += (SRC / 'terrain_hold.luau').read_text() + '\n'
    if folder == 'sc_t320':
        stem = f'Prairie-Channel-T320-v{version}'
        step = 'trench.luau'
        source += (base / step).read_text()
    elif folder == 'sc_pb600':
        stem = f'PistenBully-600-Select-v{version}'
        step = 'groom.luau'
        source += (SRC / step).read_text()
    elif folder == 'sc_d9':
        stem = f'Prairie-D9-v{version}'
        step = 'd9.luau'
        source += (SRC / step).read_text()
    elif folder == 'sc_g14':
        stem = f'Prairie-Line-G14-v{version}'
        step = 'grader.luau'
        source += (SRC / 'grader.luau').read_text()
    else:
        stem = f'Prairie-PS14-v{version}'
        step = 'grade.luau'
        source += (SRC / 'scraper.luau').read_text() + '\n'
        source += (SRC / 'elevator.luau').read_text() + '\n'
        source += (SRC / 'fill.luau').read_text()
    data = {f.name: f.read_bytes() for f in base.iterdir() if f.suffix in {'.toml','.mesh','.jpg'}}
    if folder=='sc_pb600':
        data.update({name:(PB_CACHE/name).read_bytes() for name in PB_FILES})
    if folder=='sc_d9':
        scripts=tomllib.loads(data["d9.toml"].decode())["scripts"]
        for role in ("cab","render"):
            data[scripts[role]]=(SRC / scripts[role]).read_bytes()
    data[step] = source.encode()
    return package(stem + '-Mac', {folder + '/' + k: v for k,v in data.items()})


def build():
    archives = [vehicle('sc_g14'), vehicle('sc_prairie'), vehicle('sc_m800'), vehicle('sc_d9'),
                vehicle('sc_t320'), vehicle('sc_r30'), vehicle('sc_iron'), vehicle('sc_b410')]
    if pb_assets():
        archives.append(vehicle('sc_pb600'))
    return archives


if __name__ == '__main__':
    build()
