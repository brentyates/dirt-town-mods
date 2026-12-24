"""Link a private Prairie Crew plugin against a separate, pinned Autopilot checkout."""
import argparse
import hashlib
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

ROOT = Path(__file__).resolve().parents[1]
EXPECTED = {
    'autopilot.cpp': '145fbcf908df753d0dbe84c1e200c95a91c38aa872a35c23afeb7df2c702866f',
    'autopath.h': '9ce7bdf7ad205cd5b63cb7d7f95281cd8696cc12f4673be977a506a442f63bb6',
}


def prepare(path, temp):
    # Autopilot has no exported job API. Provide extension points in a disposable
    # translation unit. Never edit the checkout, or vendor it into the fleet.
    for name, digest in EXPECTED.items():
        if hashlib.sha256((path/name).read_bytes()).hexdigest() != digest:
            raise ValueError(f'Unsupported Autopilot source: {name}')
    source = (path/'autopilot.cpp').read_text().replace(
        '#include "autopath.h"', (path/'autopath.h').read_text())
    # Keep route search and steering in the external backend. Intercept
    # cost/arrival decisions, including the loader's local search lambda.
    source, count = re.subn(r'(return )(1 [^;\n]+along[^;\n]+side[^;\n]+);',
                            r'\1crewLoaderCost(c,qx,qz,fr,\2);', source)
    if count != 1:
        raise ValueError('Cannot adapt loader costs')
    # The backend's function-local cooldown otherwise penalizes the next
    # truck to request a plan, and can starve it under repeated failures.
    source, count = re.subn(r'static int wait;\s*if \(wait-- > 0\) return;\s*wait = 60;',
                            'if (!crewPlanDue(d.idx)) return;', source)
    if count != 1:
        raise ValueError('Cannot adapt replanning cooldown')
    # A player can change seats after wake but before a machine step.
    source, count = re.subn(r'(?m)^(static uint64_t step_hook\([^\n]+\) \{)$',
                            r'\1\n    crewCheckSeat((uintptr_t)m);', source)
    if count != 1:
        raise ValueError('Cannot guard late handoff')
    source, count = re.subn(r'if \(!b\[i\] \|\| b\[i\] == self\) continue;',
                            'if (crewIgnore(self,b[i])) continue;',source)
    if count != 1:
        raise ValueError('Cannot filter stowed walkers and carried tools')
    for name in ('window', 'machines', 'use', 'work', 'hook_vtable', 'switch_site', 'save',
                 'read_sticks', 'del_job', 'free_at', 'cell_cost', 'plan', 'drive', 'wload', 'arrived',
                 'way_tips', 'level_way', 'dig', 'grade', 'taken'):
        pattern = rf'(?m)^static (void|int|float|bool) {name}(\([^\n]*?\)) *\{{'
        source, count = re.subn(pattern, rf'static \1 {name}\2; static \1 ap_{name}\2 {{', source)
        if count != 1:
            raise ValueError(f'Cannot adapt {name}')
    (temp/'crew_backend.inc').write_text(source)


def build(sdk, out, loader):
    ap = sdk/'examples/autopilot'
    if any(p == ROOT or ROOT in p.parents for p in [sdk, out]):
        raise ValueError('Use external directories for both the SDK and local plugin')
    with tempfile.TemporaryDirectory(dir=out.parent) as folder:
        tmp = Path(folder)
        prepare(ap, tmp)
        lib = tmp/'prairie_crew.dylib'
        flags = ['clang++', '-std=c++17', '-O2', '-arch', 'arm64', '-fvisibility=hidden',
                 *['-I'+str(p) for p in (tmp, sdk/'include', sdk/'third_party/imgui', ap)],
                 '-framework', 'CoreFoundation', '-framework', 'CoreGraphics', '-framework', 'ImageIO',
                 '-lobjc', '-lz']
        host = tmp/'crew-host'
        subprocess.run([*flags, '-O0', '-Wl,-dead_strip', ROOT/'tests/crew_host.cpp',
                        *sorted((sdk/'third_party/imgui').glob('imgui*.cpp')), '-o', host], check=True)
        subprocess.run([host], cwd=tmp, timeout=30, check=True)
        subprocess.run([*flags, '-DNDEBUG', '-Werror=undefined-internal', '-dynamiclib', '-undefined', 'dynamic_lookup',
                        ROOT/'native/crew.cpp', '-o', lib], check=True)
        def symbols(flag, path):
            lines = subprocess.check_output(['nm', flag, path], text=True).splitlines()
            return {line.split()[-1] for line in lines if line.strip()}
        required = {s for s in symbols('-u', lib) if re.search('^_ml_|ImGui|ImDraw|ImFont', s)}
        missing = required - symbols('-gU', loader)
        if missing:
            raise RuntimeError(f'Incompatible loader: {sorted(missing)}')
        if '_ml_place' in required:
            raise RuntimeError('Unexpected machine placement API')
        print(f'{len(required)} loader symbols resolved, no machine placement')
        subprocess.run(['codesign', '--sign', '-', '--force', lib], check=True)
        subprocess.run(['codesign', '--verify', '--strict', lib], check=True)
        (out/'assets').mkdir(parents=True, exist_ok=True)
        shutil.copyfile(sdk/'LICENSE', out/'Autopilot-LICENSE.txt')
        shutil.copyfile(ap/'assets/autopilot.png', out/'assets/autopilot.png')
        lib.replace(out/lib.name)


if __name__ == '__main__':
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument('sdk', type=Path)
    args.add_argument('output', type=Path, help='existing external staging directory')
    args.add_argument('--loader', type=Path, default=Path.home()/'Library/Application Support/Dirt Town/macloader/libdtmodloader.dylib')
    opt = args.parse_args()
    build(opt.sdk.resolve(), opt.output.resolve()/'prairie_crew', opt.loader)
