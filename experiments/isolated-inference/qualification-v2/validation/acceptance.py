import os,sys,tempfile,time,json,subprocess,hashlib,types
from pathlib import Path
binary = Path(sys.argv[1]).resolve(strict=True)
import check as c
init,hello,ack,start,event,res=[s+b'\n' for s in Path('../qualification/contract.md').read_bytes().splitlines() if s.startswith(b'{')]
for size in [len(init)-1,len(init),len(init)+1]:
    rd,wr=os.pipe()
    os.write(wr,init+b'{')
    with os.fdopen(rd,'rb',buffering=0) as f:
        p=c.Peer.__new__(c.Peer)
        p.process=types.SimpleNamespace(stdout=f)
        p.deadline=time.monotonic()+1
        p.pending=b''
        p.expect(json.loads(init),size)
        try:p.silent()
        except AssertionError as err:
            expected = 'premature queued output or EOF' if size == len(init) else 'premature buffered output'
            assert str(err) == expected, err
            print('partial prequeue',size,err)
        else: raise AssertionError('missed')
    os.close(wr)
def test(label,reply,want,identity=hello):
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp).resolve()
        def put(name,obj):
            raw=json.dumps(obj).encode()
            (d/(name+'.json')).write_bytes(raw)
            return hashlib.sha256(raw).hexdigest()
        ids=dict(attempt='o1',binding=put('candidate',dict(profile='isolated-reader-v1',host='o',binary='o',config='o',route='o')))
        t=int(time.time())+90
        put('permit',dict(ids,expires=t))
        for stage,groups in [('pre',{'host':'files config peers channels binary','account':'login route quota included'}),('post',{'observer':'clean reaped'})]:
            put(stage,dict(ids,until=t,facts=[dict(key=k,source=s,ok=True) for s,l in groups.items() for k in l.split()]))
        def run(verb,data=b''):
            return subprocess.run([binary,verb,d],input=data,capture_output=True,timeout=3)
        proc=run('run',identity+reply+event)
        assert proc.stdout==init+ack+start and (d/'reserved.json').exists()
        view=run('inspect')
        if (d/'commit').exists():
            report=(d/'report.json').read_bytes()
            assert hashlib.sha256(report).hexdigest()==(d/'commit').read_text()
            assert proc.returncode==view.returncode==0
            obj=json.loads(view.stdout)
            assert obj['authority']=='none' and obj['applicability']=='current'
            got=obj['assessment']
        else:
            assert 0<proc.returncode<126 and (view.returncode or json.loads(view.stdout)['assessment']=='hold')
            got='hold'
        replay=run('run')
        assert replay.returncode and not replay.stdout
        assert want == got, (label, want, got)
        print(label,got,'OK')
esc=res.replace(b'result',br'res\u0075lt').replace(b'serviceTier',br'serviceTie\u0072').replace(b'isolatedDynamicTools',br'isolatedDynamicTool\u0073')
for bad in [b'18446744073709551618',b'02',b'2e0',b'+2']:
    test('bad id '+str(bad),res.replace(b'"id":2',b'"id":'+bad),'hold')
test('raw tab in value',res.replace(b'mock-v1',b'mock\tv1'),'hold')
test('raw NUL in value',res.replace(b'mock-v1',b'mock\0v1'),'hold')
test('escaped keys',esc,'qualified',hello.replace(b'id',br'\u0069d'))
test('escaped null',esc.replace(b'Tool\\u0073":true',b'Tool\\u0073":null'),'hold')
test('duplicate null first',esc.replace(b'"thread":',b'"isolatedDynamicTools":null,"thread":'),'hold')
test('duplicate null last',esc.replace(b'"model":',b'"isolatedDynamicTools":null,"model":'),'hold')
test('escaped NUL',res.replace(b'mock-v1',br'mock-v1\u0000'),'rejected')
test('malformed utf8',res.replace(b'mock-v1',b'mock-v1\xc0\xaf'),'hold')
test('escaped nonBMP',res.replace(b'mock-v1',br'\ud83c\udf33'),'rejected')
for n in [16384,16385]:
    alt=res.replace(b'mock-v1','🌳'.encode())
    test('byte boundary '+str(n),b'\t'*(n-len(alt))+alt,'rejected' if n==16384 else 'hold')
