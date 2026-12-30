"""Replay Stage 3 J schedules on an instrumented copy. Require exact results."""
import argparse
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[1]
J = ROOT.parent / 'qualification-review' / 'j'
V1 = ROOT.parent / 'qualification'


def instrument(work):
    """Insert pauses into a private copy only; refuse ambiguous source edits."""
    src = work / 'instrumented' / 'src'
    shutil.copytree(ROOT / 'blood' / 'src', src)
    shutil.copy(ROOT / 'blood' / 'package.blood', src.parent)
    gates = {
        'ledger': [
            ('std.sys.Fs.write_all(fd, data)', '$name-written'),
            ('std.sys.Fs.sync(fd, .Stable)', '$name-fileSynced'),
            ('std.sys.Fs.link_os(', '$name-linked'),
            ('std.sys.Fs.remove(tmp)?', '$name-unlinked'),
            ('std.sys.Fs.sync_dir_os(', '$name-dirSynced'),
        ],
        'controller': [
            ('std.sys.Fs.sync(fd, .Stable)', 'entry'),
            ('if started {', 'launch'),
            ('let observation = observe(', 'exchange'),
            ('f.clean = finding(', 'post'),
            ('publish(dir, "commit",', 'return'),
        ]
    }
    for unit, markers in gates.items():
        path = src / (unit + '.blood')
        lines = path.read_text().splitlines(keepends=True)
        for prefix, label in markers:
            index, = [i for i, line in enumerate(lines) if line.strip().startswith(prefix)]
            lines.insert(index + 1, f'    gateJ(dir, "{label}")?\n')
        if unit == 'ledger':
            lines.append("""
fn gateJ(dir: str, edge: str) needs { std.sys.Fs } fails { std.sys.IoError } {
    let marker = "$dir/gate-$edge"
    if std.sys.Fs.exists(marker)? {
        std.sys.Fs.remove(marker)?
        while std.sys.Fs.exists("$dir/stop")? { }
    }
}
""")
        path.write_text(''.join(lines))


def matrix(text):
    rows = {}
    for line in text.splitlines():
        if line.startswith(('#', 'edge ')):
            continue
        edge, action, *fields = line.split()
        if (edge, action) in rows or len(fields) != 8:
            raise ValueError(line)
        rows[edge, action] = fields
    return rows


def verify(text):
    expected = matrix((J / 'matrix.txt').read_text())
    if len(expected) != 32:
        raise ValueError('unexpected reference matrix')
    # No other case changes, including cancellation AFTER the final check.
    for key in [('report.json-fileSynced', 'expirePre'), ('report.json-dirSynced', 'expirePost')]:
        expected[key] = '3 3 2 - qualified 3 - 2'.split()
    observed = matrix(text)
    mismatches = []
    for key in sorted(expected.keys() | observed.keys()):
        if expected.get(key) != observed.get(key):
            mismatches.append(f'{key}: expected {expected.get(key)}, got {observed.get(key)}')
    if mismatches:
        raise SystemExit('\n'.join(mismatches))
    print('32 publication/recovery schedules matched (22 SIGKILL)')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--matrix', type=Path, help='score a saved matrix without building')
    args = parser.parse_args()
    if args.matrix:
        verify(args.matrix.read_text())
        return
    if not __debug__ or os.getenv('PYTHONOPTIMIZE'):
        raise SystemExit('enable Python assertions')
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        instrument(work)
        (work / 'scratch').mkdir()
        (work / 'base').mkdir()
        shutil.copy(V1 / 'contract.md', work / 'base')
        subprocess.run(['blood', 'build', '--release', '-o', 'qualify'],
                       cwd=work / 'instrumented', check=True, timeout=90,
                       env=dict(os.environ, RAYON_NUM_THREADS='1'))
        result = subprocess.run([sys.executable, '-B', J / 'edges.py'], cwd=work,
                                text=True, stdout=subprocess.PIPE, timeout=75)
        print(result.stdout, end='')
        result.check_returncode()
        verify(result.stdout)


if __name__ == '__main__':
    main()
