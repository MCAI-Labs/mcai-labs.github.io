"""Install a Google FILE challenge and verify only the production URL prefix."""
import os
from pathlib import Path
import re
import sys
import time
from urllib.error import URLError

from search_console import SITE, PROPERTY, api, read_live

VERIFY = "https://www.googleapis.com/siteVerification/v1/webResource?verificationMethod=FILE"


def challenge(name):
    if not re.fullmatch(r"google[a-f0-9]{16}\.html", name):
        raise ValueError("Invalid public verification filename")
    return "google-site-verification: " + name


def verify(name, access):
    expected = challenge(name)
    for attempt in range(6):
        try:
            if read_live(SITE + name).strip() == expected:
                break
        except (URLError, TimeoutError, ValueError):
            pass
        if attempt == 5:
            raise RuntimeError("Public verification file not ready")
        time.sleep(10)
    site = {"type": "SITE", "identifier": SITE}
    response = api(access, VERIFY, "POST", {"site": site})
    if response.get("site") != site:
        raise RuntimeError("Unexpected verification target")
    print("Google verified", SITE)


def register(access):
    api(access, PROPERTY, "PUT")
    for attempt in range(8):
        try:
            info = api(access, PROPERTY, "GET")
            if info.get("siteUrl") == SITE and info.get("permissionLevel") == "siteOwner":
                print("Search Console confirmed siteOwner for", SITE)
                return
        except RuntimeError as error:
            if str(error) not in ("Google HTTP 403", "Google HTTP 404"):
                raise
        if attempt < 7:
            time.sleep(10)
    raise RuntimeError("Prefix owner status not confirmed")


if __name__ == "__main__":
    if SITE != "https://www.mcai-labs.com/" or os.getenv("GITHUB_REF") != "refs/heads/main":
        sys.exit("Only the production www prefix on main is allowed")
    if sys.argv[1:] == ["install"]:
        name = os.environ["GSC_PUBLIC_FILE"]
        content = challenge(name)
        Path("public", name).write_text(content)
    elif sys.argv[1:] == ["verify"]:
        verify(os.environ["GSC_PUBLIC_FILE"], os.environ["VERIFY_ACCESS"])
    elif sys.argv[1:] == ["register"]:
        register(os.environ["GSC_TOKEN"])
    else:
        sys.exit("Expected install, verify or register")
