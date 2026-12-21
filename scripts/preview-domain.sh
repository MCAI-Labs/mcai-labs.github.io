#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
preview=$(mktemp -d)
trap 'rm -rf "$preview"' EXIT
cp -R assets templates scripts content static "$preview/"
for repo in ai-coding rust-course embedded-rust open-source-lab; do
    mkdir -p "$preview/sources/$repo"
    cp "sources/$repo/README.md" "$preview/sources/$repo/"
done
sed 's|^base_url = .*|base_url = "https://preview.example.org"|' zola.toml > "$preview/zola.toml"
cd "$preview"
zola build
python3 scripts/metadata.py
python3 scripts/check.py
