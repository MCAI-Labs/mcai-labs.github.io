#!/usr/bin/env bash
set -euo pipefail
base=$(python3 scripts/site_url.py)
report=$(mktemp)
trap 'rm -f "$report"' EXIT
for page in "" labs/; do
  lighthouse "$base$page" --quiet --chrome-flags="--headless --disable-dev-shm-usage" \
    --only-categories=performance,accessibility,seo --output=json --output-path="$report"
  python3 - "$report" <<'PY'
import json, os, sys
data = json.load(open(sys.argv[1]))
assert not data.get('runtimeError') and data['finalDisplayedUrl'] == data['requestedUrl']
scores = {k: round(v['score']*100) for k,v in data['categories'].items()}
line = data['finalDisplayedUrl'] + '　' + ' · '.join(f'{k} {v}' for k,v in scores.items())
print(line)
if os.getenv('GITHUB_STEP_SUMMARY'):
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as out:
        print(line, file=out)
if min(scores.values()) < 80:
    print('::warning::Lighthouse score below 80')
PY
done
