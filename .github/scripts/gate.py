"""Fails unless every job of the pull request passed, or had nothing to do."""

import json
import os
import sys

needs = json.loads(os.environ["NEEDS"])
outputs = needs["plan"]["outputs"]
# A job may be skipped only when the plan says so: GitHub counts any skipped job as a success
nothing_to_do = {"module": outputs.get("modules") == "[]", "stack": outputs.get("stack") == "false"}

errors = []
for job, data in needs.items():
    result = data["result"]
    passed = result == "success" or (result == "skipped" and nothing_to_do.get(job, False))
    print(f"{job}: {result}")
    if not passed:
        errors.append(f"::error::{job}: {result}")
if errors:
    sys.exit("\n".join(errors))
