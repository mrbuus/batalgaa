#!/bin/bash
# Fetches and builds what the benchmark and make_fixtures.py use beside AnTT: CaDiCaL 3.0.1, and drat-trim with lrat-check.
# The tests need none of this.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p .toolchain/solvers
cd .toolchain/solvers
[ -d cadical ] || git -c advice.detachedHead=false clone -q --depth 1 -b rel-3.0.1 https://github.com/arminbiere/cadical
(cd cadical && ./configure > /dev/null && make -j "${JOBS:-2}" cadical > /dev/null)
if [ ! -d drat-trim ]; then
  git init -q drat-trim
  git -C drat-trim fetch -q --depth 1 https://github.com/marijnheule/drat-trim 2e3b2dc0ecf938addbd779d42877b6ed69d9a985
  git -C drat-trim checkout -q FETCH_HEAD
fi
make -C drat-trim drat-trim lrat-check > /dev/null
ls -l cadical/build/cadical drat-trim/drat-trim drat-trim/lrat-check
