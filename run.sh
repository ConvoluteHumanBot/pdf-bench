#!/bin/bash
# Builds the pdfrs harnesses in release mode and runs the comparison benchmark.
# Run ./setup.sh once first. Extra arguments go to run.py, e.g.:
#   ./run.sh                                  # text extraction (default)
#   ./run.sh --operation sign                 # signing (RSA-2048 key)
#   ./run.sh --operation sign --key p256      # signing with an ECDSA P-256 key
#   ./run.sh --libs pdfrs mupdf --iterations 20
#   ./run.sh --corpus path/to/pdfs            # other documents
#
# Environment (all optional):
#   BENCH_HOME    tools installed by setup.sh, the pdfrs clone and the build output
#                 (default: ~/pdfrs-bench)
#   PDFRS_GIT     pdfrs repository to clone (default: pdf-tinker on GitHub)
#   PDFRS_BRANCH  branch to build (default: main)
#   PDFRS_UPDATE  0 = build the commit already in $BENCH_HOME/pdfrs-src, without fetching
#   PDFRS_SRC     build this local pdfrs checkout as it is (any branch, uncommitted
#                 changes included) instead of a clone of PDFRS_BRANCH
# The default corpus is tests/corpus/ (and its gitignored private/) of PDFRS_SRC,
# else of a pdfrs checkout next to this repository (../pdfrs), else of the clone.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BENCH_HOME="${BENCH_HOME:-$HOME/pdfrs-bench}"
HARNESS="$ROOT/harness/pdfrs"
[ -x "$BENCH_HOME/venv/bin/python" ] || { echo "run ./setup.sh first (BENCH_HOME=$BENCH_HOME)" >&2; exit 1; }
command -v cargo >/dev/null 2>&1 || export PATH="${CARGO_HOME:-$HOME/.cargo}/bin:$PATH"
command -v cargo >/dev/null 2>&1 || { echo "cargo not found: install Rust (rustup)" >&2; exit 1; }
command -v cc >/dev/null 2>&1 || {
  echo "a C toolchain is required (the pades crypto crates have build scripts), e.g. sudo apt-get install build-essential" >&2
  exit 1
}
export CARGO_TARGET_DIR="$BENCH_HOME/target"

# --- pdfrs source ---------------------------------------------------------
if [ -n "${PDFRS_SRC:-}" ]; then
  SRC="$(cd "$PDFRS_SRC" && pwd)"
  SOURCE="local $(git -C "$SRC" rev-parse --abbrev-ref HEAD)"
else
  SRC="$BENCH_HOME/pdfrs-src"
  PDFRS_BRANCH="${PDFRS_BRANCH:-main}"
  if [ ! -d "$SRC/.git" ]; then
    echo ">> cloning pdfrs" >&2
    git clone -q "${PDFRS_GIT:-https://github.com/ConvoluteHumanBot/pdf-tinker.git}" "$SRC"
  fi
  if [ "${PDFRS_UPDATE:-1}" != 0 ]; then
    [ -z "${PDFRS_GIT:-}" ] || git -C "$SRC" remote set-url origin "$PDFRS_GIT"
    git -C "$SRC" fetch -q origin "$PDFRS_BRANCH"
    git -C "$SRC" checkout -q --detach FETCH_HEAD
  fi
  SOURCE="$PDFRS_BRANCH"
fi
COMMIT="$(git -C "$SRC" rev-parse --short HEAD)"
[ -z "$(git -C "$SRC" status --porcelain --untracked-files=no)" ] || COMMIT="$COMMIT-dirty"
echo ">> pdfrs $COMMIT ($SOURCE) from $SRC" >&2
ln -sfn "$SRC" "$HARNESS/pdfrs-src"

cargo build -q --release --manifest-path "$HARNESS/Cargo.toml"
BUILD="$SOURCE, release, $(rustc -vV | sed -n 's/host: //p')"

CORPUS_REPO="${PDFRS_SRC:-$ROOT/../pdfrs}"
[ -d "$CORPUS_REPO" ] || CORPUS_REPO="$SRC"

# Recompile the Java harnesses so edits to them are always picked up (~1 s).
"$BENCH_HOME/jdk/bin/javac" -d "$BENCH_HOME/classes" -cp "$BENCH_HOME/openpdf-core.jar:$BENCH_HOME/lib/*" \
  "$ROOT/harness/OpenPdfBench.java" "$ROOT/harness/OpenPdfSignBench.java"
if [ -d "$BENCH_HOME/itext/lib" ]; then
  "$BENCH_HOME/jdk/bin/javac" -d "$BENCH_HOME/itext/classes" -cp "$BENCH_HOME/itext/lib/*" \
    "$ROOT/harness/ITextBench.java" "$ROOT/harness/ITextSignBench.java"
fi

exec "$BENCH_HOME/venv/bin/python" "$ROOT/run.py" \
  --bench-home "$BENCH_HOME" --pdfrs-bin-dir "$CARGO_TARGET_DIR/release" \
  --pdfrs-commit "$COMMIT" --pdfrs-build "$BUILD" --pdfrs-repo "$(cd "$CORPUS_REPO" && pwd)" "$@"
