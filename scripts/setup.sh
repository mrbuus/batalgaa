#!/bin/bash
# Fetches AnTT at the commit that this project was made with, and builds it into .toolchain.
# Needs git, a C compiler, rustup, 9 GiB of memory and 3 GB of disk. JOBS=N sets how many jobs Cargo runs (2).
set -euo pipefail
cd "$(dirname "$0")/.."
commit=3237c1496bb7566637d2bacf51c67d8c984d4e56

mkdir -p .toolchain
cd .toolchain
if [ ! -d rattle/.git ]; then  # a CI cache may have put the built programs there already
  git init -q rattle
  git -C rattle remote add origin https://github.com/anthropics/rattle
  git -C rattle sparse-checkout set antt
fi
git -C rattle fetch -q --depth 1 --filter=blob:none origin "$commit"
git -C rattle checkout -q --detach "$commit"
ln -sfn rattle/antt antt

if [ -x antt/target/release/antt ] && [ -x antt/target/release/antt-core ]; then
  echo "AnTT is built already"
  exit
fi
cd antt  # rustup reads the version of Rust from this folder
cargo build --release -j "${JOBS:-2}" -p antt -p antt-core
