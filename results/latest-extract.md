# Text extraction benchmark

- Date: 2026-12-04T01:15:32
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 00ae28c (main, release, x86_64-unknown-linux-gnu)
- mupdf: MuPDF 1.28.6
- pypdf: 7.2.0
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + extract all pages; 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Chars |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 78.7 | 1.00× | 86.0 | 4 / 5 | 487884 |
| openpdf | 14/14 | 407 | 13.74× | 2558 | 296 / 499 | 478148 |
| mupdf | 14/14 | 243 | 5.95× | 285 | 57 / 59 | 489576 |
| pypdf | 14/14 | 2958 | 32.64× | 3343 | 44 / 72 | 489242 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Chars`: non-whitespace characters extracted. MuPDF also extracts form-field and annotation text, which pdfrs deliberately ignores (page content only).

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | mupdf | pypdf |
|---|---|---|---|---|---|---|
| doc-9333d22aee | 28 | 361.2 | 10.9 / 4 | 61.8 / 434 | 36.6 / 57 | 489 / 45 |
| doc-3857345f42 | 27 | 370.5 | 12.4 / 4 | 60.6 / 401 | 36.4 / 57 | 485 / 45 |
| doc-3618bc84f9 | 28 | 424.4 | 14.2 / 4 | 65.2 / 400 | 41.8 / 58 | 556 / 45 |
| doc-104d99c2d7 | 27 | 421.7 | 13.8 / 4 | 63.2 / 400 | 39.4 / 58 | 529 / 44 |
| doc-be540d798c | 74 | 631.3 | 22.1 / 5 | 77.0 / 499 | 65.4 / 58 | 751 / 46 |
| doc-7be2248790 | 3 | 170.2 | 1.7 / 4 | 21.6 / 296 | 7.9 / 58 | 36.1 / 44 |
| doc-f3c2400395 | 1 | 62.4 | 0.3 / 4 | 4.9 / 138 | 1.3 / 56 | 10.2 / 41 |
| doc-cb6d0dc152 | 14 | 1462.5 | 1.7 / 5 | 25.7 / 336 | 4.9 / 59 | 66.2 / 72 |
| doc-0d34ff7ff1 | 1 | 53.3 | 0.4 / 4 | 8.4 / 169 | 1.5 / 56 | 14.1 / 42 |
| doc-65286f4e0b | 4 | 101.8 | 1.0 / 4 | 9.2 / 187 | 3.3 / 56 | 15.5 / 45 |
| doc-3df79d34ab | 1 | 13.0 | 0.0 / 3 | 0.9 / 54 | 0.3 / 55 | 0.6 / 38 |
| doc-a7477d4823 | 1 | 64.5 | 0.0 / 4 | 2.1 / 66 | 1.7 / 56 | 1.0 / 38 |
| doc-329db9dc7a | 1 | 30.0 | 0.0 / 3 | 1.7 / 60 | 0.9 / 56 | 0.8 / 38 |
| doc-494e0529ea | 2 | 19.7 | 0.1 / 4 | 4.4 / 102 | 1.7 / 56 | 4.2 / 40 |
