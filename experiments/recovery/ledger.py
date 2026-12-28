"""Linux experiment: only run inside an isolated directory from check.py."""
import fcntl
import os
from pathlib import Path
import sys

HEADER = "objective export v1 attempts=1\n"


def gate(at, point):
    if at == point:
        print("ready", flush=True)
        sys.stdin.buffer.read(1)


def apply(action, who, at):
    log = Path("events").read_bytes().decode()
    if log == HEADER:
        if action == "status":
            return "open"
        if action != "claim":
            return "denied"
        result = "grant"
    else:
        for owner in ("A", "B"):
            claimed = HEADER + f"claim {owner}\n"
            received = claimed + f"receipt {owner}\n"
            accepted = received + f"accept {owner}\n"
            states = {claimed: "pending", received: "review", accepted: "closed"}
            if log not in states:
                continue
            if action == "status":
                return f"{states[log]} {owner}"
            if who != owner:
                return "denied"
            if action == "claim" or f"{action} {owner}\n" in log:
                return "replay"
            if action == "receipt" and log == claimed:
                result = "review"
            elif action == "accept" and log == received:
                result = "closed"
            else:
                return "denied"
            break
        else:
            return "corrupt"

    with open("new", "wb") as tmp:
        tmp.write((log + action).encode())
        tmp.flush()
        gate(at, "partial")
        tmp.write(f" {who}\n".encode())
        tmp.flush()
        os.fsync(tmp.fileno())
    gate(at, "prepared")
    os.replace("new", "events")
    directory = os.open(".", os.O_RDONLY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    gate(at, "committed")
    return result


if __name__ == "__main__":
    action, who, at = sys.argv[1:]
    if action not in ("claim", "receipt", "accept", "status") or who not in ("A", "B"):
        sys.exit(2)
    gate(at, "start")
    with open("lock", "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        print(apply(action, who, at))
