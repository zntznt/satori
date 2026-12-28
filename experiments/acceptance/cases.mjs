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
  console.log(cases.length + ' checks passed (24 targeted, 64 tables × 2 candidates)');
}
