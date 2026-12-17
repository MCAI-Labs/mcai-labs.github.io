"""Check public entry points without bypassing TLS or following unknown origins."""
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlsplit
from pathlib import Path
from site_url import site_url
import os
import subprocess

base = site_url()
host = urlsplit(base).hostname
hosts = (host, host.removeprefix("www."), "mcai-labs.github.io")
origins = [scheme + "://" + name + "/" for name in hosts for scheme in ("http", "https")]


def verify(url):
    path = urlsplit(url).path[1:]
    trace = []
    for _ in range(3):
        status, to = subprocess.check_output([
            "curl", "-sS", "--retry", "2", "--max-time", "15", "-o", os.devnull,
            "-w", "%{http_code} %{redirect_url}", url
        ], text=True).split(" ", 1)
        trace.append(f"{status} {url}")
        if url == base + path:
            assert status == "200", trace
            if len(trace) > 2:
                print('::warning::Extra redirect ' + ' → '.join(trace))
            return ' → '.join(trace)
        assert status == "301" and to in [origin + path for origin in origins], (trace, to)
        url = to
    raise RuntimeError(trace)


if __name__ == "__main__":
    with ThreadPoolExecutor(4) as pool:
        report = list(pool.map(verify, [origin + path for origin in origins
                                       for path in ("", "rust-course/rs-001/")]))
    print(*report, sep="\n")
    if os.getenv("GITHUB_STEP_SUMMARY"):
        with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as out:
            print("## HTTPS 和 301 跳转", *report, sep="\n\n", file=out)
