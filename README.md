# pdf-bench

Performance tracking for [pdfrs](https://github.com/ConvoluteHumanBot/pdf-tinker): compares its **text extraction** and **signing** with other well-known PDF libraries on the same documents.

| Operation | Library | Language | Harness |
|---|---|---|---|
| extract | **pdfrs** | Rust | `harness/pdfrs/` (`bench_extract`, using a local pdfrs checkout) |
| extract | **OpenPDF** | Java | `harness/OpenPdfBench.java`, built from a local clone of the OpenPDF repository |
| extract | **MuPDF** | C (through PyMuPDF) | `harness/py_bench.py --lib pymupdf` |
| extract | **pypdf** | Python | `harness/py_bench.py --lib pypdf` |
| sign | **pdfrs** | Rust | `harness/pdfrs/` (`bench_sign`, feature `pades`) |
| sign | **OpenPDF** | Java | `harness/OpenPdfSignBench.java` (PdfPKCS7 + BouncyCastle, SHA-256) |
| sign | **pyHanko** | Python | `harness/pyhanko_sign_bench.py` |

The other libraries are only *called* through their public APIs. None of their code or techniques is used in pdfrs.

## Latest results

- Extraction: [results/latest-extract.md](results/latest-extract.md)
- Signing: [results/latest-sign.md](results/latest-sign.md)

Full data for every run is in `results/<timestamp>-<operation>.json`. Runs before 2026-12-01 23:00 used a musl build of pdfrs (slower allocator), so they are not comparable with later runs.

## Protocol

Every harness follows the same steps, in its own process for each document:

1. Read the file into memory (not timed). Signing harnesses also load the key and certificate (not timed).
2. Do the work once and report it as `cold_ms`:
   - **extract:** parse and extract the text of every page;
   - **sign:** parse and sign incrementally in memory (RSA-2048, SHA-256, invisible field `BenchSig`).
3. Repeat warm-up runs, then timed runs (up to `--iterations`, at most `--budget-ms` per document). The median is reported as `warm_ms`.
4. Report peak memory (`VmHWM`), plus:
   - **extract:** pages, non-whitespace characters extracted (a coverage sanity check across libraries) and per-page errors;
   - **sign:** the output size.

**Checking signing outputs.** Run `./run.sh --operation sign --keep-outputs DIR` to keep each library's signed file. Then validate them, for example with pyHanko using `~/pdfrs-bench/sign-cert.pem` as the trust root. On the first run, all 42 outputs (14 documents × 3 libraries) were intact, valid and trusted, and the documents' 5 earlier signatures stayed valid.

**Signature formats differ slightly.** pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`). OpenPDF has no PAdES mode, so it produces `adbe.pkcs7.detached` with SHA-256. The cryptographic work is equivalent.

## Layout

Clone the repositories side by side:

```text
github/
├── pdfrs/              pdfrs (pdf-tinker): built from source, provides the default corpus
├── openPDF/            OpenPDF repository: cloned and built by setup.sh
└── pdf-bench/          this repository (any folder name works)
```

Override the locations with `PDFRS_REPO` and `OPENPDF_REPO`. The pdfrs harness has a Cargo path dependency on `../../../pdfrs`.

## Running (Linux / WSL)

```sh
./setup.sh   # once: JDK 21, uv + venv (pypdf, PyMuPDF, pyHanko), OpenPDF + BouncyCastle, signing key; all under ~/pdfrs-bench
./run.sh                     # text extraction
./run.sh --operation sign    # signing
./run.sh --libs pdfrs mupdf --iterations 20      # subset / more iterations
./run.sh --corpus path/to/pdfs                   # other documents
python3 run.py --render results/<file>.json      # re-render a saved run into latest.md
```

- **No sudo needed.** Everything is installed under `~/pdfrs-bench`. Rust is expected in `~/.cargo/bin`.
- **OpenPDF is built from a clone.** `setup.sh` clones the committed `HEAD` of `OPENPDF_REPO` and never modifies that working tree.
- **Default corpus:** pdfrs's `tests/corpus/` plus its gitignored `tests/corpus/private/`.

## Results and privacy

Each run writes `results/<timestamp>.json` (timings, memory, character counts, environment and library versions) and `results/latest.md`. Document names are replaced by a hash of their content. Results contain no file names and no document text, so runs over private documents can be published.

## Caveats

- **A C toolchain is required** (`build-essential`): the crypto crates used by the signing harness have build scripts. Earlier runs on a musl build of pdfrs were about 2× slower for pdfrs than the native glibc build.
- **Runtimes are included.** Peak memory includes the JVM and the Python interpreter. Cold time excludes runtime startup (JVM boot, Python imports) but includes lazy initialisation and JIT warm-up.
- **MuPDF extracts more by design.** MuPDF also extracts form-field and annotation text, while pdfrs reads only page content, so character counts differ on documents with filled-in forms.
- **Noise.** WSL and laptop CPUs (frequency scaling, hybrid cores) add noise. Compare runs from the same machine, and treat differences under about 10% as noise.

## License

MIT. See `LICENSE`.
