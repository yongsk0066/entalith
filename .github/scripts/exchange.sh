#!/usr/bin/env bash
# Disposable GitHub runners only. Fetch tools first, then drop network access.
set -eu -o pipefail
test "$GITHUB_ACTIONS" = true
test "$RUNNER_ENVIRONMENT" = github-hosted
case "$1:$(uname -sm)" in
  macos-15:Darwin\ arm64)
    target=aarch64-apple-darwin
    digest=168e74a381e01c4d6d322f04dc72ab08fec416cbfb3aaa7805f209231f61acf6
    offline=(sandbox-exec -p '(version 1)(allow default)(deny network*)')
    ;;
  ubuntu-24.04:Linux\ x86_64)
    target=x86_64-unknown-linux-gnu
    digest=797beeb1244d07a6887942f85b32b5c03339c5a69adbb24ffa6ca747eb6bd5e4
    # Create a network namespace, drop privileges before running the test.
    offline=(sudo -n unshare --net --setgid="$(id -g)" --setuid="$(id -u)" -- env "PATH=/usr/bin:/bin")
    ;;
  *) echo 'unexpected platform' >&2; exit 1 ;;
esac

(
  cd "$RUNNER_TEMP"
  curl -fsSL --retry 3 "https://github.com/leanprover/elan/releases/download/v4.5.0/elan-$target.tar.gz" -o elan.tar.gz
  echo "$digest  elan.tar.gz" | shasum -a 256 -c -
  tar -xzf elan.tar.gz elan-init
  pin=$(cat "$GITHUB_WORKSPACE/lean-toolchain")
  ./elan-init -y --default-toolchain "$pin"
  "$HOME/.elan/bin/elan" run --install "$pin" lean --version
)
prefix=$("$HOME/.elan/bin/lean" --print-prefix)
pin=$(python3 -c 'import tomllib; print(tomllib.load(open("review/inputs.toml","rb"))["qristal"]["commit"])')
git init -q --bare "$RUNNER_TEMP/upstream"
git -C "$RUNNER_TEMP/upstream" fetch --no-tags --depth=1 https://github.com/yongsk0066/qristal.git "$pin"
mkdir "$RUNNER_TEMP/imports"
git -C "$RUNNER_TEMP/upstream" cat-file blob "$pin:formal/lean4/GraphFace.lean" > "$RUNNER_TEMP/imports/GraphFace.lean"
review=$(git show "$GITHUB_SHA:review/inputs.toml" | shasum -a 256 | cut -d' ' -f1)
"${offline[@]}" sh experiments/distribution/offline.sh "$2" "$RUNNER_TEMP/packets" \
  "$review" "$prefix" "$RUNNER_TEMP/imports"
if [ "$2" = issue ]; then
  compare=(--prior "$RUNNER_TEMP/prior" --lean-prefix "$prefix" --packets "$RUNNER_TEMP/packets")
  "${offline[@]}" python3 -ISBu experiments/handoff/compatibility.py "${compare[@]}"
  "${offline[@]}" python3 -ISBu experiments/handoff/grid.py "${compare[@]}" --imports "$RUNNER_TEMP/imports"
fi
