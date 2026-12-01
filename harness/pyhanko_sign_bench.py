"""Signing benchmark harness for pyHanko, used by run.py.

Each iteration parses the document and signs it incrementally in memory
(PAdES, ETSI.CAdES.detached, RSA or ECDSA key, SHA-256, invisible field). Prints one
JSON line like the other harnesses.

    python pyhanko_sign_bench.py --key key.pem --cert cert.pem [--out out.pdf] file.pdf
"""

import argparse
import io
import json
import logging
import time

logging.disable(logging.WARNING)


def peak_rss_kb():
    try:
        with open("/proc/self/status") as f:
            for line in f:
                if line.startswith("VmHWM:"):
                    return int(line.split()[1])
    except OSError:
        pass
    return 0


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--key", required=True)
    p.add_argument("--cert", required=True)
    p.add_argument("--out")
    p.add_argument("--warmup", type=int, default=2)
    p.add_argument("--iterations", type=int, default=10)
    p.add_argument("--budget-ms", type=float, default=5000)
    p.add_argument("file")
    a = p.parse_args()

    from importlib.metadata import version
    from pyhanko.pdf_utils.incremental_writer import IncrementalPdfFileWriter
    from pyhanko.sign import fields, signers

    # Key loading is setup, not part of the timed work.
    signer = signers.SimpleSigner.load(a.key, a.cert)
    meta = signers.PdfSignatureMetadata(
        field_name="BenchSig",
        reason="Benchmark",
        md_algorithm="sha256",
        subfilter=fields.SigSeedSubFilter.PADES,
    )
    with open(a.file, "rb") as f:
        data = f.read()

    def run():
        writer = IncrementalPdfFileWriter(io.BytesIO(data), strict=False)
        out = io.BytesIO()
        signers.sign_pdf(writer, meta, signer=signer, output=out)
        return out.getvalue()

    start = time.perf_counter()
    try:
        first = run()
    except Exception as e:
        print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
        raise SystemExit(1)
    cold_ms = (time.perf_counter() - start) * 1000
    if a.out:
        with open(a.out, "wb") as f:
            f.write(first)
    for _ in range(1, a.warmup):
        run()
    times = []
    budget_start = time.perf_counter()
    while len(times) < max(1, a.iterations):
        t = time.perf_counter()
        run()
        times.append((time.perf_counter() - t) * 1000)
        if (time.perf_counter() - budget_start) * 1000 > a.budget_ms:
            break
    print(json.dumps({
        "library": "pyhanko",
        "version": version("pyhanko"),
        "output_bytes": len(first),
        "cold_ms": round(cold_ms, 3),
        "warm_ms": round(sorted(times)[len(times) // 2], 3),
        "iterations": len(times),
        "peak_rss_kb": peak_rss_kb(),
    }))


if __name__ == "__main__":
    main()
