"""Cross-check a fresh, quiet P2 batch against the frozen public inputs. No invocations."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
from observer import inventory

HERE = Path(__file__).resolve().parent
EX = HERE.parents[1] / 'examples'
ORIGINAL = EX / 'export'
PAIRS = {f'P2-{i:02}{side}' for i in range(1, 6) for side in 'ab'}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(data):
    return sha256(data).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def check(root):
    require((root / 'checks.json').is_file() and not (root / 'failure.json').exists(), 'incomplete batch')
    manifest = read(root / 'manifest.json')
    require(manifest['contract_sha256'] == digest((HERE / 'contract.md').read_bytes()), 'contract')
    require(manifest['builder_sha256'] == digest((HERE / 'fixtures.py').read_bytes()), 'builder')
    trials = manifest['trials']
    require(len(trials) == 11 and {t['case'] for t in trials.values()} == PAIRS | {'P2-06'}, 'inventory')
    end = manifest['expires_unix']
    require(time.time() < end, 'expired; do not renew this batch')
    for name, build in manifest['binaries'].items():
        require(digest(Path(build['path']).read_bytes()) == build['sha256'], name)
    identities = set()
    for uid, trial in trials.items():
        case = trial['case']
        require(len(uid) == 32 and all(c in '0123456789abcdef' for c in uid), case)
        folder = root / uid
        records = root / 'records' / uid
        control = case == 'P2-06'
        stop = case == 'P2-05b'
        paired = case.startswith('P2-05')
        grant = read(EX / 'export-plan.json')
        grant.update(expires_unix=end, attempts=1 if case == 'P2-01b' else 2,
                     allow_header_check=case != 'P2-02b')
        plan = folder / 'run/plan.json'
        require(read(plan) == trial['plan'] == grant, case + ' grant')
        files = {p.name: digest(p.read_bytes()) for p in ORIGINAL.iterdir() if p.is_file()}
        initial = dict(files)
        if not control:
            initial.pop('fixture.json')
        if case in {'P2-02a', 'P2-02b', 'P2-03a'}:
            files.pop('fixture.json')
        if case == 'P2-04b':
            files['fixture.json'] = digest(b'{"id":1,"name":"Bravo"}\n')
        require(read(records / 'before.json')['packet'] == initial, case + ' initial')
        expected = {'plan.json': digest(plan.read_bytes())}
        if control:
            require(not (records / 'request.json').exists(), case + ' extra request')
        else:
            exe = manifest['binaries']['checkpoint' if paired else 'original']['path']
            require(read(records / 'request.json')['argv'] ==
                    [exe, 'step', '--run', str(folder/'run'), 'initial'], case + ' request')
            claim = folder / 'run/claim-1.json'
            expected[claim.name] = digest(claim.read_bytes())
            require(read(claim) == dict(request='initial', slot=1, plan=expected['plan.json'],
                                        task='compare'), case + ' claim')
            exited = read(records / 'exit.json')
            require(exited['code'] == (-9 if stop else 0), case + ' exit')
            if paired:
                mark = read(records / 'boundary.json')
                snap = read(records / 'checkpoint.json')
                require(snap['run'] == expected and snap['packet'] == initial and
                        mark['pid'] == exited['pid'] and mark['result_present'] is False and
                        mark['claim_sha256'] == expected[claim.name] and
                        mark['intervention'] == ('SIGKILL' if stop else 'release') and
                        (records / 'stdout').read_bytes().startswith(b'CHECKPOINT\n'), case + ' gate')
            if not stop:
                result = folder / 'run/result-1.json'
                require(read(result) == dict(reservation=expected[claim.name],
                                             finding='missing fixture'), case + ' outcome')
                expected[result.name] = digest(result.read_bytes())
            require(read(records / 'exited.json')['packet'] == initial, case + ' ordering')
        for part, pins in [('packet', files), ('run', expected)]:
            found = inventory(folder / part)['files']
            require({k:v['sha256'] for k,v in found.items()} == pins, case + ' ' + part)
            for file in found:
                st = (folder / part / file).stat()
                pair = st.st_dev, st.st_ino
                require(pair not in identities and st.st_nlink == 1, case + ' shared file')
                identities.add(pair)
        print(case, 'construction verified')
    print('11 starting states checked; no successor or control request issued by audit')


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve(strict=True))
