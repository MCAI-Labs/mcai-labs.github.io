"""Seal a single, read-only search report for the private local dashboard."""
from datetime import datetime
import json
import os
from pathlib import Path
import subprocess
import sys
from zoneinfo import ZoneInfo

REPO = "MCAI-Labs/mcai-labs.github.io"
SITE = "https://www.mcai-labs.com/"
# macOS ships LibreSSL under /usr/bin. Use OpenSSL 3 for CMS AEAD.
HOMEBREW = Path("/opt/homebrew/opt/openssl@3/bin/openssl")
OPENSSL = str(HOMEBREW) if sys.platform == "darwin" and HOMEBREW.is_file() else "openssl"
PUBLIC_CERT = Path(__file__).resolve().parents[1] / ".github" / "search-recipient.pem"


def seal(data, certificate=PUBLIC_CERT):
    # No cleartext report on disk, in argv, in the job summary or in the artifact.
    encoded = json.dumps(data, ensure_ascii=False, allow_nan=False).encode()
    if len(encoded) > 512_000:
        raise ValueError("report too large")
    proc = subprocess.run(
        [OPENSSL, "cms", "-encrypt", "-binary", "-outform", "DER", "-aes-256-gcm",
         "-recip", str(certificate), "-keyopt", "rsa_padding_mode:oaep",
         "-keyopt", "rsa_oaep_md:sha256"],
        env={"PATH": os.environ["PATH"]}, input=encoded, capture_output=True, timeout=15,
    )
    if proc.returncode or not proc.stdout or encoded in proc.stdout:
        raise RuntimeError("encryption failed")
    return proc.stdout


def run(engine):
    if (os.environ.get("GITHUB_REPOSITORY") != REPO or os.environ.get("GITHUB_REF") != "refs/heads/main"
            or os.environ.get("GITHUB_EVENT_NAME") not in {"schedule", "workflow_dispatch"}):
        raise ValueError("invalid source")
    from search_console import SITE as configured
    if configured != SITE:
        raise ValueError("invalid site")
    if engine == "google":
        from google_performance import collect
        credential = os.environ.pop("GSC_TOKEN")
    elif engine == "bing":
        from bing_performance import collect
        credential = os.environ.pop("BING_WEBMASTER_API_KEY")
    else:
        raise ValueError("invalid engine")
    if not credential:
        raise ValueError("missing authorization")
    now = datetime.now(ZoneInfo("Asia/Shanghai"))
    metrics = collect(credential, now.date())
    report = dict(schema=1, site=SITE, engine=engine, day=now.date().isoformat(),
                  run_id=int(os.environ["GITHUB_RUN_ID"]), attempt=int(os.environ["GITHUB_RUN_ATTEMPT"]),
                  sha=os.environ["GITHUB_SHA"], metrics=metrics)
    encrypted = seal(report)
    with (Path(os.environ["RUNNER_TEMP"]) / (engine + "-search.cms")).open("xb") as stream:
        stream.write(encrypted)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        run(sys.argv[1])
    except Exception as error:
        # Never print external errors (Bing uses an API key in the URL).
        print("::error::Search report unavailable (" + type(error).__name__ + "). Check read access and response format.")
        sys.exit(1)
