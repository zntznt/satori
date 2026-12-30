from oracle import *
import time,tempfile,subprocess,sys,hashlib
from pathlib import Path
B=sys.argv[1]
dumps=lambda x:json.dumps(x,separators=(',',':')).encode()
target=dumps(dict(profile='isolated-reader-v1',host='h1',binary='b1',config='c1',route='a1'))
h=hashlib.sha256(target).hexdigest()
frames=[json.loads(s) for s in Path('base/contract.md').read_text().splitlines() if s.startswith(('{"id":1,"result"', '{"method":"thread/started"', '{"id":2,"result"'))]
assert len(frames)==3
def call(op):
    r=subprocess.run([B,op,str(p)],input=wire if op=='run' else b'',capture_output=True,timeout=3)
    return (r.returncode,r.stdout)
def inspect(want,state):
    rc,out=call('inspect')
    if want==None:assert rc or json.loads(out)['assessment']=='hold';return
    obs=json.loads(out)
    assert not rc and obs['applicability']==state and want.items()<=obs.items(),obs
def trial(name,k='files',mode='normal',ack=S,history=False):
    global p,wire
    t=int(time.time())
    far=t+999
    bind=dict(attempt='p1',binding=h)
    def ev(keys):
        fs=[dict(key=i,source=s,ok=True) for i,s in keys.items()]
        e=dict(**bind,until=far,facts=fs)
        if k in keys:
            f=next(x for x in fs if x['key']==k)
            if mode=='missing':fs.remove(f)
            if mode=='negative':f['ok']=False
            if mode=='withgap':f['ok']=False;fs[:]=[f]
            if mode=='reversed':fs.insert(0,dict(f,ok=False))
            if mode=='mixedsource':f['ok']=False;fs.append(dict(f,source='attester',ok=True))
            if mode=='mixed':fs.extend([dict(f,ok=False)]*3+[dict(f)])
            if mode=='wrong':f['source']='attester'
            if mode=='ignored':fs.append(dict(f,source='attester',ok=False))
            if mode=='dup32' or mode=='dup33':fs.extend([f]*(int(mode[-2:])-len(fs)))
            if mode=='extra':e['extra']=False
            if mode=='cross':f['key']='files' if keys==POST else 'clean'
            if mode=='attempt':e['attempt']='p2'
            if mode=='binding':e['binding']='0'*64
            if mode=='token':f['source']='A'
            if mode=='number':f['ok']=1
            if mode=='expiry':e['until']=t
            if mode=='dupe':return dumps(e).replace(b'"ok":true',b'"ok":false,"ok":true',1)
            if mode=='escaped':return dumps(e).replace(b'"ok":true',br'"o\u006b":false,"ok":true',1)
            if mode=='null':return dumps(e)+b'\0'
            if mode=='missingpost':return b''
        if history and keys==POST:e['until']=t+3
        return dumps(e)
    pre,post=ev(PRE),ev(POST)
    wire=b''.join(dumps(x)+b'\n' for x in frames)
    if ack in (U,'mixed'):wire=wire.replace(b'"isolatedDynamicTools":true,',b'')
    if ack in (C,'mixed'):wire=wire.replace(b'mock-v1',b'mock-v2')
    if ack=='isolation':wire=wire.replace(b'"isolatedDynamicTools":true',b'"isolatedDynamicTools":false')
    if ack=='invalid':wire+=b'x'
    want,start,res=expected(pre,post,h,t,C if ack in ('mixed','isolation') else ack)
    with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
        p=Path(tmp)
        files={'candidate.json':target,'pre.json':pre,'post.json':post,'permit.json':dumps(dict(**bind,expires=t+2 if history else far))}
        for path,data in files.items():
            if data:(p/path).write_bytes(data)
        rc,out=call('run')
        assert bool(out)==start and (rc==0)==bool(want) and (p/'reserved.json').exists()==res and (p/'commit').exists()==bool(want),(rc,len(out),want,res)
        inspect(want,'stale' if mode=='expiry' else 'current')
        if history:
            frozen={n:(p/n).read_bytes() for n in ('reserved.json','report.json','commit')}
            (p/'label.txt').write_bytes(b'new')
            inspect(want,'current')
            for n in ('candidate.json','pre.json','post.json'):
                (p/n).write_bytes(files[n]+b' ')
                inspect(want,'stale')
                (p/n).write_bytes(files[n])
                inspect(want,'current')
            time.sleep(max(0,t+2.05-time.time()))
            inspect(want,'current')
            time.sleep(max(0,t+3.05-time.time()))
            inspect(want,'stale')
            assert all((p/n).read_bytes()==data for n,data in frozen.items())
        if name=='normal':
            (p/'cancelled').touch()
            inspect(want,'stale')
        if name=='files-missing':
            (p/'post.json').write_bytes(b'changed')
            inspect(want,'current')
        print(name,'PASS', 'hold/refuse' if not want else want['assessment'])
trial('normal')
for k in PRE|POST:
    for mode in ('missing','negative','mixed','wrong','ignored'):trial(k+'-'+mode,k,mode)
for k in ['files','clean']:
    for mode in 'dup32 dup33 extra cross attempt binding token number expiry withgap reversed mixedsource dupe escaped null'.split():trial(k+'-'+mode,k,mode)
trial('missingpost','clean','missingpost')
for a in (C,U,'mixed','invalid','isolation'):trial('protocol-'+a,ack=a)
trial('cross-priority','clean','negative',U)
trial('history',history=True)
# Force pre to age after admission, before final evidence collection.
from select import select
with tempfile.TemporaryDirectory(dir=Path.cwd()) as tmp:
    p=Path(tmp)
    t=int(time.time())
    bind=dict(attempt='p1',binding=h)
    def full(keys,limit):
        return dumps(dict(**bind,until=limit,facts=[dict(key=k,source=v,ok=True) for k,v in keys.items()]))
    pre=full(PRE,t+2)
    post=full(POST,t+999)
    for name,data in [('candidate',target),('permit',dumps(dict(**bind,expires=t+999))),('pre',pre),('post',post)]:
        (p/(name+'.json')).write_bytes(data)
    with subprocess.Popen([B,'run',str(p)],stdin=subprocess.PIPE,stdout=subprocess.PIPE) as child:
        try:
            assert select([child.stdout],[],[],1)[0] and child.stdout.read(1)==b'{'
            time.sleep(max(0,t+2.03-time.time()))
            child.communicate(wire,timeout=3)
            assert not child.returncode
        finally:
            if child.poll() is None:child.kill()
    want,_,_=expected(pre,post,h,t)
    want['findings'].update(stage(pre,PRE,h,t+2))
    want['assessment']='inconclusive'
    inspect(want,'stale')
    print('aged-pre PASS inconclusive')
