# Signing benchmark (ECDSA P-256)

- Date: 2026-12-02T00:41:19
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs e96c1d5 (release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + incremental signature in memory (ECDSA P-256, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 4.7 | 1.00× | 8.7 | 4 / 6 | 2.7 |
| openpdf | 14/14 | 123 | 25.73× | 2489 | 192 / 271 | 20.6 |
| pyhanko | 14/14 | 236 | 56.99× | 469 | 71 / 73 | 5.3 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; pyHanko its default).
- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.
- ECDSA: OpenPDF labels the signature algorithm with the key OID (id-ecPublicKey) instead of `ecdsa-with-SHA256`. The signature value is correct, but strict validators (pyHanko) reject it.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | pyhanko |
|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 0.5 / 4 | 14.1 / 256 | 19.1 / 72 |
| doc-3857345f42 | ? | 370.5 | 0.5 / 4 | 14.3 / 266 | 21.5 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 0.5 / 4 | 16.7 / 271 | 21.1 / 73 |
| doc-104d99c2d7 | ? | 421.7 | 0.5 / 4 | 17.1 / 258 | 21.0 / 72 |
| doc-be540d798c | ? | 631.3 | 0.5 / 5 | 10.6 / 263 | 16.5 / 73 |
| doc-7be2248790 | ? | 170.2 | 0.3 / 4 | 6.3 / 188 | 19.8 / 71 |
| doc-f3c2400395 | ? | 62.4 | 0.2 / 4 | 6.6 / 189 | 16.0 / 70 |
| doc-cb6d0dc152 | ? | 1462.5 | 0.6 / 6 | 10.5 / 245 | 14.5 / 73 |
| doc-0d34ff7ff1 | ? | 53.3 | 0.2 / 3 | 6.2 / 192 | 15.6 / 69 |
| doc-65286f4e0b | ? | 101.8 | 0.2 / 4 | 4.3 / 185 | 13.1 / 69 |
| doc-3df79d34ab | ? | 13.0 | 0.1 / 3 | 3.4 / 168 | 13.1 / 68 |
| doc-a7477d4823 | ? | 64.5 | 0.1 / 3 | 4.5 / 185 | 14.1 / 69 |
| doc-329db9dc7a | ? | 30.0 | 0.1 / 3 | 3.3 / 172 | 14.4 / 68 |
| doc-494e0529ea | ? | 19.7 | 0.2 / 3 | 5.0 / 170 | 16.7 / 70 |
