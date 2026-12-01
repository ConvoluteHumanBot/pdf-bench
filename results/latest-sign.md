# Signing benchmark (RSA-2048)

- Date: 2026-12-02T00:40:48
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs e96c1d5 (release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + incremental signature in memory (RSA-2048, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 15.6 | 1.00× | 21.7 | 4 / 6 | 3.7 |
| openpdf | 14/14 | 129 | 7.35× | 2277 | 179 / 264 | 20.6 |
| pyhanko | 14/14 | 1019 | 65.81× | 1231 | 70 / 72 | 6.5 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; pyHanko its default).
- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | pyhanko |
|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 1.2 / 4 | 15.0 / 260 | 71.6 / 72 |
| doc-3857345f42 | ? | 370.5 | 1.2 / 4 | 13.6 / 248 | 72.5 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 1.2 / 4 | 16.6 / 260 | 72.2 / 72 |
| doc-104d99c2d7 | ? | 421.7 | 1.2 / 4 | 15.0 / 264 | 72.5 / 72 |
| doc-be540d798c | ? | 631.3 | 1.3 / 5 | 12.4 / 251 | 66.6 / 72 |
| doc-7be2248790 | ? | 170.2 | 1.0 / 4 | 8.8 / 178 | 74.9 / 70 |
| doc-f3c2400395 | ? | 62.4 | 0.9 / 4 | 6.4 / 170 | 69.0 / 69 |
| doc-cb6d0dc152 | ? | 1462.5 | 1.5 / 6 | 11.6 / 226 | 75.1 / 72 |
| doc-0d34ff7ff1 | ? | 53.3 | 1.0 / 4 | 7.1 / 173 | 82.9 / 69 |
| doc-65286f4e0b | ? | 101.8 | 1.2 / 4 | 4.8 / 172 | 65.8 / 68 |
| doc-3df79d34ab | ? | 13.0 | 0.9 / 3 | 3.6 / 160 | 75.0 / 67 |
| doc-a7477d4823 | ? | 64.5 | 1.0 / 3 | 4.9 / 171 | 73.6 / 68 |
| doc-329db9dc7a | ? | 30.0 | 1.0 / 3 | 4.0 / 179 | 72.6 / 67 |
| doc-494e0529ea | ? | 19.7 | 1.1 / 3 | 5.5 / 168 | 74.8 / 68 |
