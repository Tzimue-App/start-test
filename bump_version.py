#!/usr/bin/env python3
"""Keeps CHANGELOG.md and the versions of the project and of its modules.

    python3 bump_version.py init                  create CHANGELOG.md
    python3 bump_version.py check [--base REF] [--hotfix]
                                                  check the [Unreleased] section
    python3 bump_version.py release alpha         dev:  apply the bumps, freeze [Unreleased]
    python3 bump_version.py release beta          test: X.Y.Z-alpha becomes X.Y.Z-beta
    python3 bump_version.py release stable        main: X.Y.Z-beta becomes X.Y.Z, or a hotfix bumps X.Y.Z
    python3 bump_version.py merge REF             in a merge of REF, not committed yet: settle the two files

Each module has its own version, X.Y.Z, in the file named by versions.json. The project has one too,
with the suffix of its stage: it follows the most significant bump of its modules.

It only changes files, and prints the tag to create. It never commits, tags or pushes.
"""

import argparse
import datetime
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path, PurePosixPath

VERSIONS = Path("versions.json")
CHANGELOG = Path("CHANGELOG.md")
SECTIONS = ("Features", "Patches", "Bug Fixes", "Deployment & Configuration", "ChangeLog")
STAGES = {
    "alpha": ("Alpha", "> [!WARNING]\n> **Status: Alpha.** Development build for internal integration testing."),
    "beta": ("Beta", "> [!IMPORTANT]\n> **Status: Beta.** Stabilised test build."),
    "stable": ("Stable", "> [!TIP]\n> **Status: Stable.** Released version."),
}
# How each kind of version file writes its version
PATTERNS = {
    ".json": r'("version"\s*:\s*")([^"]+)',
    ".properties": r"(?m)(^version[ \t]*=[ \t]*)(\S+)",
    ".toml": r'(?m)(^version[ \t]*=[ \t]*")([^"]+)',
    ".yaml": r"(?m)(^[ \t]+version:[ \t]*[\"']?)([^\"'\s]+)",
}


def fail(*messages):
    sys.exit("\n".join(f"error: {message}" for message in messages))


def read(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as error:
        fail(f"cannot read {path}: {error.strerror}")


def write(path, text):
    with open(path, "w", encoding="utf-8", newline="\n") as file:
        file.write(text)


# Versions

def load_project():
    try:
        project = json.loads(read(VERSIONS))
        return project["name"], project["version"], project["modules"]
    except (ValueError, KeyError) as error:
        fail(f"{VERSIONS} is not valid: {error!r}")


def find_version(path):
    """Returns the content of a version file and the match of its version."""
    pattern = PATTERNS.get(Path(path).suffix.replace(".yml", ".yaml"))
    if not pattern:
        fail(f"{path}: unknown kind of version file, expected {', '.join(PATTERNS)}")
    text = read(path)
    match = re.search(pattern, text)
    if not match:
        fail(f"{path}: no version found")
    return text, match


def set_version(path, version):
    text, match = find_version(path)
    write(path, text[:match.start(2)] + version + text[match.end(2):])
    lock = lock_file(path)
    if lock:
        write(lock, lock_with(read(lock), version))


def lock_file(path):
    lock = Path(path).with_name("package-lock.json")
    return lock if Path(path).name == "package.json" and lock.exists() else None


def lock_with(text, version):
    data = json.loads(text)
    data["version"] = data["packages"][""]["version"] = version
    return json.dumps(data, indent=2, ensure_ascii=False) + "\n"


def split_version(version):
    """X.Y.Z-alpha gives ([X, Y, Z], "alpha"); X.Y.Z gives "stable"."""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:-(alpha|beta))?", version)
    if not match:
        fail(f"'{version}' is not X.Y.Z, X.Y.Z-alpha or X.Y.Z-beta")
    return [int(part) for part in match.groups()[:3]], match[4] or "stable"


def bump(version, kind):
    """kind: 1 = major, 2 = minor, 3 = patch."""
    parts = split_version(version)[0]
    parts[kind - 1:] = [parts[kind - 1] + 1] + [0] * (3 - kind)
    return ".".join(map(str, parts))


# Changelog

def unreleased_section(modules):
    lines = ["## [Unreleased]", "",
             "<!--", "One line per module: 0 = unchanged, 1 = major, 2 = minor, 3 = patch.",
             "Keep the most significant one.", "-->",
             *(f"Bump-{module}: 0" for module in modules)]
    for section in SECTIONS:
        lines += ["", f"### {section}"]
    return "\n".join(lines) + "\n\n---\n\n"


def split_changelog(text):
    """Returns the text before the first version, then a list of (title, text of the version)."""
    parts = re.split(r"(?m)^(?=## \[)", text)
    return parts[0], [(re.match(r"## \[([^\]]+)\]", part)[1], part) for part in parts[1:]]


def read_changelog():
    head, blocks = split_changelog(read(CHANGELOG))
    if not blocks or blocks[0][0] != "Unreleased":
        fail(f"{CHANGELOG} must start with a '## [Unreleased]' section")
    return head, blocks


def read_bumps(block):
    text = re.sub(r"<!--.*?-->", "", block, flags=re.DOTALL)
    return {name: int(kind) for name, kind in re.findall(r"(?m)^Bump-([\w-]+):[ \t]*(\d+)[ \t]*$", text)}


def read_notes(block):
    """Returns {section: notes} of a version, without its empty sections."""
    text = re.sub(r"<!--.*?-->", "", block, flags=re.DOTALL)
    text = re.sub(r"\n---\s*\Z", "\n", text)
    parts = re.split(r"(?m)^### (.+)$", text)
    return {title.strip(): notes.strip("\n") for title, notes in zip(parts[1::2], parts[2::2]) if notes.strip()}


def check_unreleased(block, modules):
    """Returns the errors of the [Unreleased] section."""
    bumps, notes = read_bumps(block), read_notes(block)
    errors = [f"the line 'Bump-{name}: 0' is missing" for name in modules if name not in bumps]
    errors += [f"Bump-{name}: no such module in {VERSIONS}" for name in bumps if name not in modules]
    errors += [f"Bump-{name}: {kind} is not 0, 1, 2 or 3" for name, kind in bumps.items() if kind > 3]
    errors += [f"unknown section '{title}', expected: {', '.join(SECTIONS)}" for title in notes if title not in SECTIONS]
    if any(bumps.values()) and not notes:
        errors.append("a module is bumped, but there is no note")
    return errors


def version_block(name, version, stage, modules, updated, notes):
    title, alert = STAGES[stage]
    versions = " · ".join(f"{module} `{find_version(path)[1][2]}`" + (" (updated)" if module in updated else "")
                          for module, path in modules.items())
    text = f"## [v{version}] - {datetime.date.today().isoformat()}\n\n# {name} - {title} v{version}\n\n{alert}\n\n"
    text += f"**Modules:** {versions}\n\n"
    text += "".join(f"### {section}\n{notes[section]}\n\n" for section in SECTIONS if section in notes)
    return text + "---\n\n"


# Commands

def init():
    if CHANGELOG.exists():
        fail(f"{CHANGELOG} already exists")
    write(CHANGELOG, "# Changelog\n\n" + unreleased_section(load_project()[2]))
    print(f"{CHANGELOG} created")


def check(base, hotfix):
    _, current, modules = load_project()
    block = read_changelog()[1][0][1]
    errors, bumps = check_unreleased(block, modules), read_bumps(block)
    for path in modules.values():
        split_version(find_version(path)[1][2])
    if hotfix:
        errors += hotfix_errors(current, bumps)
    if base:
        diff = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], capture_output=True, text=True)
        if diff.returncode:
            fail(f"git diff: {diff.stderr.strip()}")
        for name, path in modules.items():
            folder = PurePosixPath(path).parent
            # A module at the root of the repository would own every file: it is not checked
            changed = str(folder) != "." and any(folder in PurePosixPath(f).parents for f in diff.stdout.splitlines())
            if changed and bumps.get(name) == 0:
                errors.append(f"{folder}/ changed: set Bump-{name} to 1, 2 or 3")
    if errors:
        fail(*errors)
    print("changelog ok: " + ", ".join(f"{name} {kind}" for name, kind in bumps.items()))


def hotfix_errors(current, bumps):
    errors = [f"Bump-{name}: {kind}, but a hotfix only makes patches: 3" for name, kind in bumps.items() if kind in (1, 2)]
    if split_version(current)[1] != "stable":
        errors.append(f"the project is at {current}: a hotfix starts from a stable version")
    if not any(bumps.values()):
        errors.append("a hotfix needs at least one module with a bump of 3")
    return errors


def release(stage):
    name, current, modules = load_project()
    base, current_stage = split_version(current)
    head, blocks = read_changelog()
    first, released = blocks[0][1], blocks[1:]

    hotfix = stage == "stable" and current_stage == "stable"
    if stage == "alpha" or hotfix:
        errors = check_unreleased(first, modules)
        if hotfix and any(read_bumps(first).values()):
            errors += hotfix_errors(current, read_bumps(first))
        if errors:
            fail(*errors)
        updated = {module: kind for module, kind in read_bumps(first).items() if kind}
        if not updated:
            print("nothing to release: every bump is 0")
            return
        notes = read_notes(first)
        # Work out every new version before writing one
        new_versions = {modules[module]: bump(find_version(modules[module])[1][2], kind)
                        for module, kind in updated.items()}
        version = bump(current, min(updated.values())) + ("" if hotfix else "-alpha")
        for path, new_version in new_versions.items():
            set_version(path, new_version)
        first = unreleased_section(modules)
    else:
        expected = {"beta": "alpha", "stable": "beta"}[stage]
        if current_stage != expected:
            fail(f"the project is at {current}: a {stage} release needs a version in {expected}")
        version = ".".join(map(str, base)) + ("-beta" if stage == "beta" else "")
        # Gather the alphas since the last beta (or stable): a beta only repeats its alphas
        alphas = []
        for title, block in released:
            block_stage = split_version(title.removeprefix("v"))[1]
            if block_stage == "stable" or block_stage == stage:
                break
            if block_stage == "alpha":
                alphas.insert(0, block)
        if stage == "beta" and not alphas:
            # A hotfix came in while a beta was waiting: the new beta is the same one, with the hotfix
            alphas = [block for title, block in released if split_version(title.removeprefix("v"))[1] == "stable"][:1]
        notes, updated = {}, set()
        for block in alphas:
            updated |= set(re.findall(r"([\w-]+) `[^`]+` \(updated\)", block.split("\n### ")[0]))
            for section, text in read_notes(block).items():
                notes[section] = f"{notes[section]}\n{text}" if section in notes else text

    new_block = version_block(name, version, stage, modules, updated, notes)
    write(CHANGELOG, head + first + new_block + "".join(block for _, block in released))
    set_version(VERSIONS, version)
    print(f"v{version}")


def show(commit, path):
    """The content of a file in a commit, or None if it is not there."""
    result = subprocess.run(["git", "show", f"{commit}:{Path(path).as_posix()}"], capture_output=True, encoding="utf-8")
    return None if result.returncode else result.stdout


def merge(ref):
    """Joins the two changelogs, and keeps the higher version of the project and of each module."""
    sides = []
    for commit in ("HEAD", ref):
        changelog, versions = show(commit, CHANGELOG), show(commit, VERSIONS)
        if changelog is None or versions is None:
            fail(f"{commit}: {CHANGELOG} or {VERSIONS} is missing")
        sides.append((json.loads(versions)["version"], *split_changelog(changelog)))
    version = max((side[0] for side in sides),
                  key=lambda v: (split_version(v)[0], list(STAGES).index(split_version(v)[1])))

    # A hotfix meets an alpha or a beta it does not come from. That one goes on, above the hotfix
    sides.sort(key=lambda side: split_version(side[0])[1] == "stable")
    (waiting, head, blocks), (stable, _, others) = sides
    stage = split_version(waiting)[1]
    if stage != "stable" == split_version(stable)[1] and f"v{waiting}" not in [title for title, _ in others]:
        # A beta without the hotfix must not reach main: back to alpha, for a new beta
        if stage == "beta" or version == stable:
            version = bump(version, 3) + "-alpha"
    else:
        head, blocks = split_changelog(show("HEAD", CHANGELOG))
        others = split_changelog(show(ref, CHANGELOG))[1]

    # From the oldest: a version missing here goes just above the one that follows it there
    follower = None
    for title, block in reversed(others):
        titles = [known for known, _ in blocks]
        if title not in titles:
            blocks.insert(titles.index(follower) if follower else len(blocks), (title, block))
        follower = title
    write(CHANGELOG, head + "".join(block for _, block in blocks))

    try:
        json.loads(read(VERSIONS))
    except ValueError:  # it has conflict markers
        write(VERSIONS, show("HEAD", VERSIONS))
    set_version(VERSIONS, version)
    settled = [CHANGELOG, VERSIONS]
    for path in load_project()[2].values():
        settled += merge_module(path, ref)
    subprocess.run(["git", "add", "--", *map(str, settled)], check=True)
    print(f"merged {ref}: {version}")


def merge_module(path, ref):
    """Settles the version of a module changed on both sides. Any other conflict stays. Returns the files settled."""
    status = subprocess.run(["git", "diff", "--name-only", "--diff-filter=U"], capture_output=True, encoding="utf-8")
    conflicts, settled = status.stdout.splitlines(), []
    for file in filter(None, (path, lock_file(path))):
        file = Path(file).as_posix()
        # Ours, their common ancestor, theirs
        texts = [show(f":{stage}", file) for stage in ("2", "1", "3")] if file in conflicts else [None]
        if None in texts:
            continue
        pattern = PATTERNS.get(Path(file).suffix.replace(".yml", ".yaml"))
        found = [re.search(pattern, text) for text in texts]
        if not all(found):
            continue
        higher = max((found[0][2], found[2][2]), key=lambda v: split_version(v)[0])
        with tempfile.TemporaryDirectory() as folder:
            names = []
            for name, text, match in zip(("ours", "base", "theirs"), texts, found):
                same = (lock_with(text, higher) if file.endswith("package-lock.json")
                        else text[:match.start(2)] + higher + text[match.end(2):])
                names.append(str(Path(folder, name)))
                write(names[-1], same)
            result = subprocess.run(["git", "merge-file", "-p", *names], capture_output=True, encoding="utf-8")
        write(file, result.stdout)
        if result.returncode == 0:
            settled.append(file)
    return settled


def main():
    parser = argparse.ArgumentParser(description="Keeps CHANGELOG.md and the versions.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("init", help="create CHANGELOG.md")
    checker = commands.add_parser("check", help="check the [Unreleased] section")
    checker.add_argument("--base", help="also check that each module changed since this Git reference is bumped")
    checker.add_argument("--hotfix", action="store_true", help="also check that it only makes patches of a stable version")
    commands.add_parser("release", help="write a version").add_argument("stage", choices=STAGES)
    commands.add_parser("merge", help="settle the changelog and the version in a merge").add_argument("ref")
    args = parser.parse_args()
    if args.command == "init":
        init()
    elif args.command == "check":
        check(args.base, args.hotfix)
    elif args.command == "release":
        release(args.stage)
    else:
        merge(args.ref)


if __name__ == "__main__":
    main()
