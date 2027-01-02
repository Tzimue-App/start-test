import json
import re
import tomllib
from pathlib import Path

import pytest

from app.versions import Versions, VersionsError, read_versions

REPOSITORY = Path(__file__).resolve().parents[3]


@pytest.fixture
def project(tmp_path: Path) -> Path:
    """A small valid project, which each test may then change."""
    write(
        tmp_path / "versions.json",
        """{
          "name": "sample",
          "version": "1.2.0-alpha",
          "modules": {"api": "api/pyproject.toml", "e2e": "e2e/pyproject.toml"}
        }""",
    )
    write(tmp_path / "api/pyproject.toml", '[project]\nversion = "1.1.0"\n')
    write(tmp_path / "e2e/pyproject.toml", '[project]\nversion = "0.3.0"\n')
    return tmp_path


def write(path: Path, content: str | bytes) -> None:
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(content.encode() if isinstance(content, str) else content)


def assert_refused(project: Path, file: str, reason: str) -> None:
    """The error starts with the file at fault, then gives the reason."""
    expected = f"^{re.escape(str(project / file))}: .*{re.escape(reason)}"
    with pytest.raises(VersionsError, match=expected):
        read_versions(project)


def test_reads_the_project_and_every_module(project: Path) -> None:
    assert read_versions(project) == Versions(
        version="1.2.0-alpha", modules={"api": "1.1.0", "e2e": "0.3.0"}
    )


def test_reads_a_module_added_to_versions_json(project: Path) -> None:
    listed = json.loads((project / "versions.json").read_text())
    listed["modules"]["worker"] = "worker/pyproject.toml"
    write(project / "versions.json", json.dumps(listed))
    write(project / "worker/pyproject.toml", '[project]\nversion = "2.0.1"\n')

    assert read_versions(project).modules == {
        "api": "1.1.0",
        "e2e": "0.3.0",
        "worker": "2.0.1",
    }


def test_finds_the_files_from_the_place_of_the_code(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.chdir(tmp_path)
    listed = json.loads((REPOSITORY / "versions.json").read_text())

    assert read_versions() == Versions(
        version=listed["version"],
        modules={
            name: tomllib.loads((REPOSITORY / path).read_text())["project"]["version"]
            for name, path in listed["modules"].items()
        },
    )


@pytest.mark.parametrize("file", ["versions.json", "e2e/pyproject.toml"])
def test_refuses_a_missing_file(project: Path, file: str) -> None:
    (project / file).unlink()

    assert_refused(project, file, "No such file")


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        # Intentionally wrong: the object is never closed, so this is not JSON
        pytest.param('{"version": "1.2.0"', "not valid", id="not JSON"),
        # Intentionally wrong: the byte 0xff never exists in UTF-8
        pytest.param(b'{"version": "\xff"}', "not valid", id="not UTF-8"),
        # Intentionally wrong: a list at the top, instead of an object
        pytest.param("[]", "not an object", id="list at the top"),
        # Intentionally wrong: no version of the project
        pytest.param('{"modules": {}}', "'version'", id="no version"),
        # Intentionally wrong: the version of the project is empty
        pytest.param('{"version": "", "modules": {}}', "'version'", id="empty version"),
        # Intentionally wrong: the version of the project is a number
        pytest.param('{"version": 1, "modules": {}}', "'version'", id="number"),
        # Intentionally wrong: no list of modules
        pytest.param('{"version": "1.2.0"}', "'modules'", id="no modules"),
        # Intentionally wrong: the modules are in a list, without their names
        pytest.param(
            '{"version": "1.2.0", "modules": ["api/pyproject.toml"]}',
            "'modules'",
            id="modules in a list",
        ),
        # Intentionally wrong: the path of the version file is a number
        pytest.param(
            '{"version": "1.2.0", "modules": {"api": 1}}', "'api'", id="path a number"
        ),
        # Intentionally wrong: the path of the version file is empty
        pytest.param(
            '{"version": "1.2.0", "modules": {"api": ""}}', "'api'", id="empty path"
        ),
    ],
)
def test_refuses_a_wrong_versions_json(
    project: Path, content: str | bytes, reason: str
) -> None:
    write(project / "versions.json", content)

    assert_refused(project, "versions.json", reason)


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        # Intentionally wrong: the table header is never closed, so this is not TOML
        pytest.param('[project\nversion = "1"', "not valid", id="not TOML"),
        # Intentionally wrong: the byte 0xff never exists in UTF-8
        pytest.param(b'[project]\nversion = "\xff"', "not valid", id="not UTF-8"),
        # Intentionally wrong: the version is outside of the table [project]
        pytest.param('version = "0.3.0"', "'project'", id="no project"),
        # Intentionally wrong: project is a string, instead of a table
        pytest.param('project = "e2e"', "'project'", id="project a string"),
        # Intentionally wrong: no version of the module
        pytest.param('[project]\nname = "e2e"', "'version'", id="no version"),
        # Intentionally wrong: the version of the module is only a space
        pytest.param('[project]\nversion = " "', "'version'", id="blank version"),
        # Intentionally wrong: the version of the module is a number
        pytest.param("[project]\nversion = 0.3", "'version'", id="number"),
    ],
)
def test_refuses_a_wrong_version_file(
    project: Path, content: str | bytes, reason: str
) -> None:
    write(project / "e2e/pyproject.toml", content)

    assert_refused(project, "e2e/pyproject.toml", reason)


@pytest.mark.parametrize("file", ["web/package.json", "web/other.toml"])
def test_refuses_another_kind_of_version_file(project: Path, file: str) -> None:
    # Intentionally wrong: the version file of the module is not a pyproject.toml
    write(
        project / "versions.json",
        json.dumps({"version": "1.2.0", "modules": {"web": file}}),
    )
    write(project / file, '[project]\nversion = "1.0.0"\n')

    assert_refused(project, file, "pyproject.toml")
