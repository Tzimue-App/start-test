# The image of this module. The context is the root of the repository:
#   docker build --file api/Dockerfile .

# The digest is the one of the index, which holds every platform
FROM python:3.13-slim-trixie@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS base

# uv stays in this stage: only /opt/venv leaves it
FROM base AS dependencies
WORKDIR /build
COPY api/pyproject.toml api/requirements.lock ./
# uv checks the hashes of all the rest: pip first checks its own, from its entry in the lock
RUN sed -n '/^uv==/,/^ *#/p' requirements.lock > uv.lock.txt \
  && python -m pip install --no-cache-dir --disable-pip-version-check --root-user-action=ignore \
       --require-hashes -r uv.lock.txt \
  && python -m venv --without-pip /opt/venv \
  && uv pip install --no-cache --compile-bytecode --python /opt/venv/bin/python --require-hashes \
       -r pyproject.toml -c requirements.lock \
  && rm /opt/venv/.lock # uv leaves it, and everyone can write it

FROM base
ENV PATH=/opt/venv/bin:$PATH PYTHONUNBUFFERED=1
COPY --from=dependencies /opt/venv /opt/venv

# The same folders as the repository: the code finds the version files from its own place
WORKDIR /srv
COPY versions.json ./
# The version file of each module of versions.json: one line for each
COPY api/pyproject.toml api/
COPY e2e/pyproject.toml e2e/
COPY api/app api/app
# COPY keeps the modes of the checkout, which depend on the umask of the machine
RUN chmod -R u=rwX,go=rX /srv

# The files belong to root: this user can read them, not write them
USER 10001:10001
WORKDIR /srv/api
EXPOSE 8000
# Without a shell in front, Uvicorn receives the signal of "docker stop"
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
