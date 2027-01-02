"""The versions of the project and of its modules."""

import json
import tomllib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

# The image keeps the same folders as the repository
ROOT = Path(__file__).resolve().parents[2]


class VersionsError(Exception):
    """A version cannot be read. The message starts with the file at fault."""


@dataclass(frozen=True)
class Versions:
    version: str
    modules: dict[str, str]


def read_versions(root: Path = ROOT) -> Versions:
    """Reads versions.json, and the version file of each module listed there."""
    file = root / "versions.json"
    listed = _load(file, json.loads)
    version = _text(listed, "version", file)
    modules = _object(listed, "modules", file)
    return Versions(
        version=version,
        modules={
            name: _module_version(root / _text(modules, name, file)) for name in modules
        },
    )


def _module_version(file: Path) -> str:
    if file.name != "pyproject.toml":
        raise VersionsError(f"{file}: a version file must be a pyproject.toml")
    return _text(_object(_load(file, tomllib.loads), "project", file), "version", file)


def _load(file: Path, parse: Callable[[str], Any]) -> dict[str, Any]:
    try:
        content = parse(file.read_text(encoding="utf-8"))
    except OSError as error:
        raise VersionsError(f"{file}: cannot be read: {error.strerror}") from error
    except ValueError as error:  # the encoding, the JSON or the TOML
        raise VersionsError(f"{file}: not valid: {error}") from error
    if not isinstance(content, dict):
        raise VersionsError(f"{file}: not valid: not an object")
    return content


def _object(parent: dict[str, Any], key: str, file: Path) -> dict[str, Any]:
    value = parent.get(key)
    if not isinstance(value, dict):
        raise VersionsError(f"{file}: '{key}' is missing or is not an object")
    return value


def _text(parent: dict[str, Any], key: str, file: Path) -> str:
    value = parent.get(key)
    if not isinstance(value, str) or not value.strip():
        raise VersionsError(f"{file}: '{key}' is missing, empty or not a string")
    return value
