#!/bin/bash
# rad2v P1 VM setup: prerequisites, pinned Rattle clone, detached bootstrap.
set -euo pipefail
exec > >(tee -a ~/setup.log) 2>&1
COMMIT=3237c1496bb7566637d2bacf51c67d8c984d4e56
sudo apt-get update -qq
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y -qq build-essential git curl zstd tmux time jq python3 >/dev/null
# Bazelisk as bazel
BZV=v1.25.0
sudo curl -fsSL -o /usr/local/bin/bazel https://github.com/bazelbuild/bazelisk/releases/download/$BZV/bazelisk-linux-amd64
sudo chmod +x /usr/local/bin/bazel
# rustup
curl -fsSL https://sh.rustup.rs | sh -s -- -y --profile minimal --default-toolchain none
source ~/.cargo/env
# Pinned clone
mkdir -p ~/src && cd ~/src
git init -q rattle-repo && cd rattle-repo
git remote add origin https://github.com/anthropics/rattle.git
git fetch -q --depth 1 origin $COMMIT
git checkout -q FETCH_HEAD
git rev-parse HEAD
(cd antt && rustup show active-toolchain || rustup toolchain install) 
(cd antt && rustup target add x86_64-unknown-linux-musl)
gcc --version | head -1; bazel --version || true; rustc --version || (cd antt && rustc --version)
