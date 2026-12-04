# pdf-bench: notes for Claude

Benchmarks pdfrs ([pdf-tinker](https://github.com/ConvoluteHumanBot/pdf-tinker)) against OpenPDF, iText, MuPDF and pypdf (text extraction), and OpenPDF, iText and pyHanko (signing). README.md has the protocol, the layout and every option.

## Where it runs
- Linux or WSL only: `run.py` uses `os.wait4`, and the harnesses read `/proc`.
- On Windows, use a clone on the WSL filesystem (e.g. `~/github/pdf-bench`), not one under `/mnt/c`. Cross-filesystem I/O is slow, causes disk spikes and triggers antivirus scans.
- `./setup.sh` installs everything under `$BENCH_HOME` (default `~/pdfrs-bench`). Re-running it picks up a new iText release, and it also resets and rebuilds the OpenPDF clone, which can change the OpenPDF version in reports.

## Running
```sh
./run.sh                                             # extraction; fetches the latest pdf-tinker main
PDFRS_UPDATE=0 ./run.sh --operation sign             # RSA-2048, same pdfrs commit
PDFRS_UPDATE=0 ./run.sh --operation sign --key p256  # ECDSA P-256, same pdfrs commit
```
- All three runs of a published set must use the same pdfrs commit (shown in each report).
- `PDFRS_SRC=path` builds a local pdfrs checkout instead. A git worktree created by Windows git cannot be used from WSL.
- pdf-tinker uses SHA-256 object IDs, which Cargo cannot fetch. That is why `run.sh` clones it with git and links `harness/pdfrs/pdfrs-src` (gitignored) as a Cargo path dependency. Do not turn it into a Cargo git dependency.

## Corpus
- pdf-tinker's public `tests/corpus/` is empty. The reference results use 14 private PDFs in a gitignored `tests/corpus/private/`: in `../pdfrs` next to this repo if it exists, else in `$BENCH_HOME/pdfrs-src`. The latter is a copy, so refresh it when the maintainer's private corpus changes.
- Never commit PDFs, file names or extracted text. Results identify documents only by a content hash. If the set of document IDs changes, the new results are not comparable with older ones; say so.

## Before publishing results
- Check for CPU throttling against the previous run in `results/`. All libraries should move together. On the reference laptop (Ultra 7 255H, WSL2), pdfrs extraction "Warm total" is about 65–80 ms. 140 ms or more means the machine is throttled or busy (concurrent builds, battery): do not publish such a run.
- After changing a signing harness, validate the outputs. Run with `--keep-outputs DIR`, then check every signature with pyHanko, using `$BENCH_HOME/sign-cert.pem` or `sign-cert-p256.pem` as the trust root. Known: OpenPDF's P-256 signatures are rejected (algorithm labelled id-ecPublicKey). The documents' earlier signatures come from an untrusted CA, so expect "not trusted" for those, but they must stay intact and valid.

## Committing
- Commit and push results only when the maintainer asks.
- Code and results go in separate commits. Commit every run's JSON together with the `latest-*.md` reports, with a message like `Results for pdfrs <commit> (main): ...`.
- The repo convention is to push directly to `main`.
- iText is AGPL: never add its jars (or any third-party binaries) to the repo. `setup.sh` downloads them.
