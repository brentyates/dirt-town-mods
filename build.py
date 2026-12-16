"""Package the grader, scraper and forestry mulcher for Dirt Town. Python 3.11+."""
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


def vehicle(folder):
    base = SRC / folder
    version = tomllib.loads((base / 'mod.toml').read_text())['version']
    if folder == 'sc_m800':
        files = {f.name: f.read_bytes() for f in base.iterdir()
                 if f.suffix in {'.toml','.mesh','.jpg','.luau'}}
        return package(f'Prairie-Breaker-M800-v{version}-Mac',
                       {folder + '/' + k:v for k,v in files.items()})
    source = (SRC / 'grade_core.luau').read_text() + '\n'
    if folder == 'sc_g14':
        stem = f'Prairie-Line-G14-v{version}'
        step = 'grader.luau'
        source += (SRC / 'grader.luau').read_text()
    else:
        stem = f'Prairie-PS14-v{version}'
        step = 'grade.luau'
        source += (SRC / 'scraper.luau').read_text() + '\n'
        source += (SRC / 'fill.luau').read_text()
    data = {f.name: f.read_bytes() for f in base.iterdir() if f.suffix in {'.toml','.mesh','.jpg'}}
    data[step] = source.encode()
    return package(stem + '-Mac', {folder + '/' + k: v for k,v in data.items()})


def build():
    return [vehicle('sc_g14'), vehicle('sc_prairie'), vehicle('sc_m800')]


if __name__ == '__main__':
    build()
