"""Writes the test reports of a pull request, from the results kept by suite.sh.

report.py html <folder of a module> <its name> <page to write>    the full report of a module
report.py comment <folder of all the results> <comment to write>  the summary, for the pull request
"""

import json
import os
import re
import shutil
import sys
import xml.etree.ElementTree as ET
from html import escape
from pathlib import Path

MARKER = "<!-- test-report -->"  # how the pipeline finds its comment again
MAX_FAILURES = 30
MAX_OUTPUT = 500_000  # characters of a log kept in the page: its end
SUITES = ("lint", "unit", "integration", "e2e")
STACK = "whole-stack"
RESULTS = {"success": "✅ passed", "failure": "❌ failed", None: "⚪ not run"}
MARKS = {"failed": "❌", "skipped": "⚪", "passed": "✅"}
STYLE = """
:root { color-scheme: light dark; }
body { font: 15px/1.5 system-ui, sans-serif; max-width: 70rem; margin: 2rem auto; padding: 0 1rem; }
table { border-collapse: collapse; } th, td { text-align: left; padding: .3rem 1rem .3rem 0; border-bottom: 1px solid #8886; }
summary { cursor: pointer; padding: .2rem 0; } details details { margin-left: 1.2rem; }
pre { background: #8882; padding: .8rem; overflow-x: auto; white-space: pre-wrap; overflow-wrap: anywhere; }
small { opacity: .7; }
"""


def read_suite(folder):
    """Returns the result of a suite, its tests (None without a JUnit file) and the files that cannot be read."""
    result = folder / "result"
    result = result.read_text(encoding="utf-8").strip() if result.is_file() else None
    tests, unreadable = None, []
    for path in sorted(folder.rglob("*.xml")):
        try:
            cases = list(ET.parse(path).getroot().iter("testcase"))
        except ET.ParseError:
            unreadable.append(path.name)
            continue
        tests = tests or []
        for case in cases:
            problem = next((child for child in case if child.tag in ("failure", "error")), None)
            skipped = case.find("skipped")
            detail = problem if problem is not None else skipped
            tests.append({
                "group": case.get("classname") or "", "name": case.get("name") or "", "time": case.get("time") or "",
                "state": "failed" if problem is not None else "skipped" if skipped is not None else "passed",
                "message": "" if detail is None else detail.get("message") or "",
                "trace": "" if detail is None else (detail.text or "").strip(),
                "output": "\n".join((child.text or "").strip() for child in case
                                    if child.tag in ("system-out", "system-err")).strip()})
    return result, tests, unreadable


def count(tests, state):
    return sum(test["state"] == state for test in tests)


def numbers(tests):
    if tests is None:
        return ["–"] * 4
    return [str(n) for n in (len(tests), *(count(tests, state) for state in ("passed", "failed", "skipped")))]


# The page of a module

def html_test(test):
    title = f"{MARKS[test['state']]} {escape(test['name'])}" + (f" <small>{escape(test['time'])} s</small>" if test["time"] else "")
    # The trace often starts with the message
    texts = [text for text in (test["message"] if test["message"] not in test["trace"] else "", test["trace"], test["output"]) if text]
    if not texts:
        return f"<div>{title}</div>"
    return (f"<details{' open' if test['state'] == 'failed' else ''}><summary>{title}</summary>"
            + "".join(f"<pre>{escape(text)}</pre>" for text in texts) + "</details>")


def html_suite(folder, suite):
    result, tests, unreadable = read_suite(folder / suite)
    parts = [f"<h2>{suite}: {RESULTS.get(result, RESULTS['failure'])}</h2>"]
    parts += [f"<p>{escape(name)} is not a valid JUnit file.</p>" for name in unreadable]
    groups = {}
    for test in tests or []:
        groups.setdefault(test["group"], []).append(test)
    # What failed comes first, and open
    for group, members in sorted(groups.items(), key=lambda item: (not count(item[1], "failed"), item[0])):
        failed = count(members, "failed")
        parts.append(f"<details{' open' if failed else ''}><summary>{MARKS['failed' if failed else 'passed']} "
                     f"<b>{escape(group) or 'tests'}</b> <small>{len(members)} tests, {failed} failed</small></summary>"
                     + "".join(html_test(test) for test in sorted(members, key=lambda t: t["state"] != "failed"))
                     + "</details>")
    log = folder / suite / "output.log"
    if log.is_file():
        text = re.sub(r"\x1b\[[0-9;?]*[A-Za-z]", "", log.read_text(encoding="utf-8", errors="replace"))
        cut = "The start is cut: see the logs of the run.\n" if len(text) > MAX_OUTPUT else ""
        parts.append(f"<details><summary>Output of the command</summary><pre>{cut}{escape(text[-MAX_OUTPUT:])}</pre></details>")
    return "\n".join(parts), f"<tr><td>{suite}<td>{RESULTS.get(result, RESULTS['failure'])}<td>{'<td>'.join(numbers(tests))}</tr>"


def html(folder, name, page):
    if (folder / "report.html").is_file():
        shutil.move(folder / "report.html", page)
        return
    suites = [html_suite(folder, suite) for suite in SUITES if (folder / suite).is_dir()]
    if suites:
        title = f"Test report: {escape(name)}"
        page.write_text(f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title><style>{STYLE}</style></head>
<body>
<h1>{title}</h1>
<table><tr><th>Suite<th>Result<th>Tests<th>Passed<th>Failed<th>Skipped</tr>
{''.join(row for _, row in suites)}</table>
{''.join(body for body, _ in suites)}
</body>
</html>
""", encoding="utf-8")


# The comment

def code(text, size):
    """Text from a test, as code: it can hold no Markdown and notify nobody."""
    text = re.sub(r"\s+", " ", text.replace("`", "'")).strip()
    return f"`{text[:size]}{'…' if len(text) > size else ''}`"


def comment(folder, needs):
    outputs = needs["plan"].get("outputs", {})
    names = [module["name"] for module in json.loads(outputs.get("modules") or "[]")]
    suites = [(name, suite) for name in names for suite in ("lint", "unit", "integration")]
    if outputs.get("stack") == "true":
        names.append(STACK)
        suites.append((STACK, "e2e"))

    rows, failures, links = [], [], []
    for name, suite in suites:
        result, tests, unreadable = read_suite(folder / name / suite)
        rows.append(f"| {name} | {suite} | {RESULTS.get(result, RESULTS['failure'])} | {' | '.join(numbers(tests))} |")
        failures += [f"- {name}, {suite}: {code(file, 100)} is not a valid JUnit file" for file in unreadable]
        for test in tests or []:
            if test["state"] == "failed":
                title = " › ".join(filter(None, (test["group"], test["name"])))
                message = (test["message"] or test["trace"]).strip()
                failures.append(f"- {name}, {suite}: {code(title, 200)}" + (f": {code(message, 300)}" if message else ""))
    for name in names:
        url = folder / name / "url"
        url = url.read_text(encoding="utf-8").strip() if url.is_file() else ""
        if re.fullmatch(r"https://[\w./-]+", url):
            links.append(f"[{name}]({url})")

    # A job can also fail outside the tests: the branches, the changelog, an image, the scan
    broken = [f"`{job}` ({data['result']})" for job, data in needs.items() if data["result"] in ("failure", "cancelled")]
    lines = [MARKER, f"## Test report: {'❌ ' + ', '.join(broken) if broken else '✅ passed'}", ""]
    if rows:
        lines += ["| Module | Suite | Result | Tests | Passed | Failed | Skipped |", "|---|---|---|--:|--:|--:|--:|", *rows]
    else:
        lines.append("Nothing was tested.")
    if links:
        lines += ["", f"**Full reports:** {' · '.join(links)}"]
    if os.environ.get("ZIP_URL"):
        lines += ["", f"**Everything in one file:** [test-report.zip]({os.environ['ZIP_URL']})"]
    if outputs.get("stack") == "false":
        lines += ["", "The end-to-end tests run from the pull request into `dev`."]
    if failures:
        lines += ["", "### Failed tests", "", *failures[:MAX_FAILURES]]
        if len(failures) > MAX_FAILURES:
            lines.append(f"- and {len(failures) - MAX_FAILURES} more, in the full reports")
    lines += ["", f"Commit {os.environ['SHA'][:7]} · [logs of the run]({os.environ['RUN_URL']})"]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    if sys.argv[1] == "html":
        html(Path(sys.argv[2]), sys.argv[3], Path(sys.argv[4]))
    else:
        Path(sys.argv[3]).write_text(comment(Path(sys.argv[2]), json.loads(os.environ["NEEDS"])), encoding="utf-8")
