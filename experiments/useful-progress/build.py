"""Build only disposable copies. Neither binary is invoked here."""
from pathlib import Path
import hashlib
import os
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
ANCHOR = '    let finding = observe(m, plan, task)?'
GATE = r'''    std.sys.Stdio.write_out("CHECKPOINT\n")?
    let release = std.bytes.Bytes.new()
    if std.sys.Stdio.read_in_max(mut release, 1)? != 1 { return 2 }
'''


def main(target):
    target.mkdir(mode=0o700)
    for name in ('original', 'checkpoint'):
        where = target / name
        shutil.copytree(ROOT / 'src', where / 'src')
        shutil.copyfile(ROOT / 'package.blood', where / 'package.blood')
        if name == 'checkpoint':
            src = where / 'src/recovery.blood'
            text = src.read_text()
            if text.count(ANCHOR) != 1 or text.index('save_event(dir, "claim-') > text.index(ANCHOR):
                raise ValueError('review the reservation and observation boundaries')
            src.write_text(text.replace(ANCHOR, GATE + ANCHOR))
        subprocess.run(['blood', 'build', '--release', '-o', 'satori'], cwd=where,
                       timeout=100, check=True, env=dict(os.environ, RAYON_NUM_THREADS='1'))
        print(name, hashlib.sha256((where / 'satori').read_bytes()).hexdigest())


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
