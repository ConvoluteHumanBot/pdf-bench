# Signing benchmark (ECDSA P-256)

- Date: 2026-12-04T01:16:59
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 00ae28c (main, release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + incremental signature in memory (ECDSA P-256, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 4.2 | 1.00× | 8.3 | 4 / 6 | 2.7 |
| openpdf | 14/14 | 109 | 25.61× | 2284 | 201 / 278 | 20.6 |
| pyhanko | 14/14 | 217 | 57.97× | 421 | 71 / 73 | 5.3 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; pyHanko its default).
- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.
- ECDSA: OpenPDF labels the signature algorithm with the key OID (id-ecPublicKey) instead of `ecdsa-with-SHA256`. The signature value is correct, but strict validators (pyHanko) reject it.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | pyhanko |
|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 0.5 / 5 | 12.7 / 278 | 19.1 / 72 |
| doc-3857345f42 | ? | 370.5 | 0.5 / 5 | 11.2 / 247 | 17.7 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 0.5 / 5 | 15.3 / 273 | 20.1 / 73 |
| doc-104d99c2d7 | ? | 421.7 | 0.5 / 5 | 14.3 / 269 | 19.4 / 72 |
| doc-be540d798c | ? | 631.3 | 0.4 / 5 | 9.5 / 248 | 14.6 / 72 |
| doc-7be2248790 | ? | 170.2 | 0.3 / 4 | 7.7 / 201 | 17.9 / 71 |
| doc-f3c2400395 | ? | 62.4 | 0.2 / 4 | 6.4 / 190 | 13.8 / 70 |
| doc-cb6d0dc152 | ? | 1462.5 | 0.5 / 6 | 8.7 / 235 | 13.2 / 73 |
| doc-0d34ff7ff1 | ? | 53.3 | 0.2 / 4 | 5.3 / 189 | 16.8 / 70 |
| doc-65286f4e0b | ? | 101.8 | 0.2 / 4 | 4.4 / 180 | 13.6 / 69 |
| doc-3df79d34ab | ? | 13.0 | 0.1 / 4 | 3.3 / 171 | 12.0 / 68 |
| doc-a7477d4823 | ? | 64.5 | 0.1 / 4 | 3.4 / 184 | 12.6 / 69 |
| doc-329db9dc7a | ? | 30.0 | 0.1 / 4 | 3.1 / 175 | 12.3 / 68 |
| doc-494e0529ea | ? | 19.7 | 0.2 / 4 | 4.1 / 179 | 14.4 / 70 |
