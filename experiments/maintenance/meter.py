"""Record serial commands in one fresh worker per workload, including failures."""
from __future__ import annotations

from datetime import datetime, timezone
import json
import os
from pathlib import Path
import platform
import resource
import subprocess
import sys
from time import perf_counter_ns as clock


def require(truth, message):
    if not truth:
        raise ValueError(message)


def millis(start):
    return round((clock() - start) / 1e6, 3)


def stamp():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


class Meter:
    def __init__(self):
        self.steps = {}
        self.load = round(os.getloadavg()[0], 2)
        self.start = stamp()
        self.tick = clock()
        self.last = self.tick

    def mark(self, name, **extra):
        require(name not in self.steps, name)
        self.steps[name] = dict(ms=millis(self.last), **extra)
        self.last = clock()

    def run(self, name, command, *, code=0, raw=False, cwd=None, env=None):
        begin = clock()
        proc = subprocess.run([sys.executable, "-ISB", *command], stdin=subprocess.DEVNULL,
                              cwd=cwd, env=env, capture_output=True, timeout=600)
        child = millis(begin)
        require(proc.returncode == code, (name, proc.returncode, proc.stderr[-800:], proc.stdout[-800:]))
        result = proc.stdout if raw else json.loads(proc.stdout)
        self.mark(name, command_ms=child, code=proc.returncode)
        return result

    def finish(self, **fields):
        # A worker runs exactly one trial. Children run serially. ru_maxrss
        # is an OS high-water mark, never the sum of simultaneous processes.
        stats = resource.getrusage(resource.RUSAGE_CHILDREN)
        units = 1 if sys.platform == "darwin" else 1024
        return dict(start=self.start, ms=millis(self.tick), load=self.load,
                    peak_bytes=stats.ru_maxrss * units, steps=self.steps, **fields)


def series(script, args, order, body, extra):
    """Don't hide an interrupted series behind the last successful row."""
    if args.worker:
        print(json.dumps(body(*args.worker), sort_keys=True))
        return
    worker = [sys.executable, "-ISB", Path(script).resolve(), *extra]
    header = dict(format="entalith.maintenance/1", machine=platform.machine(),
                  system=platform.system(), python=platform.python_version(), count=len(order))
    with args.out.open("x") as dest:
        print(json.dumps(header, sort_keys=True), file=dest, flush=True)
        for index, task in enumerate(order, 1):
            print(index, *task, stamp(), flush=True)
            try:
                result = subprocess.check_output([*worker, "--worker", *task], timeout=1800)
                trial = json.loads(result)
                require(trial["task"] == list(task), task)
            except Exception:
                print(json.dumps(dict(failed=list(task))), file=dest, flush=True)
                raise
            print(json.dumps(trial, sort_keys=True), file=dest, flush=True)
            print("  elapsed", trial["ms"], "ms", flush=True)
