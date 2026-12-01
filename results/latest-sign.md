# Signing benchmark

- Date: 2026-12-01T23:50:42
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 4c05c78-dirty (release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + incremental signature in memory (RSA-2048, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 14.8 | 1.00× | 19.4 | 4 / 8 | 3.7 |
| openpdf | 14/14 | 118 | 7.12× | 2133 | 177 / 260 | 20.6 |
| pyhanko | 14/14 | 938 | 64.10× | 1104 | 70 / 72 | 6.5 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs reserves an estimate from the certificate chain; OpenPDF 8 KB; pyHanko its default).
- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | pyhanko |
|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 1.2 / 4 | 12.8 / 250 | 68.4 / 72 |
| doc-3857345f42 | ? | 370.5 | 1.2 / 4 | 13.7 / 244 | 71.1 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 1.2 / 4 | 14.1 / 260 | 73.6 / 72 |
| doc-104d99c2d7 | ? | 421.7 | 1.2 / 4 | 13.5 / 248 | 72.1 / 72 |
| doc-be540d798c | ? | 631.3 | 1.2 / 5 | 13.2 / 248 | 65.7 / 72 |
| doc-7be2248790 | ? | 170.2 | 1.0 / 4 | 7.4 / 176 | 68.3 / 70 |
| doc-f3c2400395 | ? | 62.4 | 1.0 / 4 | 6.9 / 171 | 63.9 / 69 |
| doc-cb6d0dc152 | ? | 1462.5 | 1.5 / 8 | 9.0 / 228 | 65.6 / 72 |
| doc-0d34ff7ff1 | ? | 53.3 | 0.9 / 4 | 6.3 / 168 | 66.3 / 69 |
| doc-65286f4e0b | ? | 101.8 | 0.9 / 4 | 4.4 / 161 | 63.7 / 68 |
| doc-3df79d34ab | ? | 13.0 | 0.9 / 3 | 3.6 / 160 | 63.1 / 67 |
| doc-a7477d4823 | ? | 64.5 | 0.9 / 4 | 4.2 / 177 | 64.4 / 68 |
| doc-329db9dc7a | ? | 30.0 | 0.9 / 3 | 4.3 / 167 | 65.0 / 67 |
| doc-494e0529ea | ? | 19.7 | 0.9 / 4 | 4.5 / 162 | 67.2 / 68 |
