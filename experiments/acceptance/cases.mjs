// All examples are synthetic. Expected answers are kept out of candidate input.
import { spawn } from 'node:child_process';
import assert from 'node:assert/strict';

const cases = [];
const add = (name, input, expected) => cases.push({ name, input, expected });
const target = { objective: 'explain-export', terms: 'v1', subject: 'B' };
const agreement = {
  ...target, packet: 'p3', owner: 'owner',
  requires: { reproduction: 'runner', comparison: 'runner', explanation: 'reviewer' },
};
const evidence = Object.entries(agreement.requires).map(([criterion, source]) => ({
  ...target, criterion, source, current: true, verdict: 'pass',
}));
const decision = { ...target, packet: 'p3', actor: 'owner', choice: 'accept' };
const base = { agreement, evidence, decision, pending: false };
const row = fields => ({ ...evidence[1], ...fields });
const changed = fields => ({ ...base, evidence: [evidence[0], row(fields), evidence[2]] });
const vote = fields => ({ ...base, decision: { ...decision, ...fields } });

add('accepted', base, 'close');
add('no evidence', { ...base, evidence: [] }, 'incomplete');
add('other candidate', changed({ subject: 'A' }), 'incomplete');
add('other objective', changed({ objective: 'check-schema' }), 'incomplete');
add('old terms', changed({ terms: 'v0' }), 'incomplete');
add('wrong source', changed({ source: 'author' }), 'incomplete');
add('withdrawn', changed({ current: false }), 'incomplete');
add('failed', changed({ verdict: 'fail' }), 'failed');
add('uncertain', changed({ verdict: 'inconclusive' }), 'incomplete');
add('no decision', { ...base, decision: null }, 'review');
add('approval by author', vote({ actor: 'author' }), 'review');
add('stale packet', vote({ packet: 'p2' }), 'review');
add('stale approval', vote({ terms: 'v0' }), 'review');
add('approval for A', vote({ subject: 'A' }), 'review');
add('other objective approval', vote({ objective: 'check-schema' }), 'review');
add('rejected', vote({ choice: 'reject' }), 'rejected');
add('unknown effect', { ...base, pending: true }, 'reconcile');
add('empty requirements', { ...base, agreement: { ...agreement, requires: {} } }, 'invalid');
const disputed = [...evidence, row({ verdict: 'fail' })];
add('conflict', { ...base, evidence: disputed }, 'conflict');
add('reversed', { ...base, evidence: [...disputed].reverse() }, 'conflict');
add('irrelevant failure', { ...base, evidence: [...evidence, row({ subject: 'A', verdict: 'fail' })] }, 'close');
add('unknown effect before conflict', { ...base, pending: true, evidence: disputed }, 'reconcile');
add('duplicate does not fill gap', { ...base, evidence: [row({}), row({}), row({})] }, 'incomplete');
add('custom criterion', { ...base, agreement: { ...agreement, requires: { silhouette: 'artist' } },
  evidence: [row({ criterion: 'silhouette', source: 'artist' })] }, 'close');

// Six bits describe every subset of three passes on each of two versions.
// Nominate each version in turn. Only that version's three bits should matter.
for (let mask = 0; mask < 64; mask++) {
  const records = ['A', 'B'].flatMap((subject, j) => evidence
    .filter((_, i) => mask & (1 << (3 * j + i)))
    .map(record => ({ ...record, subject })));
  for (const [j, subject] of ['A', 'B'].entries()) {
    add('table ' + mask + ' subject ' + subject, {
      ...base, evidence: records, agreement: { ...agreement, subject },
      decision: { ...decision, subject },
    }, ((mask >> (3 * j)) & 7) === 7 ? 'close' : 'incomplete');
  }
}

// Bloodwork 02: independent foundations for one required criterion.
const ancestry = (reports, overrides = {}) => ({
  ...base, agreement: { ...agreement, corroborate: 'comparison' },
  evidence: [evidence[0], ...reports, evidence[2]], ...overrides,
});
const from = (...origins) => row({ origins });
const x = from('patent');
const y = from('measurement');
const xy = from('patent', 'measurement');
const samples = [
  ['one claim', [x], 'incomplete'],
  ['two reports, same root', [x, x], 'incomplete'],
  ['one report, two roots', [xy], 'incomplete'],
  ['two known disjoint roots', [x, y], 'close'],
  ['partial overlap', [xy, from('measurement', 'survey')], 'incomplete'],
  ['later pair can qualify', [xy, x, y], 'close'],
  ['unknown lineage', [x, row({})], 'incomplete'],
  ['empty lineage', [x, from()], 'incomplete'],
  ['null lineage', [x, row({ origins: null })], 'incomplete'],
  ['unknown component', [x, from('', 'survey')], 'incomplete'],
  ['repeated roots', [x, from('patent', 'patent')], 'incomplete'],
  ['withdrawn support', [x, { ...y, current: false }], 'incomplete'],
  ['other candidate support', [x, { ...y, subject: 'A' }], 'incomplete'],
  ['other source role', [x, { ...y, source: 'author' }], 'incomplete'],
  ['another criterion', [x, { ...y, criterion: 'reproduction' }], 'incomplete'],
  ['conflict despite pair', [x, y, row({ verdict: 'fail' })], 'conflict'],
  ['failure without roots', [row({ verdict: 'fail' })], 'failed'],
  ['uncertain despite pair', [x, y, row({ verdict: 'inconclusive' })], 'incomplete'],
];
for (const [name, reports, expected] of samples) add(name, ancestry(reports), expected);
add('unknown criterion', ancestry([x, y], {
  agreement: { ...agreement, corroborate: 'missing' },
}), 'invalid');
add('owner still required', ancestry([x, y], { decision: null }), 'review');
add('owner cannot waive', ancestry([x], { decision }), 'incomplete');
add('pending before missing support', ancestry([x], { pending: true }), 'reconcile');
add('custom corroboration', ancestry([x], {
  agreement: { ...agreement, requires: { style: 'artist' }, corroborate: 'style' },
  evidence: [x, y].map(r => ({ ...r, criterion: 'style', source: 'artist' })),
}), 'close');
add('unrelated pass cannot repair', ancestry([x], {
  evidence: [x, { ...evidence[0], origins: ['study'] }, evidence[2]],
}), 'incomplete');

// Independent oracle: three reports, each one of eight subsets of three roots.
const roots = ['A', 'B', 'C'];
const report = mask => from(...roots.filter((_, i) => (1 << i) & mask));
const distinct = (a, b) => a !== 0 && b !== 0 && (a & b) === 0;
for (let i = 0; i < 512; i++) {
  const a = i & 7, b = (i >> 3) & 7, c = i >> 6;
  const ok = distinct(a, b) || distinct(a, c) || distinct(b, c);
  add('origin table ' + i, ancestry([a, b, c].map(report)), ok ? 'close' : 'incomplete');
}

const input = cases.map(c => JSON.stringify(c.input)).join('\n') + '\n';
const [command, ...args] = process.argv.slice(2);
if (!command) {
  process.stdout.write(input);
} else {
  const child = spawn(command, args, { stdio: ["pipe", "pipe", "inherit"], timeout: 30000 });
  const exited = new Promise((resolve, reject) => {
    child.on("error", reject);
    child.stdin.on("error", reject);
    child.on("close", resolve);
  });
  let output = "";
  child.stdout.setEncoding("utf8");
  child.stdout.on("data", chunk => { output += chunk; });
  child.stdin.end(input);
  assert.equal(await exited, 0, "candidate failed or timed out");
  const lines = output.trimEnd().split(/\r?\n/);
  assert.equal(lines.length, cases.length, 'expected one result per case');
  cases.forEach(({ name, expected }, i) => assert.equal(lines[i], expected, name));
  console.log(cases.length + ' checks passed (152 original, 24 origin examples, 512 origin tables)');
}
