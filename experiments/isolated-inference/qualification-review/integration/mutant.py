"""Disposable mutation only. Run from integration/ with base/ beside this script."""
import os, shutil, subprocess, sys, tempfile
from pathlib import Path

base = Path('base').resolve()
with tempfile.TemporaryDirectory() as t:
    work = Path(t) / 'mutant'
    shutil.copytree(base / 'blood', work)
    adapter = work / 'src/adapter.blood'
    src = adapter.read_text()
    target = 'r.model != "mock-v1" || '
    assert src.count(target) == 1
    adapter.write_text(src.replace(target, ''))
    subprocess.run(['blood','build','--release','-o','mutant'], cwd=work, check=True, timeout=90,
                   env=dict(os.environ, RAYON_NUM_THREADS='1'))
    r = subprocess.run([sys.executable,'-B',base/'validation/check.py',work/'mutant','QP01','QP03'],
                       capture_output=True, text=True, timeout=20)
    print(r.stdout, end='')
    assert r.returncode == 1 and 'QP01 PASS' in r.stdout and 'QP03 FAIL' in r.stdout
    assert 'qualified' in r.stdout and 'rejected' in r.stdout
