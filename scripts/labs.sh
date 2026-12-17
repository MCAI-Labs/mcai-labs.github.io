#!/usr/bin/env bash
set -euo pipefail
mkdir -p target
rustc --edition=2024 --test labs/lib.rs -o target/lab-tests
target/lab-tests
rustc --edition=2024 --crate-type=cdylib --target wasm32-unknown-unknown -C opt-level=z -C panic=abort -C strip=symbols labs/lib.rs -o static/labs.wasm
