"""Small framed client for exercising a separate production server process."""
import json
from pathlib import Path
import queue
import subprocess
import sys
import threading
import time

ROOT = Path(__file__).resolve().parents[1]


def launcher(*args):
    return [sys.executable, "-ISB", ROOT / "bin/entalith-lsp", *args]


class Wire:
    def __init__(self, folder, *args, command=None):
        self.log = []
        self.responses = {}
        self.replies = []
        self.queue = queue.Queue()
        self.seq = 0
        self.process = subprocess.Popen(command or launcher(*args), cwd=folder,
                                        stdin=subprocess.PIPE, stdout=subprocess.PIPE)
        self.thread = threading.Thread(target=self.read, daemon=True)
        self.thread.start()

    def read(self):
        try:
            while True:
                header = self.process.stdout.readline()
                if not header:
                    break
                length = int(header.split(b":")[1])
                if self.process.stdout.readline() != b"\r\n":
                    raise ValueError("invalid server frame")
                self.queue.put(json.loads(self.process.stdout.read(length)))
        finally:
            self.queue.put(None)

    def write(self, body):
        payload = f"Content-Length: {len(body)}\r\nContent-Type: application/vscode-jsonrpc; charset=utf-8\r\n\r\n"
        self.process.stdin.write(payload.encode() + body)
        self.process.stdin.flush()

    def send(self, method, params=None, *, notify=False):
        data = dict(jsonrpc="2.0", method=method, params=params or {})
        if not notify:
            self.seq += 1
            data["id"] = self.seq
        self.write(json.dumps(data, ensure_ascii=False).encode())
        return self.seq

    def notify(self, method, params):
        self.send(method, params, notify=True)

    def receive(self, request, timeout=90):
        deadline = time.monotonic() + timeout
        while request not in self.responses:
            m = self.queue.get(timeout=max(0, deadline-time.monotonic()))
            if m is None:
                raise RuntimeError("server exited without a response")
            if "id" not in m:
                self.log.append(m)
            else:
                self.replies.append(m["id"])
                self.responses[m["id"]] = m
        return self.responses.pop(request)

    def call(self, *args, timeout=90):
        m = self.receive(self.send(*args), timeout)
        if "error" in m:
            raise AssertionError(m)
        return m["result"]

    def stop(self):
        try:
            if self.process.poll() is None:
                self.call("shutdown")
                self.notify("exit", {})
                if self.process.wait(timeout=20):
                    raise AssertionError("nonzero server exit")
        finally:
            if self.process.poll() is None:
                self.process.kill()
                self.process.wait()
            self.process.stdin.close()
            self.thread.join(timeout=5)
            self.process.stdout.close()
