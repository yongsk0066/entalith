#!/bin/sh
# From the Entalith root. Pass --qristal <checkout> for the two external proofs.
set -eu
lake build
lake env lean -DautoImplicit=false -DwarningAsError=true tests/Core.lean
lake env leanchecker --fresh --verbose Entalith
python3 tests/test_replay.py "$@"
