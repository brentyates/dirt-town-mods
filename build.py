"""Package the two machines and the optional test variant. Python 3.11+."""
from pathlib import Path
import tomllib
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


def vehicle(folder, fill=False):
    base = SRC / folder
    manifest = (base / 'mod.toml').read_text()
    version = tomllib.loads(manifest)['version']
    source = (SRC / 'grade_core.luau').read_text() + '\n'
    if folder == 'sc_g14':
        stem = f'Prairie-Line-G14-v{version}'
        step = 'grader.luau'
        source += (SRC / 'grader.luau').read_text()
    else:
        stem = f'Prairie-PS14-v{version}'
        step = 'grade.luau'
        source += (SRC / 'scraper.luau').read_text() + '\n'
        if fill:
            stem += '-Fill-Test'
            title = tomllib.loads(manifest)['name']
            manifest = manifest.replace(f'name = "{title}"', f'name = "{title} Fill Test"')
            source += (SRC / 'fill.luau').read_text()
        else:
            source += 'function step(dt)\n    holdEdge(dt)\nend\n'
    data = {f.name: f.read_bytes() for f in base.iterdir() if f.suffix in {'.toml','.mesh','.jpg'}}
    data['mod.toml'] = manifest.encode()
    data[step] = source.encode()
    return package(stem + '-Mac', {folder + '/' + k: v for k,v in data.items()})


def build():
    vehicles = [vehicle('sc_g14'), vehicle('sc_prairie'), vehicle('sc_prairie', True)]
    for folder, name in [('RoadKit','Dirt-Town-Road-Kit'), ('ShiftChange','Shift-Change-Mac')]:
        base = ROOT / 'extras' / folder
        package(name, {p.relative_to(base.parent).as_posix(): p.read_bytes() for p in base.rglob('*')
                       if p.suffix in {'.mesh','.jpg','.toml','.txt','.html','.pdf'}})
    return vehicles


if __name__ == '__main__':
    build()
