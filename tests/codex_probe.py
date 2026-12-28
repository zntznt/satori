"""Optional no-login, no-turn interoperability check. Uses the installed Codex CLI."""
import json
from pathlib import Path
import select
import shutil
import subprocess as sp
import tempfile

ROOT = Path(__file__).resolve().parents[1]


def line(stream):
    if not select.select([stream], [], [], 5)[0]:
        raise TimeoutError("handshake timed out")
    return json.loads(stream.readline(16384))


def send(stream, frame):
    stream.write(json.dumps(frame).encode() + b"\n")
    stream.flush()


def check():
    codex = shutil.which("codex")
    if not codex:
        raise SystemExit("Codex CLI not installed")
    cli = [codex]
    if Path(codex).resolve().suffix == ".js":
        node = shutil.which("node")
        if not node:
            raise SystemExit("Node required by this Codex installation")
        cli.insert(0, node)
    with tempfile.TemporaryDirectory() as home:
        env = dict(HOME=home, CODEX_HOME=home, PATH="/usr/bin:/bin", TMPDIR=home)
        opts = dict(env=env, cwd=home, stdin=sp.PIPE, stdout=sp.PIPE, stderr=sp.DEVNULL)
        with sp.Popen([*cli, "app-server", "--listen", "stdio://"], **opts) as server, \
                sp.Popen([ROOT / "satori", "codex-probe"], **opts) as client:
            try:
                init = line(client.stdout)
                if init.get("method") != "initialize":
                    raise ValueError("not initialization")
                send(server.stdin, init)
                reply = line(server.stdout)
                if reply.get("id") != 1 or not reply.get("result", {}).get("userAgent"):
                    raise ValueError("unexpected initialization response")
                send(client.stdin, reply)
                ack = line(client.stdout)
                if ack != {"method": "initialized", "params": {}}:
                    raise ValueError("unexpected notification")
                send(server.stdin, ack)
                server.stdin.close()
                if client.wait(5) or server.wait(5) or client.stdout.read():
                    raise ValueError("probe did not terminate cleanly")
                print("PASS Codex initialization only; zero thread/turn requests")
            finally:
                for child in (client, server):
                    if child.poll() is None:
                        child.kill()


if __name__ == "__main__":
    check()
