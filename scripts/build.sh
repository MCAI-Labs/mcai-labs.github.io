#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
cargo test --locked
bash scripts/labs.sh
# content is generated. Hand-written pages live in pages/.
rm -rf content
cp -R pages content
cargo run --locked
zola build
python3 scripts/metadata.py
python3 scripts/check.py
