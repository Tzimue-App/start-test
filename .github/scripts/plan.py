"""Checks where a pull request comes from, and prints what to test for it."""

import json
import os
import subprocess
import sys

base, head = os.environ["BASE"], os.environ["HEAD"]
SOURCES = {"dev": ("milestone/", "config/", "backmerge/"), "test": ("dev", "backmerge/"), "main": ("test", "hotfix/")}

allowed = SOURCES.get(base)
if allowed and not any(head.startswith(a) if a.endswith("/") else head == a for a in allowed):
    sys.exit(f"::error::a pull request into {base} comes from {' or '.join(allowed)}, not from {head}")
if not allowed and (head in SOURCES or head.startswith("milestone/")):
    sys.exit(f"::error::a pull request into {base} comes from the branch of an issue, not from {head}")

with open("versions.json", encoding="utf-8") as file:
    modules = [{"name": name, "folder": os.path.dirname(path) or "."}
               for name, path in json.load(file)["modules"].items()]

# Into a milestone, only the modules changed. A file shared by all of them counts for all
if not allowed:
    files = subprocess.run(["git", "diff", "--name-only", f"origin/{base}...HEAD"],
                           check=True, capture_output=True, text=True).stdout.splitlines()

    def owns(module, path):
        return module["folder"] == "." or path.startswith(module["folder"] + "/")

    shared = [f for f in files if not any(owns(m, f) for m in modules)
              and not f.endswith(".md") and not f.startswith(".claude/")]
    if shared:
        print(f"every module is tested: {shared[0]} is shared")
    else:
        modules = [m for m in modules if any(owns(m, f) for f in files)]

output = f"modules={json.dumps(modules)}\nstack={'true' if allowed else 'false'}\n"
print(output)
with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as file:
    file.write(output)
