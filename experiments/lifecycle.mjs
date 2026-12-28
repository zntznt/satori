// Satori design sketch, not a scheduler. One decision for a quiescent commitment.
// No dependencies, I/O beyond test output, or authority to run work.
// The caller has evaluated applicable policy, current evidence and all dependencies.
function next(s) {
  if (s.closed) return 'archive'
  if (s.paused) return 'wait'
  if (s.uncertain) return 'reconcile'
  if (s.met) return s.accepted ? 'close' : 'review'
  if (s.change) return 'amend'
  if (!s.quota) return 'hold'
  if (!s.budget) return 'stop'
  if (s.primary) return 'primary'
  if (s.fallback) return 'fallback'
  return 'blocked'
}

const keys = 'closed paused uncertain met accepted change quota budget primary fallback'.split(' ')
const counts = {}
function check(ok, label) { if (!ok) throw Error(label) }
for (let n = 0; n < 2 ** keys.length; n++) {
  const s = Object.fromEntries(keys.map((k,i)=>[k, Boolean(n & (1 << i))]))
  const action = next(s)
  counts[action] = (counts[action] || 0) + 1
  if (['primary','fallback'].includes(action)) {
    check(!s.closed && !s.paused && !s.uncertain && !s.met && !s.change &&
      s.quota && s.budget && s[action], 'ineligible dispatch '+n)
  }
  if (action === 'close') check(s.met && s.accepted && !s.uncertain, 'false close '+n)
  if (action === 'fallback') check(!s.primary, 'displaced primary '+n)
}
for (const a of 'archive wait reconcile review close amend hold stop primary fallback blocked'.split(' '))
  check(counts[a] > 0, 'unreachable '+a)
const available = {quota:true, budget:true, primary:true, fallback:true}
const fixtures = [
  [{},'primary'], [{primary:false},'fallback'], [{budget:false},'stop'],
  [{quota:false},'hold'], [{met:true},'review'], [{met:true,accepted:true},'close'],
  [{uncertain:true,met:true,accepted:true},'reconcile'], [{change:true},'amend'],
  [{paused:true,uncertain:true},'wait'], [{closed:true},'archive'],
  [{primary:false,fallback:false},'blocked'], [{accepted:true,met:false},'primary']
]
for (const [patch,expected] of fixtures) check(next({...available,...patch}) === expected, expected)
console.log('1024 combinations; 12 examples passed', counts)
