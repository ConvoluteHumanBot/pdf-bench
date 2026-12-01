"""Text-extraction benchmark: pdfrs vs OpenPDF, MuPDF (PyMuPDF) and pypdf.

Each library runs in its own process per document (so peak memory is
measured per library and per document) through a harness in harness/
that follows the same protocol: read the file once, then parse it and
extract the text of every page, repeatedly.

Metrics per library and document:
  warm_ms   median time of the timed iterations (steady state; JIT warmed up)
  cold_ms   first iteration in a fresh process (lazy init, class loading, JIT)
  wall_ms   whole process, including runtime startup (JVM, Python imports)
  rss_mb    peak resident memory of the process (VmHWM; includes the runtime)
  chars     non-whitespace characters extracted (a rough coverage check)

Results are written to results/<timestamp>.json and
results/latest.md. Document names are replaced by a content hash so
that results from private documents can be shared.

Normally started through run.sh, which builds the pdfrs harness.
"""

import argparse
import datetime
import hashlib
import json
import math
import os
import platform
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent


DEFAULT_LIBS = {
    "extract": ["pdfrs", "openpdf", "mupdf", "pypdf"],
    "sign": ["pdfrs", "openpdf", "pyhanko"],
}


def harnesses(args):
    home = Path(args.bench_home)
    java = home / "jdk" / "bin" / "java"
    py = home / "venv" / "bin" / "python"
    bins = Path(args.pdfrs_bin_dir or ".")
    if args.operation == "extract":
        cp = os.pathsep.join([str(home / "openpdf-core.jar"), str(home / "classes")])
        py_bench = ROOT / "harness" / "py_bench.py"
        all_libs = {
            "pdfrs": [str(bins / "bench_extract")],
            "openpdf": [str(java), "-cp", cp, "OpenPdfBench"],
            "mupdf": [str(py), str(py_bench), "--lib", "pymupdf"],
            "pypdf": [str(py), str(py_bench), "--lib", "pypdf"],
        }
    else:
        cp = os.pathsep.join([str(home / "openpdf-core.jar"), str(home / "lib" / "*"), str(home / "classes")])
        key = ["--key", str(home / "sign-key.pem"), "--cert", str(home / "sign-cert.pem")]
        all_libs = {
            "pdfrs": [str(bins / "bench_sign")] + key,
            "openpdf": [str(java), "-cp", cp, "OpenPdfSignBench"] + key,
            "pyhanko": [str(py), str(ROOT / "harness" / "pyhanko_sign_bench.py")] + key,
        }
    return {k: v for k, v in all_libs.items() if k in args.libs}


def run_measured(cmd, timeout_s):
    """Runs cmd; returns (exit code, stdout, wall ms, peak RSS MB, timed out)."""
    with tempfile.TemporaryFile() as err:
        start = time.perf_counter()
        proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=err)
        timed_out = threading.Event()

        def kill():
            timed_out.set()
            proc.kill()

        timer = threading.Timer(timeout_s, kill)
        timer.start()
        out = proc.stdout.read()
        # wait4 (instead of Popen.wait) reports the child's own resource usage.
        _, status, usage = os.wait4(proc.pid, 0)
        timer.cancel()
        wall_ms = (time.perf_counter() - start) * 1000
        proc.returncode = os.waitstatus_to_exitcode(status)
        rss_mb = usage.ru_maxrss / 1024  # Linux reports KiB.
        return proc.returncode, out.decode("utf-8", "replace"), wall_ms, rss_mb, timed_out.is_set()


def corpus(dirs):
    files = []
    for d in dirs:
        p = Path(d)
        if p.is_dir():
            files += sorted(f for f in p.iterdir() if f.suffix.lower() == ".pdf")
    return files


def doc_id(path):
    return "doc-" + hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def fmt_ms(v):
    if v is None:
        return "—"
    return f"{v:.1f}" if v < 100 else f"{v:.0f}"


def environment(args):
    def read(name):
        p = Path(args.bench_home) / name
        return p.read_text().strip() if p.exists() else "?"

    cpu = "?"
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    except OSError:
        pass
    pdfrs = str(args.pdfrs_repo)
    rev = subprocess.run(["git", "-C", pdfrs, "rev-parse", "--short", "HEAD"],
                         capture_output=True, text=True).stdout.strip()
    dirty = subprocess.run(["git", "-C", pdfrs, "status", "--porcelain", "--untracked-files=no"],
                           capture_output=True, text=True).stdout.strip()
    return {
        "date": datetime.datetime.now().isoformat(timespec="seconds"),
        "cpu": cpu,
        "os": f"{platform.system()} {platform.release()}",
        "pdfrs_commit": rev + ("-dirty" if dirty else ""),
        "pdfrs_build": args.pdfrs_build,
        "operation": args.operation,
        "openpdf": f"{read('openpdf-version.txt')} ({read('openpdf-commit.txt')})",
        "warmup": args.warmup,
        "iterations": args.iterations,
        "budget_ms": args.budget_ms,
    }


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--bench-home", default=os.path.expanduser("~/pdfrs-bench"))
    p.add_argument("--operation", choices=["extract", "sign"], default="extract")
    p.add_argument("--pdfrs-bin-dir", help="directory with the bench_extract / bench_sign binaries")
    p.add_argument("--render", metavar="RESULTS_JSON", help="only re-render the latest report from a saved results file")
    p.add_argument("--pdfrs-build", default="release", help="description of the pdfrs build, for the report")
    p.add_argument("--libs", nargs="+", help="libraries to run (default: all for the operation)")
    p.add_argument("--keep-outputs", metavar="DIR", help="sign: write each library's signed output here, for validation")
    p.add_argument("--pdfrs-repo", default=str(ROOT.parent / "pdfrs"), help="pdfrs checkout (for its commit and default corpus)")
    p.add_argument("--corpus", nargs="+", help="directories with PDFs (default: the pdfrs corpus, incl. private/)")
    p.add_argument("--warmup", type=int, default=3)
    p.add_argument("--iterations", type=int, default=10)
    p.add_argument("--budget-ms", type=int, default=5000, help="stop timing a document after this long")
    p.add_argument("--timeout-s", type=int, default=300)
    p.add_argument("--out", default=str(ROOT / "results"))
    args = p.parse_args()

    if args.render:
        saved = json.loads(Path(args.render).read_text())
        libs = list(saved["documents"][0]["libs"]) if saved["documents"] else []
        op = saved["environment"].get("operation", "extract")
        report = render(saved["environment"], saved["documents"], libs)
        (Path(args.out) / f"latest-{op}.md").write_text(report)
        print(report)
        return
    args.libs = args.libs or DEFAULT_LIBS[args.operation]
    if not args.pdfrs_bin_dir and "pdfrs" in args.libs:
        sys.exit("--pdfrs-bin-dir is required (use run.sh)")
    if args.keep_outputs:
        Path(args.keep_outputs).mkdir(parents=True, exist_ok=True)
    if not args.corpus:
        repo = Path(args.pdfrs_repo)
        args.corpus = [str(repo / "tests/corpus"), str(repo / "tests/corpus/private")]

    files = corpus(args.corpus)
    if not files:
        sys.exit("no PDF files found in " + ", ".join(args.corpus))
    libs = harnesses(args)
    env = environment(args)
    print(f"{len(files)} documents x {len(libs)} libraries ({', '.join(libs)})", file=sys.stderr)

    results = []
    versions = {}
    for f in files:
        did = doc_id(f)
        entry = {"id": did, "size_kb": round(f.stat().st_size / 1024, 1), "libs": {}}
        for lib, cmd in libs.items():
            full = cmd + ["--warmup", str(args.warmup), "--iterations", str(args.iterations),
                          "--budget-ms", str(args.budget_ms)]
            if args.keep_outputs and args.operation == "sign":
                full += ["--out", str(Path(args.keep_outputs) / f"{lib}-{did}.pdf")]
            full.append(str(f))
            code, out, wall_ms, rss_mb, timed_out = run_measured(full, args.timeout_s)
            line = next((l for l in reversed(out.splitlines()) if l.startswith("{")), "")
            try:
                r = json.loads(line) if line else {"error": f"no output (exit {code})"}
            except json.JSONDecodeError:
                r = {"error": f"bad output (exit {code})"}
            if timed_out:
                r = {"error": f"timeout after {args.timeout_s}s"}
            if "version" in r:
                versions[lib] = r.pop("version")
            r.pop("library", None)
            r["wall_ms"] = round(wall_ms, 1)
            # Prefer the harness's own VmHWM: the parent's ru_maxrss also counts
            # the memory the child had before exec (a copy of this driver).
            peak_kb = r.pop("peak_rss_kb", 0)
            r["rss_mb"] = round(peak_kb / 1024 if peak_kb else rss_mb, 1)
            entry["libs"][lib] = r
            status = r.get("error") or f"warm {fmt_ms(r.get('warm_ms'))} ms"
            print(f"  {did} {lib:8} {status}", file=sys.stderr)
        entry["pages"] = next((r["pages"] for r in entry["libs"].values() if "pages" in r), None)
        results.append(entry)
    if "openpdf" in libs:
        versions["openpdf"] = env["openpdf"]
    env["versions"] = versions

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    name = f"{stamp}-{args.operation}.json"
    (out_dir / name).write_text(json.dumps({"environment": env, "documents": results}, indent=2))
    report = render(env, results, list(libs))
    (out_dir / f"latest-{args.operation}.md").write_text(report)
    print(report)
    print(f"written {out_dir / name} and latest-{args.operation}.md", file=sys.stderr)


def render(env, results, libs):
    ok = lambda r: r is not None and "error" not in r
    sign = env.get("operation") == "sign"
    lines = [
        "# Signing benchmark" if sign else "# Text extraction benchmark",
        "",
        f"- Date: {env['date']}",
        f"- CPU: {env['cpu']} — {env['os']}",
        f"- pdfrs {env['pdfrs_commit']} ({env['pdfrs_build']})",
    ]
    for lib, v in env.get("versions", {}).items():
        if lib != "pdfrs":
            lines.append(f"- {lib}: {v}")
    work = (
        "parse + incremental signature in memory (RSA-2048, SHA-256, invisible field)"
        if sign
        else "parse + extract all pages"
    )
    last_col = "Added KB median" if sign else "Chars"
    lines += [
        f"- Protocol: {work}; {env['warmup']} warm-up runs, median of up to "
        f"{env['iterations']} timed runs (max {env['budget_ms']} ms per document)",
        "",
        "## Summary",
        "",
        f"| Library | Docs OK | Warm total (ms) | vs pdfrs (geomean) | Cold total (ms) | Peak RSS median / max (MB) | {last_col} |",
        "|---|---|---|---|---|---|---|",
    ]
    sizes = {d["id"]: d["size_kb"] for d in results}
    for lib in libs:
        rs = [d["libs"].get(lib) for d in results]
        good = [r for r in rs if ok(r)]
        ratios = []
        for d in results:
            r, base = d["libs"].get(lib), d["libs"].get("pdfrs")
            if ok(r) and ok(base) and base["warm_ms"] > 0:
                ratios.append(r["warm_ms"] / base["warm_ms"])
        geo = math.exp(sum(map(math.log, ratios)) / len(ratios)) if ratios else None
        rss = sorted(r["rss_mb"] for r in good)
        if sign:
            added = sorted(
                r["output_bytes"] / 1024 - sizes[d["id"]]
                for d in results
                if ok(r := d["libs"].get(lib)) and "output_bytes" in r
            )
            last = f"{added[len(added) // 2]:.1f}" if added else "—"
        else:
            last = str(sum(r.get("chars", 0) for r in good))
        lines.append(
            f"| {lib} | {len(good)}/{len(rs)} | {fmt_ms(sum(r['warm_ms'] for r in good))} | "
            f"{'—' if geo is None else f'{geo:.2f}×'} | {fmt_ms(sum(r['cold_ms'] for r in good))} | "
            f"{(f'{rss[len(rss) // 2]:.0f} / {rss[-1]:.0f}') if rss else '—'} | {last} |"
        )
    notes = [
        "",
        "- `vs pdfrs`: geometric mean of per-document warm-time ratios (>1× = slower than pdfrs).",
        "- `Cold`: first iteration in a fresh process (lazy initialisation, class loading, JIT), "
        "excluding runtime startup (JVM boot, Python imports).",
        "- `Peak RSS` includes the runtime (JVM heap, Python interpreter).",
    ]
    if sign:
        notes += [
            "- `Added KB`: size of the appended revision, mostly the reserved signature space "
            "(pdfrs reserves an estimate from the certificate chain; OpenPDF 8 KB; pyHanko its default).",
            "- Formats: pdfrs and pyHanko produce PAdES (`ETSI.CAdES.detached`); OpenPDF has no PAdES "
            "mode and produces `adbe.pkcs7.detached` (SHA-256). The cryptographic work is equivalent.",
        ]
    else:
        notes.append(
            "- `Chars`: non-whitespace characters extracted. MuPDF also extracts form-field and annotation "
            "text, which pdfrs deliberately ignores (page content only)."
        )
    lines += notes + [
        "",
        "## Per document (warm ms / peak RSS MB)",
        "",
        "| Document | Pages | KB | " + " | ".join(libs) + " |",
        "|---|---|---|" + "---|" * len(libs),
    ]
    for d in results:
        cells = []
        for lib in libs:
            r = d["libs"].get(lib)
            if not ok(r):
                cells.append("error" if r else "—")
            else:
                errs = f" ({r['page_errors']} page err)" if r.get("page_errors") else ""
                cells.append(f"{fmt_ms(r['warm_ms'])} / {r['rss_mb']:.0f}{errs}")
        lines.append(f"| {d['id']} | {d['pages'] or '?'} | {d['size_kb']} | " + " | ".join(cells) + " |")
    errors = [(d["id"], lib, r["error"]) for d in results for lib, r in d["libs"].items() if not ok(r)]
    if errors:
        lines += ["", "## Errors", ""] + [f"- {i} / {lib}: {e}" for i, lib, e in errors]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    main()
