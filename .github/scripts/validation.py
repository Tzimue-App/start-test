"""Fails unless the pull request has the ticked box of the version it carries, or that a hotfix will make."""

import json
import os
import re
import sys

with open("versions.json", encoding="utf-8") as file:
    version = json.load(file)["version"]
hotfix = os.environ["HEAD"].startswith("hotfix/")
if hotfix:  # its version is written after the merge: the next patch
    major, minor, patch = version.split("-")[0].split(".")
    version = f"{major}.{minor}.{int(patch) + 1}"
version = f"v{version}"
box = f"Validated by hand: {version}"
if not re.search(rf"^\s*[-*] \[[xX]\] {re.escape(box)}\s*$", os.environ["BODY"], re.MULTILINE):
    sys.exit(f"::error::Try {'the hotfix' if hotfix else version} by hand, then put this line in the pull request: - [x] {box}")
print(box)
