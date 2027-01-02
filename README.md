# start-test

start-test

## Try a version

Each version is on the [releases page](https://github.com/Tzimue-App/start-test/releases), with its notes. With Docker installed:

```bash
version=0.1.0
git clone --branch "v$version" https://github.com/Tzimue-App/start-test.git && cd start-test
export IMAGE_TAG=$version
export IMAGE_PREFIX=$(echo "ghcr.io/Tzimue-App/start-test" | tr '[:upper:]' '[:lower:]')
docker compose up --no-build --wait
```

## Start the local code

With Docker installed, from the root of a clone of this repository:

```bash
unset IMAGE_PREFIX IMAGE_TAG
docker compose up --build --wait
```

The first line matters after "Try a version": with these variables still set, the local code would be built under the name of the published version.

The application then says which versions it is made of, at <http://127.0.0.1:8000/version>:

```bash
curl http://127.0.0.1:8000/version
```

To stop it:

```bash
docker compose down
```

## Run the checks

With Python 3.13 installed, as `python3.13` and with its `venv` module (on Debian, the package `python3.13-venv`), from the root of the repository:

```bash
bash api/ci.sh lint
bash api/ci.sh unit
bash api/ci.sh integration
```

The first run needs the network: it installs the tools in `api/.venv`. The same commands exist for `e2e`, but they check nothing yet.

## Something is wrong

- A bug or an idea: open an [issue](https://github.com/Tzimue-App/start-test/issues/new/choose).
- A security weakness: never in an issue. [Report it privately](https://github.com/Tzimue-App/start-test/security/advisories/new).
