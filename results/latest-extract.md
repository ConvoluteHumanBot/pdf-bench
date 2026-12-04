# Text extraction benchmark

- Date: 2026-12-04T11:09:10
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 136f4c4 (main, release, x86_64-unknown-linux-gnu)
- mupdf: MuPDF 1.28.6
- pypdf: 7.2.0
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- itext: iText Core 9.8.1
- Protocol: parse + extract all pages; 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Chars |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 65.8 | 1.00× | 80.8 | 4 / 5 | 487884 |
| openpdf | 14/14 | 380 | 13.39× | 2436 | 297 / 487 | 478148 |
| itext | 14/14 | 409 | 14.58× | 3541 | 237 / 795 | 489244 |
| mupdf | 14/14 | 202 | 5.50× | 250 | 57 / 59 | 489576 |
| pypdf | 14/14 | 2385 | 29.18× | 2746 | 44 / 72 | 489242 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Chars`: non-whitespace characters extracted. MuPDF also extracts form-field and annotation text, which pdfrs deliberately ignores (page content only).

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | itext | mupdf | pypdf |
|---|---|---|---|---|---|---|---|
| doc-9333d22aee | 28 | 361.2 | 10.8 / 4 | 56.1 / 418 | 51.2 / 397 | 30.1 / 57 | 383 / 45 |
| doc-3857345f42 | 27 | 370.5 | 9.5 / 4 | 54.1 / 425 | 49.4 / 405 | 30.5 / 57 | 382 / 44 |
| doc-3618bc84f9 | 28 | 424.4 | 11.1 / 4 | 59.9 / 414 | 53.9 / 411 | 33.4 / 58 | 438 / 45 |
| doc-104d99c2d7 | 27 | 421.7 | 11.5 / 4 | 56.9 / 487 | 52.7 / 419 | 32.0 / 58 | 432 / 44 |
| doc-be540d798c | 74 | 631.3 | 18.0 / 5 | 73.3 / 477 | 130 / 795 | 53.4 / 58 | 616 / 46 |
| doc-7be2248790 | 3 | 170.2 | 1.5 / 4 | 20.7 / 297 | 15.1 / 237 | 7.3 / 58 | 32.1 / 44 |
| doc-f3c2400395 | 1 | 62.4 | 0.3 / 4 | 4.7 / 139 | 10.0 / 162 | 1.3 / 56 | 9.3 / 41 |
| doc-cb6d0dc152 | 14 | 1462.5 | 1.6 / 5 | 25.6 / 325 | 19.7 / 308 | 4.8 / 59 | 57.3 / 72 |
| doc-0d34ff7ff1 | 1 | 53.3 | 0.3 / 4 | 7.9 / 169 | 8.9 / 153 | 1.3 / 56 | 13.4 / 42 |
| doc-65286f4e0b | 4 | 101.8 | 0.9 / 4 | 12.9 / 194 | 9.2 / 157 | 3.1 / 56 | 16.9 / 44 |
| doc-3df79d34ab | 1 | 13.0 | 0.0 / 3 | 0.9 / 55 | 1.9 / 74 | 0.3 / 55 | 0.6 / 38 |
| doc-a7477d4823 | 1 | 64.5 | 0.1 / 4 | 1.8 / 68 | 2.1 / 84 | 1.6 / 56 | 0.8 / 38 |
| doc-329db9dc7a | 1 | 30.0 | 0.0 / 3 | 1.2 / 60 | 1.8 / 74 | 0.8 / 56 | 0.7 / 38 |
| doc-494e0529ea | 2 | 19.7 | 0.1 / 4 | 3.6 / 97 | 2.7 / 94 | 1.7 / 56 | 3.7 / 40 |
