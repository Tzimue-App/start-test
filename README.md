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

## Something is wrong

- A bug or an idea: open an [issue](https://github.com/Tzimue-App/start-test/issues/new/choose).
- A security weakness: never in an issue. [Report it privately](https://github.com/Tzimue-App/start-test/security/advisories/new).
