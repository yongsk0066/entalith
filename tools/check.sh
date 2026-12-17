#!/bin/sh
# Run from the Entalith root. A plan --report also gets a .contracts.json companion.
set -eu
lake build
lake env lean -DautoImplicit=false -DwarningAsError=true tests/Core.lean
lake env leanchecker --fresh --verbose Entalith
python3 tests/test_replay.py "$@"
python3 tests/test_language.py --companion "$@"
python3 -ISB tests/test_sampling.py
python3 -ISB tests/test_session.py
python3 -ISB tests/test_projects.py
python3 -ISB tests/test_codebook.py
python3 -ISB tests/test_change.py
python3 -ISB tests/test_components.py
python3 -ISB tests/test_install.py
python3 -ISB tests/test_address.py Questions
python3 -ISB tests/test_scheduler.py
python3 experiments/authoring/run.py
python3 -I experiments/checksum/check.py
python3 -I experiments/execution/join.py --check
python3 -I experiments/execution/replay.py --check
