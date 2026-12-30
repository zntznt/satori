from pathlib import Path
from tempfile import TemporaryDirectory
import hashlib,json,subprocess as s,time,select,os,sys
exe=Path('instrumented/qualify').resolve()
frames=[(l+'\n').encode() for l in Path('base/contract.md').read_text().splitlines() if l.startswith('{')]
assert len(frames)==6
wire=b''.join(frames[i] for i in (1,4,5))
sent=b''.join(frames[i] for i in (0,2,3))
names=['reserved.json','report.json','commit']
def digest(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def fixture(d,action):
    def put(file,**obj): (d/file).write_text(json.dumps(obj))
    put('candidate.json',profile='isolated-reader-v1',host='h1',binary='b1',config='c1',route='a1')
    root=dict(binding=digest(d/'candidate.json'),attempt='p1')
    limit=int(time.time())+2
    put('permit.json',**root,expires=limit if action=='expirePermit' else limit+300)
    def facts(source,keys):
        return [dict(source=source,key=k,ok=not (action=='negative' and k=='files')) for k in keys.split()]
    put('pre.json',**root,until=limit if action=='expirePre' else limit+300,facts=facts('host','files config peers channels binary')+facts('account','login route quota included'))
    if action!='missing':
        put('post.json',**root,until=limit if action=='expirePost' else limit+300,facts=facts('observer','reaped clean'))
    return limit

def check(d,edge,action='kill'):
    limit=fixture(d,action)
    def args(mode='run'): return [exe,mode,d]
    def call(mode='run'): return s.run(args(mode),input=wire,capture_output=True,timeout=3)
    marker=d/('gate-'+edge)
    if edge not in ['initialize','thread','normal']:
        marker.touch()
        (d/'stop').touch()
    proc=s.Popen(args(),stdin=s.PIPE,stdout=s.PIPE)
    contender=None
    try:
        seen=b''
        if edge in ['initialize','thread']:
            if edge=='thread': proc.stdin.write(frames[1]);proc.stdin.flush()
            target=frames[0] if edge=='initialize' else sent
            while len(seen)<len(target):
                assert select.select([proc.stdout],[],[],2)[0]
                data=os.read(proc.stdout.fileno(),4096)
                assert data
                seen+=data
        else:
            proc.stdin.write(wire);proc.stdin.close()
            deadline=time.monotonic()+3
            while marker.exists():
                assert time.monotonic()<deadline and proc.poll() is None,edge
                time.sleep(.001)
        if edge in ['launch','commit-linked'] and action=='kill':
            contender=s.Popen(args('run' if edge=='launch' else 'inspect'),stdin=s.DEVNULL,stdout=s.PIPE)
            time.sleep(.05)
            assert contender.poll() is None
        if action=='kill': proc.kill()
        elif edge!='normal':
            if action=='cancel': (d/'cancelled').touch()
            if action.startswith('expire'):
                paused=time.time(); assert paused<limit
                time.sleep(limit-time.time()+.05)
                resumed=time.time(); assert resumed>=limit
            (d/'stop').unlink()
        code=proc.wait(timeout=3)
        seen+=proc.stdout.read()
        if contender:
            out=contender.communicate(timeout=3)[0]
            assert (edge=='launch' and contender.returncode!=0 and not out) or (edge=='commit-linked' and contender.returncode==0 and json.loads(out)['assessment']=='qualified')
    finally:
        for child in [proc,contender]:
            if child and child.poll() is None: child.kill();child.wait()
    if action=='kill': assert code==-9
    assert seen in [b'',frames[0],sent]
    stage=d/'.qualification-stage'
    def state(): return {f.name:(f.stat().st_ino,digest(f)) for f in d.iterdir()}
    snapshot=state()
    n=sum(name in snapshot for name in names)
    assert [name for name in names if name in snapshot]==names[:n]
    alias='-' if not stage.exists() else next((a for a in names[:n] if stage.samefile(d/a)),'private')
    if n:
        r=json.loads((d/names[0]).read_text())
        for k,name in [('binding','candidate'),('permit','permit'),('pre','pre')]: assert r[k]==digest(d/(name+'.json'))
    hist='-'
    if n>=2:
        v=json.loads((d/names[1]).read_text())
        assert v['reservation']==digest(d/names[0]) and v['started']==bool(seen)
        assert v['post']==(digest(d/'post.json') if seen else '')
        hist=v['assessment']
        if action.startswith("expire"):
            print("#",action,"paused",paused,"limit",limit,"resumed",resumed,"report.until",v["until"],"satisfied",list(v["findings"].values()).count("satisfied"))
    if n==3: assert (d/'commit').read_text()==digest(d/names[1])
    i=call('inspect');e=call('explain')
    app='-'
    if n==3:
        obj=json.loads(i.stdout)
        app=obj['applicability']
        assert i.returncode==e.returncode==0 and obj['assessment']==hist and obj['authority']=='none' and hist.encode() in e.stdout
    else: assert i.returncode and e.returncode and not i.stdout and not e.stdout
    assert snapshot==state()
    replay=call()
    if n: assert replay.returncode and not replay.stdout and snapshot==state()
    else: assert not replay.returncode and replay.stdout==sent and (d/'commit').exists()
    print(edge,action,code,seen.count(b'\n'),n,alias,hist,i.returncode,app,replay.returncode,flush=True)
def run(*a):
    with TemporaryDirectory(dir=Path.cwd()/'scratch') as t: check(Path(t),*a)
print('edge action exit sends prefix stage report inspect applicability reentry')
for edge in ['entry','launch','initialize','thread','exchange','post','return']:run(edge)
for name in names:
    for gate in ['written','fileSynced','linked','unlinked','dirSynced']:run(name+'-'+gate)
for action in ['missing','negative','lostAck']:run('normal',action)
for edge in ['reserved.json-dirSynced','post','report.json-dirSynced','commit-fileSynced']:run(edge,'cancel')
for action in ['expirePermit','expirePost']:run('report.json-dirSynced',action)
run('report.json-fileSynced','expirePre')
