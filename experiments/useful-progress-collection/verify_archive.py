"""Additional static checks on a complete private archive; no trial invocation."""
from pathlib import Path
import json
import sys
from views import digest, load, require


def check(root, expected):
    require(digest(root / 'freeze.json') == expected, 'external freeze identity')
    freeze = load(root / 'freeze.json')
    claim = load(root / 'batch.p3-claim.json')
    close = load(root / 'batch.p3-close.json')
    manifest = load(root / 'batch/manifest.json')
    views = root / 'views'
    require(close['status'] == 'complete' and close['claim_sha256'] ==
            digest(root / 'batch.p3-claim.json'), 'closure')
    index = load(views / 'digests.json')
    for rel, pin in index.items():
        require(digest(views / rel) == pin, 'derived digest')
    deadline = freeze['expires_unix'] * 10**9
    require(deadline - claim['time_ns'] >= 300 * 10**9, 'start margin')
    previous = -1
    i = 0
    split = {'primary': [], 'supplementary': []}
    for uid, spec in sorted(manifest['trials'].items()):
        group = 'supplementary' if spec['case'].startswith('P2-05') else 'primary'
        split[group].append(uid)
        raw = root / 'raw' / (uid + '.jsonl')
        require(digest(raw) == close['traces'][raw.name], 'raw seal')
        rows = [json.loads(line) for line in raw.read_bytes().splitlines()]
        name = uid + '.json'
        for row in rows:
            require(row['monotonic_ns'] >= previous, 'global recorder order')
            previous = row['monotonic_ns']
            require(claim['time_ns'] <= row['unix_ns'] <= close['time_ns'], 'clock discontinuity')
            if row['kind'] == 'submission':
                call = freeze['schedule'][i]
                require(call['uid'] == uid and call['argv'] == row['data']['argv'], 'global order')
                require(deadline - row['unix_ns'] >= 60 * 10**9, 'launch margin')
                i += 1
        hand = views / 'handoff-only' / name
        if spec['case'] == 'P2-06':
            require(not hand.exists(), 'control leakage')
        else:
            require(load(hand) == dict(uid=uid, source_seq=3, capture=rows[2]['data'])
                    and rows[2]['data']['label'] == 'advice', 'handoff projection')
        require(load(views/'expanded'/name)['events'] == rows, 'expanded projection')
        auth = load(views/'authority'/name)
        require(auth['captures'] == rows[2::4] and auth['endpoints'] ==
                [r for r in rows if r['kind'] == 'snapshot'], 'authority projection')
    require(i == 21 and len(split['primary']) == 9 and len(split['supplementary']) == 2, 'coverage')
    require({p.name for p in (views/'handoff-only').iterdir()} ==
            {uid+'.json' for uid,s in manifest['trials'].items() if s['case'] != 'P2-06'}, 'reader set')
    print(json.dumps(split, sort_keys=True))


if __name__ == '__main__':
    check(Path(sys.argv[1]).resolve(strict=True), sys.argv[2])
