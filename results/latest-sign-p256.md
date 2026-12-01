# Signing benchmark (ECDSA P-256)

- Date: 2026-12-02T00:16:38
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 718d8bc (release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + incremental signature in memory (ECDSA P-256, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 4.2 | 1.00× | 8.6 | 4 / 6 | 2.7 |
| openpdf | 14/14 | 121 | 27.05× | 2371 | 190 / 273 | 20.6 |
| pyhanko | 14/14 | 220 | 58.58× | 409 | 71 / 73 | 5.2 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; pyHanko its default).
- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.
- ECDSA: OpenPDF labels the signature algorithm with the key OID (id-ecPublicKey) instead of `ecdsa-with-SHA256`. The signature value is correct, but strict validators (pyHanko) reject it.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | pyhanko |
|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 0.5 / 4 | 14.4 / 256 | 19.4 / 72 |
| doc-3857345f42 | ? | 370.5 | 0.4 / 4 | 14.4 / 273 | 18.4 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 0.4 / 4 | 16.0 / 254 | 20.4 / 73 |
| doc-104d99c2d7 | ? | 421.7 | 0.4 / 4 | 14.7 / 256 | 18.9 / 72 |
| doc-be540d798c | ? | 631.3 | 0.5 / 5 | 13.3 / 258 | 14.8 / 72 |
| doc-7be2248790 | ? | 170.2 | 0.3 / 4 | 7.1 / 190 | 18.3 / 71 |
| doc-f3c2400395 | ? | 62.4 | 0.2 / 4 | 6.6 / 189 | 14.6 / 70 |
| doc-cb6d0dc152 | ? | 1462.5 | 0.6 / 6 | 11.4 / 246 | 13.4 / 73 |
| doc-0d34ff7ff1 | ? | 53.3 | 0.2 / 3 | 6.0 / 186 | 14.6 / 70 |
| doc-65286f4e0b | ? | 101.8 | 0.2 / 4 | 4.0 / 183 | 13.3 / 69 |
| doc-3df79d34ab | ? | 13.0 | 0.1 / 3 | 2.6 / 167 | 12.5 / 68 |
| doc-a7477d4823 | ? | 64.5 | 0.1 / 3 | 3.9 / 175 | 13.9 / 69 |
| doc-329db9dc7a | ? | 30.0 | 0.1 / 3 | 3.0 / 190 | 12.8 / 68 |
| doc-494e0529ea | ? | 19.7 | 0.2 / 3 | 3.7 / 182 | 14.9 / 70 |
