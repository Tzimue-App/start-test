#!/usr/bin/env bash
# images.sh build | scan | push: the image of each module of versions.json that has a Dockerfile.
# Name of an image: $IMAGE_PREFIX-<module>:$IMAGE_TAG
set -euo pipefail

: "${IMAGE_PREFIX:?}" "${IMAGE_TAG:?}"
GRYPE=anchore/grype:v0.124.0@sha256:4a04a5aa499cf7b31034a7a64adc098d642ab35b76535db878503dfacf8e9a77

mapfile -t modules < <(python3 -c '
import json, os
for name, path in json.load(open("versions.json", encoding="utf-8"))["modules"].items():
    folder = os.path.dirname(path) or "."
    if os.path.isfile(f"{folder}/Dockerfile"):
        print(name, folder)
' | tr -d '\r')
[ "${#modules[@]}" -gt 0 ] || { echo "::error::no module has a Dockerfile"; exit 1; }

for line in "${modules[@]}"; do
  read -r name folder <<< "$line"
  image="$IMAGE_PREFIX-$name:$IMAGE_TAG"
  echo "== $1 $image"
  case "$1" in
    # The context is the root of the repository, where the contract files are
    build) docker build --pull --file "$folder/Dockerfile" --tag "$image" \
             --build-arg "APP_VERSION=$IMAGE_TAG" \
             --label "org.opencontainers.image.version=$IMAGE_TAG" \
             --label "org.opencontainers.image.source=https://github.com/${GITHUB_REPOSITORY:-}" . ;;
    # Only what can be fixed blocks
    scan) docker run --rm --volume /var/run/docker.sock:/var/run/docker.sock "$GRYPE" \
            "docker:$image" --only-fixed --fail-on high ;;
    push) docker push "$image" ;;
    *) echo "usage: images.sh build|scan|push"; exit 2 ;;
  esac
done
