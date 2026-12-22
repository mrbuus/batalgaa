#!/bin/bash
# Checks all proofs from source with an empty cache, then has `antt-core`, whose slow kernel its authors have verified,
# check every resulting term again. Prints what the theorem NAME states, with all that the statement rests on.
# usage: recheck.sh [NAME]
set -euo pipefail
cd "$(dirname "$0")/.."
bin=.toolchain/antt/target/release
ANTT_CACHE_DIR=$(mktemp -d)
export ANTT_CACHE_DIR
trap 'rm -rf "$ANTT_CACHE_DIR"' EXIT
"$bin/antt" check proof/src >&2
"$bin/antt-core" --allow-native-ext nat,char,string --show "${1:-batalgaa.Main.verify_sound}" "$ANTT_CACHE_DIR"
