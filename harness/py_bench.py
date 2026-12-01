"""Benchmark harness for Python PDF libraries, used by run.py.

Same protocol as the other harnesses: read the file once, then each
iteration parses it and extracts the text of every page. Prints one JSON line.

    python py_bench.py --lib pypdf|pymupdf [--warmup 2] [--iterations 10] [--budget-ms 5000] file.pdf
"""

import argparse
import io
import json
import sys
import time


def count_chars(text):
    return sum(1 for c in text if not c.isspace())


def run_pypdf(data):
    import pypdf

    reader = pypdf.PdfReader(io.BytesIO(data))
    pages = len(reader.pages)
    chars = errors = 0
    for page in reader.pages:
        try:
            chars += count_chars(page.extract_text())
        except Exception:
            errors += 1
    return pages, chars, errors


def run_pymupdf(data):
    import pymupdf

    doc = pymupdf.open(stream=data, filetype="pdf")
    try:
        pages = doc.page_count
        chars = errors = 0
        for page in doc:
            try:
                chars += count_chars(page.get_text())
            except Exception:
                errors += 1
        return pages, chars, errors
    finally:
        doc.close()


LIBS = {
    "pypdf": (run_pypdf, lambda: __import__("pypdf").__version__),
    "pymupdf": (run_pymupdf, lambda: "MuPDF " + __import__("pymupdf").VersionFitz),
}


def peak_rss_kb():
    """Peak resident memory in KiB (VmHWM, Linux only), measured after exec."""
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
    p.add_argument("--lib", required=True, choices=sorted(LIBS))
    p.add_argument("--warmup", type=int, default=2)
    p.add_argument("--iterations", type=int, default=10)
    p.add_argument("--budget-ms", type=float, default=5000)
    p.add_argument("file")
    a = p.parse_args()

    run, version = LIBS[a.lib]
    version = version()  # Imports the library outside the timed region.
    if a.lib == "pymupdf":
        import pymupdf

        pymupdf.TOOLS.mupdf_display_errors(False)
        pymupdf.TOOLS.mupdf_display_warnings(False)
    with open(a.file, "rb") as f:
        data = f.read()

    start = time.perf_counter()
    try:
        pages, chars, errors = run(data)
    except Exception as e:  # Whole-document failure.
        print(json.dumps({"error": f"{type(e).__name__}: {e}"}))
        sys.exit(1)
    cold_ms = (time.perf_counter() - start) * 1000
    for _ in range(1, a.warmup):
        run(data)
    times = []
    budget_start = time.perf_counter()
    while len(times) < max(1, a.iterations):
        t = time.perf_counter()
        run(data)
        times.append((time.perf_counter() - t) * 1000)
        if (time.perf_counter() - budget_start) * 1000 > a.budget_ms:
            break
    print(json.dumps({
        "library": a.lib,
        "version": version,
        "pages": pages,
        "chars": chars,
        "page_errors": errors,
        "cold_ms": round(cold_ms, 3),
        # Upper median, as in the Rust and Java harnesses.
        "warm_ms": round(sorted(times)[len(times) // 2], 3),
        "iterations": len(times),
        "peak_rss_kb": peak_rss_kb(),
    }))


if __name__ == "__main__":
    main()
