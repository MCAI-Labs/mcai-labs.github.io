"""Only retain public counters and dates, never authenticated repository data."""
import json
import subprocess
from pathlib import Path

stats = {}
for name in ["moteframe", "motemq", "wearbase", "gitflow-cli"]:
    result = json.loads(subprocess.check_output(
        ["curl", "-fsSL", "--max-time", "15", "--retry", "2",
         "https://api.github.com/repos/byx-darwin/" + name]))
    if result["private"] or result["full_name"].lower() != "byx-darwin/" + name:
        raise ValueError(name)
    stats[name] = [int(result["stargazers_count"]), int(result["forks_count"]), result["pushed_at"][:10]]
Path("static/projects.json").write_text(json.dumps(stats))
