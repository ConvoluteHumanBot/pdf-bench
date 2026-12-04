# Signing benchmark (RSA-2048)

- Date: 2026-12-04T11:37:32
- CPU: Intel(R) Core(TM) Ultra 7 255H — Linux 6.18.58.1-microsoft-standard-WSL2
- pdfrs 136f4c4 (main, release, x86_64-unknown-linux-gnu)
- pyhanko: 0.38.2
- openpdf: 3.0.6-SNAPSHOT (03e6e4ed)
- itext: iText Core 9.8.1
- Protocol: parse + incremental signature in memory (RSA-2048, SHA-256, invisible field); 3 warm-up runs, median of up to 10 timed runs (max 5000 ms per document)

## Summary

| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | Added KB median |
|---|---|---|---|---|---|---|
| pdfrs | 14/14 | 14.3 | 1.00× | 22.1 | 4 / 7 | 3.7 |
| openpdf | 14/14 | 116 | 7.16× | 1963 | 187 / 258 | 20.6 |
| itext | 14/14 | 113 | 7.48× | 2193 | 184 / 225 | 21.0 |
| pyhanko | 14/14 | 888 | 62.86× | 1004 | 70 / 72 | 6.5 |

- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).
- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), excluding runtime startup (JVM boot, Python imports).
- `Peak RSS` includes the runtime (JVM heap, Python interpreter).
- `Added KB`: size of the appended revision, mostly the reserved signature space (pdfrs computes the exact CMS size from the key and certificates; OpenPDF 8 KB; iText and pyHanko their default estimates).
- Formats: pdfrs, iText and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.

## Per document (warm ms / peak RSS MB)

| Document | Pages | KB | pdfrs | openpdf | itext | pyhanko |
|---|---|---|---|---|---|---|
| doc-9333d22aee | ? | 361.2 | 1.4 / 5 | 14.1 / 250 | 13.7 / 194 | 68.5 / 72 |
| doc-3857345f42 | ? | 370.5 | 1.2 / 5 | 13.8 / 249 | 11.4 / 194 | 68.0 / 72 |
| doc-3618bc84f9 | ? | 424.4 | 1.2 / 5 | 14.7 / 258 | 11.7 / 200 | 67.8 / 72 |
| doc-104d99c2d7 | ? | 421.7 | 1.2 / 5 | 12.7 / 243 | 9.5 / 194 | 69.3 / 72 |
| doc-be540d798c | ? | 631.3 | 1.2 / 5 | 12.3 / 238 | 9.0 / 193 | 63.4 / 72 |
| doc-7be2248790 | ? | 170.2 | 1.0 / 4 | 7.7 / 187 | 9.6 / 184 | 63.1 / 70 |
| doc-f3c2400395 | ? | 62.4 | 0.9 / 4 | 5.8 / 181 | 8.0 / 161 | 61.8 / 69 |
| doc-cb6d0dc152 | ? | 1462.5 | 1.2 / 7 | 9.8 / 245 | 7.8 / 225 | 61.1 / 72 |
| doc-0d34ff7ff1 | ? | 53.3 | 0.9 / 4 | 5.9 / 168 | 8.0 / 161 | 62.1 / 69 |
| doc-65286f4e0b | ? | 101.8 | 0.9 / 4 | 4.3 / 166 | 5.3 / 153 | 60.5 / 68 |
| doc-3df79d34ab | ? | 13.0 | 0.8 / 4 | 3.3 / 164 | 3.8 / 137 | 60.4 / 67 |
| doc-a7477d4823 | ? | 64.5 | 0.8 / 4 | 4.2 / 169 | 5.1 / 153 | 59.5 / 68 |
| doc-329db9dc7a | ? | 30.0 | 0.8 / 4 | 3.5 / 165 | 4.5 / 148 | 60.3 / 68 |
| doc-494e0529ea | ? | 19.7 | 0.9 / 4 | 4.2 / 167 | 5.5 / 148 | 62.3 / 69 |
