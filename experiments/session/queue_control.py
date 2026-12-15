"""Test-only launch with one or both optimizations switched off."""
from pathlib import Path
import runpy
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT)]
from frontend import Analyzer
from server.scheduler import AnalysisQueue

arm = sys.argv.pop(1)
if arm.startswith("fifo"):
    AnalysisQueue.overtakes = 0
if arm.endswith("full"):
    original = Analyzer.query

    async def verbose(self, text, selected=None, *, compact=False):
        return await original(self, text, selected, compact=False)

    Analyzer.query = verbose
runpy.run_path(str(ROOT / "bin/entalith-lsp"), run_name="__main__")
