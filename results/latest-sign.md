# Signing benchmark (RSA-2048)

- Date: 2026-12-04T01:16:29
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 00ae28c (main, release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + incremental signature in memory (RSA-2048, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 16.2 | 1.00× | 19.5 | 4 / 7 | 3.7 |
| openpdf | 14/14 | 128 | 6.94× | 2165 | 181 / 267 | 20.6 |
| pyhanko | 14/14 | 990 | 62.82× | 1120 | 70 / 72 | 6.5 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; pyHanko its default).
- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | pyhanko |
|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 1.3 / 5 | 15.2 / 262 | 76.5 / 72 |
| doc-3857345f42 | ? | 370.5 | 1.2 / 5 | 17.1 / 252 | 71.7 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 1.2 / 5 | 15.7 / 252 | 75.4 / 72 |
| doc-104d99c2d7 | ? | 421.7 | 1.3 / 5 | 16.7 / 267 | 76.3 / 72 |
| doc-be540d798c | ? | 631.3 | 1.2 / 5 | 12.7 / 243 | 69.8 / 72 |
| doc-7be2248790 | ? | 170.2 | 1.1 / 4 | 6.6 / 181 | 75.4 / 70 |
| doc-f3c2400395 | ? | 62.4 | 1.1 / 4 | 6.7 / 177 | 67.9 / 69 |
| doc-cb6d0dc152 | ? | 1462.5 | 2.1 / 7 | 10.7 / 231 | 66.6 / 72 |
| doc-0d34ff7ff1 | ? | 53.3 | 1.0 / 4 | 6.1 / 173 | 71.9 / 69 |
| doc-65286f4e0b | ? | 101.8 | 0.9 / 4 | 4.6 / 179 | 68.6 / 68 |
| doc-3df79d34ab | ? | 13.0 | 0.9 / 4 | 3.7 / 170 | 66.1 / 67 |
| doc-a7477d4823 | ? | 64.5 | 0.9 / 4 | 4.0 / 167 | 66.6 / 68 |
| doc-329db9dc7a | ? | 30.0 | 0.9 / 4 | 4.0 / 161 | 68.2 / 67 |
| doc-494e0529ea | ? | 19.7 | 1.0 / 4 | 4.7 / 174 | 69.2 / 68 |
