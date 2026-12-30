"""Recheck framing, cancellation and recovery together on the unmodified binary."""
from pathlib import Path
import sys, json, tempfile, subprocess, select
sys.path.insert(0, "base")
from measure import prepare

exe = Path(sys.argv[1]).resolve(strict=True)
frames = [line for line in Path("base/contract.md").read_bytes().splitlines() if line.startswith(b"{")]
init, hello, ack, start, event, result = frames
for name, line in [('space', result.replace(b':', b': ', 1)), ('CRLF',result+b'\r'), ('cancel',result)]:
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        prepare(d)
        with subprocess.Popen([exe,'run',d],stdin=-1,stdout=-1) as p:
            try:
                assert select.select([p.stdout],[],[],3)[0] and p.stdout.readline()==init+b'\n'
                if name=='cancel':
                    (d/'cancelled').touch()
                out, _ = p.communicate(b'\n'.join([hello,event,line,b'']),timeout=3)
                assert out==ack+b'\n'+start+b'\n'
            finally:
                if p.poll() is None: p.kill()
        v = subprocess.run([exe,'inspect',d],capture_output=True,timeout=3)
        if name=='cancel':
            assert p.returncode==3 and v.returncode and not (d/'commit').exists()
            print(name,'thread/start observed; no commit')
        else:
            view=json.loads(v.stdout)
            assert p.returncode==v.returncode==0
            state=[view[k] for k in ('assessment','applicability','authority')]
            assert state==['qualified','current','none']
            print(name,*state)
        replay=subprocess.run([exe,'run',d],input=b'',capture_output=True,timeout=3)
        assert replay.returncode==2 and not replay.stdout
