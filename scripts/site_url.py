"""Read the origin used by Zola without needing a TOML package on Python 3.9."""
from pathlib import Path
import re


def site_url():
    text = Path("zola.toml").read_text()
    match = re.search(r'^base_url\s*=\s*"(https://[a-zA-Z0-9.-]+)/?"\s*$', text, re.M)
    if not match:
        raise ValueError("Expected an HTTPS origin in zola.toml base_url")
    return match[1] + "/"


if __name__ == "__main__":
    print(site_url())
