from collections.abc import Iterator
from dataclasses import asdict
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.versions import Versions, VersionsError, read_versions


@pytest.fixture
def client() -> Iterator[TestClient]:
    # "with" starts the application, as Uvicorn does: without it, nothing is read
    with TestClient(app) as client:
        yield client


def test_tells_the_versions_of_the_project_and_of_its_modules(
    client: TestClient,
) -> None:
    response = client.get("/version")

    assert response.status_code == 200
    assert response.json() == asdict(read_versions())


def test_reads_the_versions_once_at_startup(monkeypatch: pytest.MonkeyPatch) -> None:
    first = Versions(version="1.2.0-alpha", modules={"api": "1.1.0", "e2e": "0.3.0"})
    second = Versions(version="9.9.9", modules={})
    readings = iter([first, second])
    monkeypatch.setattr("app.main.read_versions", lambda: next(readings))

    with TestClient(app) as client:
        assert next(readings) == second  # the first one is read before any call
        answers = [client.get("/version").json() for _ in range(2)]

    assert (
        answers
        == [{"version": "1.2.0-alpha", "modules": {"api": "1.1.0", "e2e": "0.3.0"}}] * 2
    )


def test_refuses_to_start_without_the_versions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Intentionally wrong: the folder is empty, so versions.json is missing
    monkeypatch.setattr("app.main.read_versions", lambda: read_versions(tmp_path))

    with pytest.raises(VersionsError, match="versions.json"), TestClient(app):
        pytest.fail("the application started")


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_has_no_documentation_route(client: TestClient, path: str) -> None:
    assert client.get(path).status_code == 404
