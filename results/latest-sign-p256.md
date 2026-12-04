# Signing benchmark (ECDSA P-256)

- Date: 2026-12-04T11:38:15
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 136f4c4 (main, release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- itext: iText Core 9.8.1
- Protocol: parse + incremental signature in memory (ECDSA P-256, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 4.6 | 1.00× | 11.8 | 4 / 6 | 2.7 |
| openpdf | 14/14 | 108 | 21.67× | 2133 | 196 / 272 | 20.6 |
| itext | 14/14 | 99.6 | 21.69× | 2389 | 193 / 230 | 21.0 |
| pyhanko | 14/14 | 181 | 43.03× | 296 | 71 / 73 | 5.3 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; iText and pyHanko their default estimates).
- Formats: pdfrs, iText and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.
- ECDSA: OpenPDF labels the signature algorithm with the key OID (id-ecPublicKey) instead of `ecdsa-with-SHA256`. The signature value is correct, but strict validators (pyHanko) reject it.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | itext | pyhanko |
|---|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 0.5 / 5 | 11.1 / 258 | 9.7 / 193 | 16.5 / 73 |
| doc-3857345f42 | ? | 370.5 | 0.4 / 5 | 12.9 / 266 | 11.0 / 205 | 15.6 / 73 |
| doc-3618bc84f9 | ? | 424.4 | 0.4 / 5 | 14.0 / 272 | 10.7 / 200 | 16.4 / 73 |
| doc-104d99c2d7 | ? | 421.7 | 0.4 / 5 | 14.0 / 258 | 10.0 / 197 | 15.8 / 73 |
| doc-be540d798c | ? | 631.3 | 0.4 / 5 | 11.8 / 263 | 6.3 / 197 | 12.3 / 73 |
| doc-7be2248790 | ? | 170.2 | 0.3 / 4 | 7.0 / 196 | 10.4 / 204 | 14.8 / 71 |
| doc-f3c2400395 | ? | 62.4 | 0.2 / 4 | 5.6 / 182 | 8.1 / 176 | 11.9 / 70 |
| doc-cb6d0dc152 | ? | 1462.5 | 0.5 / 6 | 10.7 / 240 | 7.5 / 230 | 11.1 / 73 |
| doc-0d34ff7ff1 | ? | 53.3 | 0.5 / 4 | 5.5 / 183 | 7.8 / 166 | 12.1 / 70 |
| doc-65286f4e0b | ? | 101.8 | 0.2 / 4 | 3.7 / 194 | 3.7 / 156 | 10.8 / 69 |
| doc-3df79d34ab | ? | 13.0 | 0.1 / 4 | 2.5 / 176 | 2.7 / 144 | 10.5 / 68 |
| doc-a7477d4823 | ? | 64.5 | 0.2 / 4 | 3.2 / 174 | 3.8 / 158 | 11.2 / 69 |
| doc-329db9dc7a | ? | 30.0 | 0.2 / 4 | 2.9 / 182 | 3.4 / 153 | 10.7 / 69 |
| doc-494e0529ea | ? | 19.7 | 0.3 / 4 | 3.1 / 171 | 4.6 / 152 | 11.8 / 70 |
