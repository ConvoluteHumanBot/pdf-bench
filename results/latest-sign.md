# Signing benchmark (RSA-2048)

- Date: 2026-12-02T00:16:08
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 718d8bc (release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- Protocol: parse + incremental signature in memory (RSA-2048, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 15.1 | 1.00× | 18.7 | 4 / 6 | 3.7 |
| openpdf | 14/14 | 122 | 7.17× | 2202 | 179 / 262 | 20.6 |
| pyhanko | 14/14 | 977 | 65.54× | 1159 | 70 / 72 | 6.5 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; pyHanko its default).
- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | pyhanko |
|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 1.2 / 4 | 13.5 / 248 | 68.4 / 72 |
| doc-3857345f42 | ? | 370.5 | 1.2 / 4 | 14.6 / 254 | 70.6 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 1.1 / 4 | 15.0 / 262 | 70.9 / 72 |
| doc-104d99c2d7 | ? | 421.7 | 1.2 / 4 | 13.5 / 245 | 73.5 / 72 |
| doc-be540d798c | ? | 631.3 | 1.3 / 5 | 11.8 / 239 | 68.0 / 72 |
| doc-7be2248790 | ? | 170.2 | 1.0 / 4 | 7.7 / 176 | 72.5 / 70 |
| doc-f3c2400395 | ? | 62.4 | 0.9 / 4 | 6.8 / 171 | 70.0 / 69 |
| doc-cb6d0dc152 | ? | 1462.5 | 1.4 / 6 | 11.7 / 230 | 66.4 / 72 |
| doc-0d34ff7ff1 | ? | 53.3 | 1.0 / 3 | 7.2 / 178 | 72.4 / 69 |
| doc-65286f4e0b | ? | 101.8 | 1.0 / 4 | 4.4 / 167 | 65.8 / 68 |
| doc-3df79d34ab | ? | 13.0 | 0.9 / 3 | 3.3 / 165 | 69.8 / 67 |
| doc-a7477d4823 | ? | 64.5 | 0.9 / 3 | 4.5 / 179 | 68.6 / 68 |
| doc-329db9dc7a | ? | 30.0 | 0.9 / 3 | 3.5 / 159 | 69.1 / 67 |
| doc-494e0529ea | ? | 19.7 | 1.0 / 3 | 4.7 / 160 | 70.8 / 68 |
