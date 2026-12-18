"""Only retain public counters and dates, skip non-public repositories by failing closed."""
import json
import subprocess
from pathlib import Path

stats = {}
for name in ["moteframe", "motemq", "wearbase", "gitflow-cli"]:
    result = json.loads(subprocess.check_output(
        ["gh", "api", "repos/byx-darwin/" + name, "--jq",
         "{private,full_name,stargazers_count,forks_count,pushed_at}"], timeout=30))
    if result["private"] or result["full_name"].lower() != "byx-darwin/" + name:
        raise ValueError(name)
    stats[name] = [int(result["stargazers_count"]), int(result["forks_count"]), result["pushed_at"][:10]]
Path("static/projects.json").write_text(json.dumps(stats))
