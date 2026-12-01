# Text extraction benchmark

- Date: 2026-12-01T23:26:41
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 3d87305 (release, x86_64-unknown-linux-gnu)
- mupdf: MuPDF 1.28.6
- pypdf: 7.2.0
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + extract all pages; 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Chars |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 67.8 | 1.00× | 71.4 | 4 / 5 | 487884 |
| openpdf | 14/14 | 377 | 12.63× | 2448 | 294 / 487 | 478148 |
| mupdf | 14/14 | 211 | 5.47× | 271 | 57 / 59 | 489576 |
| pypdf | 14/14 | 2521 | 29.41× | 2796 | 44 / 72 | 489242 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Chars`: non-whitespace characters extracted. MuPDF also extracts form-field and annotation text, which pdfrs deliberately ignores (page content only).

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | mupdf | pypdf |
|---|---|---|---|---|---|---|
| doc-9333d22aee | 28 | 361.2 | 10.3 / 4 | 61.0 / 432 | 32.5 / 57 | 404 / 45 |
| doc-3857345f42 | 27 | 370.5 | 10.4 / 4 | 55.8 / 410 | 31.1 / 57 | 406 / 45 |
| doc-3618bc84f9 | 28 | 424.4 | 11.8 / 4 | 59.5 / 440 | 34.2 / 58 | 461 / 45 |
| doc-104d99c2d7 | 27 | 421.7 | 11.5 / 4 | 59.7 / 482 | 33.9 / 58 | 458 / 44 |
| doc-be540d798c | 74 | 631.3 | 18.7 / 5 | 68.6 / 487 | 56.8 / 58 | 657 / 46 |
| doc-7be2248790 | 3 | 170.2 | 1.7 / 4 | 18.0 / 294 | 7.3 / 58 | 32.9 / 44 |
| doc-f3c2400395 | 1 | 62.4 | 0.3 / 4 | 4.8 / 138 | 1.4 / 56 | 10.1 / 41 |
| doc-cb6d0dc152 | 14 | 1462.5 | 1.6 / 5 | 27.0 / 336 | 4.7 / 59 | 58.8 / 72 |
| doc-0d34ff7ff1 | 1 | 53.3 | 0.3 / 4 | 7.2 / 174 | 1.3 / 56 | 12.4 / 42 |
| doc-65286f4e0b | 4 | 101.8 | 0.9 / 4 | 8.1 / 188 | 3.1 / 56 | 14.6 / 45 |
| doc-3df79d34ab | 1 | 13.0 | 0.0 / 3 | 1.1 / 54 | 0.3 / 55 | 0.6 / 38 |
| doc-a7477d4823 | 1 | 64.5 | 0.0 / 3 | 1.8 / 68 | 1.6 / 56 | 0.9 / 38 |
| doc-329db9dc7a | 1 | 30.0 | 0.1 / 3 | 1.2 / 60 | 0.8 / 56 | 0.8 / 38 |
| doc-494e0529ea | 2 | 19.7 | 0.1 / 4 | 3.6 / 98 | 1.7 / 56 | 4.0 / 40 |
