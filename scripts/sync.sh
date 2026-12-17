#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p sources
python3 scripts/projects.py
manifest=static/revisions.txt
: > "$manifest"
for repo in ai-coding rust-course embedded-rust open-source-lab; do
  sha=$(gh api "repos/MCAI-Labs/$repo/commits/main" --jq .sha)
  [[ "$sha" =~ ^[0-9a-f]{40}$ ]]
  echo "$repo $sha" >> "$manifest"
done
if [[ "${GITHUB_EVENT_NAME:-}" == schedule ]] &&
  curl -fsSL --max-time 15 "$(python3 scripts/site_url.py)projects.json" | cmp -s static/projects.json - &&
  curl -fsSL --max-time 15 "$(python3 scripts/site_url.py)revisions.txt" | cmp -s "$manifest" -; then
  echo "No new lessons or revisions."
  echo "changed=false" >> "$GITHUB_OUTPUT"
  exit 0
fi
while read -r repo sha; do
  echo "Syncing $repo at $sha"
  dest="sources/$repo"
  stage=$(mktemp -d sources/stage.XXXXXXXX)
  gh api "repos/MCAI-Labs/$repo/tarball/$sha" | tar -xz -C "$stage" --strip-components 1
  test -s "$stage/README.md"
  rm -rf "$dest"
  mv "$stage" "$dest"
  echo "$sha" > "sources/$repo.sha"
done < "$manifest"
if [[ -n "${GITHUB_OUTPUT:-}" ]]; then echo "changed=true" >> "$GITHUB_OUTPUT"; fi
