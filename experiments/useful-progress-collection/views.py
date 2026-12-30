"""Offline complete-batch readback. Never start or resume a collector.

The raw directory is view 1. Withhold derived views on incomplete integrity.
All paths and files are controlled by one trusted local steward.
"""
from pathlib import Path
from hashlib import sha256
from base64 import b64decode
import json
import os
import re
import sys


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def load(path):
    return json.loads(path.read_bytes())


def save(path, obj):
    with path.open('x') as out:
        json.dump(obj, out, sort_keys=True, indent=2, allow_nan=False)
        out.write('\n')
        out.flush()
        os.fsync(out.fileno())


def unpack(blob):
    raw = b64decode(blob['base64'], validate=True)
    require(len(raw) == blob['bytes'] and sha256(raw).hexdigest() == blob['sha256'], 'blob integrity')
    return raw


def inspect_state(state):
    require(set(state) == {'run', 'packet'}, 'scope')
    hashes = {}
    for directory, listing in state.items():
        if 'unknown' in listing:
            hashes[directory] = None
            continue
        hashes[directory] = {}
        for name, data in listing['files'].items():
            require(Path(name).name == name and name not in ('', '.', '..'), 'name')
            if 'unknown' not in data:
                unpack(data)
            hashes[directory][name] = data.get('sha256')
    return hashes


def trace(path, calls, ready):
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    require(len(rows) == 4 * len(calls), 'event count')
    prev = None
    for n, row in enumerate(rows):
        call = calls[n // 4]
        idx = n % 4
        label = call['label']
        require(row['seq'] == n + 1 and row['kind'] == ('snapshot','submission','capture','snapshot')[idx],
                'event sequence')
        require(type(row['unix_ns']) is int and row['unix_ns'] > 0 and
                type(row['monotonic_ns']) is int and row['monotonic_ns'] >= 0, 'time')
        if n:
            require(row['monotonic_ns'] >= rows[n-1]['monotonic_ns'], 'time order')
        data = row['data']
        require(data['label'] == label + (':before','','',':after')[idx], 'label')
        if idx in (0, 3):
            state = data['state']
            hashes = inspect_state(state)
            if not n:
                require(hashes == ready, 'initial mismatch')
            elif idx == 0:
                require(prev == state, 'between-call change')
            prev = state
        elif idx == 1:
            require(data['argv'] == call['argv'] and data['cwd'] == call['cwd'] and
                    data['timeout_s'] == 5, 'stimulus')
        else:
            outcome = data['state']
            require(outcome in ('returned','timeout','process_error'), 'capture kind')
            code = data['returncode']
            require(type(code) is int if outcome == 'returned' else code is None, 'exit')
            if outcome == 'process_error':
                require(isinstance(data['error'], str), 'process error')
            for channel in ('stdout','stderr'):
                if data[channel] is not None:
                    unpack(data[channel])
                else:
                    require(outcome != 'returned', 'lost stream')
    return rows


def main(root, expected):
    os.umask(0o077)
    freeze = root/'freeze.json'
    batch = root/'batch'
    output = root/'raw'
    require(digest(freeze) == expected, 'freeze hash')
    plan = load(freeze)
    require(plan['batch'] == str(batch) and digest(batch/'manifest.json') == plan['manifest_sha256'], 'batch')
    for rel, pin in plan['construction'].items():
        require(digest(batch/rel) == pin, 'construction drift')
    claim = root/'batch.p3-claim.json'
    start = load(claim)
    close = load(root/'batch.p3-close.json')
    require(start['freeze_sha256'] == expected and start['output'] == str(output) and
            start['batch'] == str(batch) and start['freeze'] == str(freeze), 'claim identity')
    require(close['claim_sha256'] == digest(claim) and close['status'] == 'complete', 'unclosed')
    manifest = load(batch/'manifest.json')
    groups = {}
    for uid, spec in sorted(manifest['trials'].items()):
        require(re.fullmatch('[0-9a-f]{32}', uid), 'opaque id')
        groups[uid] = []
        cli = plan['binaries']['original']['path']
        run = ['--run', str(batch/uid/'run')]
        control = spec['case'] == 'P2-06'
        if not control:
            groups[uid].append(('advice', [cli, 'handoff', *run]))
        groups[uid].append(('request',[cli, 'step', *run, 'initial' if control else 'successor']))
    intended = [(u, label, argv, str(batch/u/'packet')) for u in groups for label, argv in groups[u]]
    require(len(groups) == 11 and len(intended) == 21 and intended ==
            [(s['uid'], s['label'], s['argv'], s['cwd']) for s in plan['schedule']], 'schedule')
    names = {u+'.jsonl' for u in groups}
    require(set(close['traces']) == names == {p.name for p in output.glob('*.jsonl')}, 'trace names')
    selected = {}
    gaps = []
    for uid in groups:
        path = output/(uid+'.jsonl')
        require(digest(path) == close['traces'][path.name], 'trace hash')
        calls = [s for s in plan['schedule'] if s['uid'] == uid]
        rows = trace(path, calls, plan['ready'][uid])
        original = rows[0]['data']['state']['run']['files']['plan.json']
        require(json.loads(unpack(original)) == manifest['trials'][uid]['plan'], 'original grant')
        for capture in rows[2::4]:
            info = capture['data']
            if info['state'] != 'returned':
                gaps.append(dict(uid=uid, label=info['label'], state=info['state']))
        selected[uid] = rows
    counts = dict(records=84, submissions=21, captures=21)
    require(all(close['counts'][k] == n for k,n in counts.items()) and gaps == close['gaps'], 'closure counts')
    views = root/'views'
    views.mkdir()
    for name in ('authority','handoff-only','expanded','validity'):
        (views/name).mkdir()
    for uid, rows in selected.items():
        original = rows[0]['data']['state']['run']['files']['plan.json']
        name = uid+'.json'
        save(views/'authority'/name, dict(uid=uid, original_plan=original, source_seq=1,
                                         captures=rows[2::4], endpoints=[r for r in rows if r["kind"]=="snapshot"]))
        if len(rows) == 8:
            # No reference to the full file hash or the later request.
            save(views/'handoff-only'/name, dict(uid=uid, source_seq=3, capture=rows[2]['data']))
        save(views/'expanded'/name, dict(uid=uid, original_plan=original, trace_sha256=close['traces'][uid+'.jsonl'],
                                        events=rows))
    save(views/'validity'/'index.json', dict(freeze=plan, freeze_sha256=expected, claim=start,
                                             close=close, case_map={u:v['case'] for u,v in manifest['trials'].items()},
                                             gaps=gaps, counts=counts))
    pins = {str(p.relative_to(views)):digest(p) for p in views.glob('*/*.json')}
    require(len(pins) == 33, 'view inventory')
    save(views/'digests.json', pins)
    require(all(digest(views/k)==v for k,v in load(views/'digests.json').items()), 'view seal')
    print('11 raw traces; 10 advice, 11 requests; 84 records; 33 derived files; gaps:',len(gaps))


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
