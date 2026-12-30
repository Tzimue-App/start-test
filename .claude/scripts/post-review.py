#!/usr/bin/env python3
"""Post a review report as a comment on a GitHub issue.

Usage: python3 .claude/scripts/post-review.py REPORT.json [--dry-run]

The report is described in .claude/shared/review-loop.md. The script checks it,
writes the comment, and posts it with `gh issue comment`. It never posts the
same report twice on an issue. With --dry-run it only prints the comment.
"""
import json
import re
import subprocess
import sys

SEVERITIES = ("important", "minor", "pre-existing")
DECISIONS = {
    "fixed": "Fixed",
    "out-of-scope": "Out of scope",
    "not-relevant": "Not relevant",
    "new-idea": "Kept for later",
    "minor-question": "Minor question",
    "critical-question": "**Critical question**",
    "new-issue": "New issue",
}
RESULTS = {"clean": "clean", "stopped": "**stopped**, waiting for a person"}
FIELDS = ("id", "severity", "where", "finding", "decision", "reason")


class ReportError(Exception):
    pass


def check(report):
    """Raise ReportError if the report cannot be posted."""
    if not isinstance(report, dict):
        raise ReportError("the report must be a JSON object")
    if type(report.get("issue")) is not int or report["issue"] < 1:
        raise ReportError("issue must be a number")
    if not isinstance(report.get("title"), str) or not report["title"].strip():
        raise ReportError("title is missing")
    if type(report.get("reviews")) is not int or not 0 <= report["reviews"] <= 3:
        raise ReportError("reviews must be 0, 1, 2 or 3")
    if report.get("result") not in RESULTS:
        raise ReportError("result must be one of: " + ", ".join(RESULTS))
    if not isinstance(report.get("findings"), list):
        raise ReportError("findings must be a list")
    notes = report.get("notes", [])
    if not isinstance(notes, list) or not all(isinstance(n, str) for n in notes):
        raise ReportError("notes must be a list of texts")
    for number, finding in enumerate(report["findings"], 1):
        if not isinstance(finding, dict):
            raise ReportError(f"finding {number} must be an object")
        for field in FIELDS:
            if not isinstance(finding.get(field), str) or not finding[field].strip():
                raise ReportError(f"finding {number}: {field} is missing")
        if finding["severity"] not in SEVERITIES:
            raise ReportError(f"finding {number}: unknown severity {finding['severity']!r}")
        if finding["decision"] not in DECISIONS:
            raise ReportError(f"finding {number}: unknown decision {finding['decision']!r}")
    if "../method" in json.dumps(report):
        raise ReportError("the report names ../method, which is private")


def text(value):
    """Make a text safe on one line of a Markdown table."""
    value = " ".join(value.split()).replace("|", "\\|")
    parts = value.split("`")
    if len(parts) % 2 == 0:  # a backtick is not closed: no code in this text
        parts = ["'".join(parts)]
    for i in range(0, len(parts), 2):  # outside code only
        parts[i] = parts[i].replace("<", "&lt;")
        parts[i] = re.sub(r"@(?=\w)", "@\u200b", parts[i])  # notify nobody
    return "`".join(parts)


def render(report):
    """Return the comment, in Markdown."""
    count = report["reviews"]
    lines = [
        f"### Review: {text(report['title'])}",
        "",
        f"{count} review{'' if count == 1 else 's'}, result: {RESULTS[report['result']]}.",
        "",
    ]
    if report["findings"]:
        lines += [
            "| Id | Severity | Where | Finding | Decision | Reason |",
            "|---|---|---|---|---|---|",
        ]
        for f in report["findings"]:
            cells = [f["id"], f["severity"], f["where"], f["finding"]]
            row = [text(c) for c in cells] + [DECISIONS[f["decision"]], text(f["reason"])]
            lines.append("| " + " | ".join(row) + " |")
    else:
        lines.append("No finding.")
    if report.get("notes"):
        lines += [""] + [f"- {text(note)}" for note in report["notes"]]
    return "\n".join(lines) + "\n"


def gh(*args, stdin=None):
    done = subprocess.run(
        ["gh", *args], input=stdin, capture_output=True, text=True, encoding="utf-8"
    )
    if done.returncode != 0:
        raise ReportError(f"gh {' '.join(args[:2])} failed: {done.stderr.strip()}")
    return done.stdout


def already_posted(issue, body):
    comments = json.loads(gh("issue", "view", str(issue), "--json", "comments"))["comments"]
    return any(c["body"].replace("\r\n", "\n").strip() == body.strip() for c in comments)


def main(argv):
    dry_run = "--dry-run" in argv
    paths = [a for a in argv if a != "--dry-run"]
    if len(paths) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    try:
        with open(paths[0], encoding="utf-8") as file:
            report = json.load(file)
        check(report)
        body = render(report)
        if dry_run:
            sys.stdout.write(body)
        elif already_posted(report["issue"], body):
            print(f"Already posted on #{report['issue']}: nothing done.")
        else:
            issue = str(report["issue"])
            print(gh("issue", "comment", issue, "--body-file", "-", stdin=body).strip())
    except (OSError, ValueError, ReportError) as error:
        print(f"post-review: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
