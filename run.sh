#!/bin/bash
# Builds the pdfrs harnesses in release mode and runs the comparison benchmark.
# Run ./setup.sh once first. Extra arguments go to run.py, e.g.:
#   ./run.sh                                  # text extraction (default)
#   ./run.sh --operation sign                 # signing (RSA-2048 key)
#   ./run.sh --operation sign --key p256      # signing with an ECDSA P-256 key
#   ./run.sh --libs pdfrs mupdf --iterations 20
set -euo pipefail
ROOT="$(cd "$(dirname "$0")" && pwd)"
BENCH_HOME="${BENCH_HOME:-$HOME/pdfrs-bench}"
PDFRS_REPO="$(cd "${PDFRS_REPO:-$ROOT/../pdfrs}" && pwd)"
[ -x "$BENCH_HOME/venv/bin/python" ] || { echo "run ./setup.sh first" >&2; exit 1; }
command -v cc >/dev/null 2>&1 || {
  echo "a C toolchain is required (the pades crypto crates have build scripts): sudo apt-get install build-essential" >&2
  exit 1
}
export PATH="$HOME/.cargo/bin:$PATH"
export CARGO_TARGET_DIR="$BENCH_HOME/target"

cargo build -q --release --manifest-path "$ROOT/harness/pdfrs/Cargo.toml"
BUILD="release, $(rustc -vV | sed -n 's/host: //p')"

# Recompile the Java harnesses so edits to them are always picked up (~1 s).
"$BENCH_HOME/jdk/bin/javac" -d "$BENCH_HOME/classes" -cp "$BENCH_HOME/openpdf-core.jar:$BENCH_HOME/lib/*" \
  "$ROOT/harness/OpenPdfBench.java" "$ROOT/harness/OpenPdfSignBench.java"

exec "$BENCH_HOME/venv/bin/python" "$ROOT/run.py" \
  --bench-home "$BENCH_HOME" --pdfrs-repo "$PDFRS_REPO" --pdfrs-bin-dir "$CARGO_TARGET_DIR/release" \
  --pdfrs-build "$BUILD" "$@"
