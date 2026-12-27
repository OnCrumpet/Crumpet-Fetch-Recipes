#!/bin/sh
# Reads the lists `scripts/lists.py` put together with the reading code of every
# Crumpet Fetch release that is supported, each built from its own tag, and fails
# when any of them would refuse anything meant for it. CI runs it on every change;
# run it before sending one:
#
#     python3 scripts/lists.py recipes lists && python3 scripts/tests.py tests lists &&
#       scripts/readers.sh lists
#
# A Crumpet Fetch that knows the tests of apps (`crates/fetch/src/tested.rs`) reads those
# too, from tests/ and as tested.json.
#
# What is supported is in Crumpet Fetch's docs/VERSIONING.md: the latest two minor
# versions, every release of each, and main. Keep READERS to that: a new release of
# Crumpet Fetch is added here when it is out. A release
# before versioned lists reads index.json (`v1`), one after reads index-v2.json
# (`v2`).
#
# FETCH_REPO  where Crumpet Fetch is cloned from (a URL or a local checkout)
# MAIN_REF    what stands for main (a branch being worked on, for instance)
# WORK        where the checkouts and their build go (default: .readers)
set -eu

READERS="v0.10.0:v1 v0.10.1:v1
  v0.10.2:v2 v0.10.3:v2 v0.10.5:v2 v0.10.6:v2 v0.10.7:v2 v0.10.8:v2
  v0.11.0:v2 v0.12.0:v2 main:v2"

lists=${1:?usage: scripts/readers.sh <folder with index.json and index-v2.json>}
here=$(cd "$(dirname "$0")" && pwd)
lists=$(cd "$lists" && pwd)
repo=${FETCH_REPO:-https://github.com/OnCrumpet/Crumpet-Fetch.git}
work=${WORK:-$here/../.readers}
mkdir -p "$work"
work=$(cd "$work" && pwd)
# One build folder for every checkout: what they share is built once.
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$work/target}"

# The releases that read index.json, by their version: what index.json must suit.
before=""
for reader in $READERS; do
  case $reader in *:v1) tag=${reader%%:*}; before="$before ${tag#v}" ;; esac
done

failed=0
tests_read=""
for reader in $READERS; do
  ref=${reader%%:*}
  kind=${reader##*:}
  [ "$ref" = main ] && ref=${MAIN_REF:-main}
  dir="$work/$(printf '%s' "$ref" | tr '/' '-')"
  rm -rf "$dir"
  git clone --quiet --depth 1 --branch "$ref" "$repo" "$dir" 2>/dev/null ||
    git clone --quiet --branch "$ref" "$repo" "$dir"
  mkdir -p "$dir/crates/fetch/examples"
  cp "$here/readers/$kind.rs" "$dir/crates/fetch/examples/published_reader.rs"
  version=$(sed -n 's/^version = "\(.*\)"/\1/p' "$dir/Cargo.toml" | head -n 1)
  echo "== Crumpet Fetch $ref ($version), reading as $kind"
  # Without the network: the reading code is the same, and builds faster.
  run="cargo run --quiet --locked --manifest-path $dir/Cargo.toml -p crumpet-fetch --no-default-features --example published_reader --"
  case $kind in
    v1) $run recipes "$lists/index.json" || failed=1 ;;
    v2)
      # Main is read as itself, and as the next minor release it will become.
      versions=$version
      if [ "$reader" = "main:v2" ]; then
        versions="$version $(echo "$version" | awk -F. '{ print $1 "." $2 + 1 ".0" }')"
      fi
      # shellcheck disable=SC2086 # the versions are words on purpose
      $run "$lists/index-v2.json" "$lists/index.json" $versions --before $before || failed=1
      ;;
  esac
  if [ -f "$dir/crates/fetch/src/tested.rs" ]; then
    tests_read=yes
    cp "$here/readers/tested.rs" "$dir/crates/fetch/examples/published_tests.rs"
    # shellcheck disable=SC2086 # the command is words on purpose
    cargo run --quiet --locked --manifest-path "$dir/Cargo.toml" -p crumpet-fetch --no-default-features \
      --example published_tests -- "$here/../tests" "$lists/tested.json" || failed=1
  fi
done

# A test that is out can only be withdrawn, so none goes out that nothing has read.
if [ -z "$tests_read" ] && [ -n "$(ls "$here/../tests" 2>/dev/null)" ]; then
  echo "There are tests of apps, and no Crumpet Fetch here that reads them." >&2
  exit 1
fi
if [ "$failed" != 0 ]; then
  echo "A supported release would refuse something meant for it: see above." >&2
  exit 1
fi
echo "Every supported release reads everything meant for it."
