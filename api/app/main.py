"""The HTTP application."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request

from app.versions import Versions, read_versions


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # An error here stops Uvicorn, with a message that names the file
    app.state.versions = read_versions()
    yield


# Without openapi_url, FastAPI adds no documentation route: the contract is openapi.yaml
app = FastAPI(lifespan=lifespan, openapi_url=None)


@app.get("/version")
async def version(request: Request) -> Versions:
    versions: Versions = request.app.state.versions
    return versions
