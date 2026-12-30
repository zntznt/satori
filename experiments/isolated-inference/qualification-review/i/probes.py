import signal
signal.alarm(45)
import sys,json,select,subprocess,tempfile
from pathlib import Path
from unittest.mock import patch,Mock
sys.path.insert(0,"base/validation")
import check as c
raw=Path("base/contract.md").read_bytes().split(b"## Simulated wire")[1]
init,hello,ack,start,event,result=[x+b"\n" for x in raw.splitlines() if x.startswith(b"{")]
def observe(name,fn):
    try:fn()
    except (AssertionError,ValueError) as e:print(name,"detected",str(e)[:32])
    else:print(name,"accepted")
for name,b in [
    ("forbidden",start.replace(b"thread/start",b"turn/start")),
    ("number-for-bool",start.replace(b"true",b"1")),
    ("duplicate",start.replace(b'"id":2',b'"id":2,"id":2')),
    ("wrong-order",ack),("missing-LF",start[:-1]),
    ("CRLF",start[:-1]+b"\r\n"),("spaced",start.replace(b":",b": ")),
    ("reordered",c.wire(c.START)),("oversize",b" "*16384+start)
]:
    observe(name,lambda:c.check_frame(b,c.START))
observe("tail",lambda:c.exhaust(b"",b"x"))
def early(split):
    # Prequeue all output before HELLO, vary only read granularity.
    p=c.Peer.__new__(c.Peer)
    p.process=Mock()
    p.pending=b""
    p.left=lambda:1
    queue=bytearray(init+ack+start)
    def read(*args):
        n=len(init) if split and queue.startswith(init) else len(queue)
        data=bytes(queue[:n]); del queue[:n]
        return data
    with patch.object(c,"reserve"),patch.object(c.select,"select",return_value=([1],[],[])),patch.object(c.os,"read",read):
        p.begin(None)
        c.exhaust(p.pending,bytes(queue))
for split in (False,True): observe("early-split" if split else "early-single",lambda:early(split))
if len(sys.argv)==1:sys.exit()
exe=Path(sys.argv[1]).resolve(strict=True)
def run(name,expected,pair=event+result,h=hello,cancel=False,delay=False):
    with tempfile.TemporaryDirectory(dir=".") as root:
        d=c.fixture(Path(root).resolve()/"case")
        with subprocess.Popen([exe,"run",d],cwd=d,stdin=-1,stdout=-1,stderr=-1,bufsize=0) as p:
            try:
                def read(frame):
                    assert select.select([p.stdout],[],[],2)[0] and p.stdout.readline()==frame
                read(init)
                assert (d/"reserved.json").exists()
                if cancel:(d/"cancelled").touch()
                if h==hello:
                    p.stdin.write(h)
                    read(ack);read(start)
                else:pair=h
                if delay:
                    p.stdin.write(pair)
                    assert not select.select([p.stdout],[],[],.1)[0] and not (d/"commit").exists()
                    pair=b"x"
                out,err=p.communicate(pair,timeout=2)
                assert not out
            finally:
                if p.poll() is None:p.kill()
        state="hold" if 0<p.returncode<126 and not (d/"commit").exists() else "unexpected"
        if p.returncode==0 and (d/"commit").exists():
            report=json.loads((d/"report.json").read_bytes())
            state=report["assessment"]+"/"+report["findings"]["protocol"]
        if state!=expected and state==Q:
            view=json.loads(subprocess.check_output([exe,"inspect",d],cwd=d,timeout=2))
            print(name,"inspect",view["assessment"],view["applicability"],view["authority"])
        print(name,expected,state,"OK" if state==expected else "REVIEW")
Q="qualified/satisfied"; R="rejected/contradicted"; U="inconclusive/unknown"; H="hold"
absent=result.replace(b'"isolatedDynamicTools":true,',b'')
run("control",Q)
run("reverse",Q,result+event)
run("wrong-init",H,h=hello.replace(b'"id":1',b'"id":2'))
run("unexpected-init",H,h=hello.replace(b'"unix"',b'"unix","extra":1'))
run("cancel-after-init",H,cancel=True)
run("late-tail",H,delay=True)
run("mismatch",H,event.replace(b"true",b"false")+result)
run("both-false",R,event.replace(b"true",b"false")+result.replace(b"true",b"false",1))
run("both-t2",H,(event+result).replace(b"t1",b"t2"))
run("missing",U,absent+event)
run("missing+wrong",R,absent.replace(b"medium",b"low")+event)
for name,old,new,want in [
    ("null",b'Tools":true',b'Tools":null',H),
    ("escaped-null",b'Tools":true',b'Tool\\u0073":null',H),
    ("escaped-tier",b'Tier"',b'Tie\\u0072"',Q),
    ("missing-tier",b'"serviceTier":null,',b'',H),
    ("escaped-duplicate",b'"model":',b'"mod\\u0065l":"mock-v1","model":',H),
    ("nested-extra",b'"readOnly"',b'"readOnly","x":1',H),
    ("bad-utf8",b'medium',b'\xff',H),
    ("numeric-flag",b'false',b'0',H),
    ("float-id",b'"id":2',b'"id":2.0',H),
    ("trailing-json",b'}\n',b'}{}\n',H),
    ("unrelated",b'"id":2',b'"id":3',H)
]:
    assert old in result
    run(name,want,event+result.replace(old,new))
for n in (16384,16385):
    run(str(n),R if n==16384 else H,event+result.replace(b'[]',b'["'+b'A'*(n-len(result)-2)+b'"]'))
run("spaced-input",H,event+result.replace(b":",b": "))
run("CRLF-input",H,event+result[:-1]+b"\r\n")
run("extra-event",H,event+event+result)
run("unexpected-method",H,event.replace(b"thread/started",b"mock/unexpected")+result)
