//! Benchmark harness for pdfrs, used by `run.py`.
//!
//! Protocol (shared by all harnesses in `harness/`): the file is read
//! into memory once; each iteration parses it and extracts the text of every
//! page. Prints one JSON line with the first-iteration time (`cold_ms`), the
//! median of the timed iterations (`warm_ms`), pages, non-whitespace
//! characters extracted and per-page errors.
//!
//! ```sh
//! bench_extract [--warmup 2] [--iterations 10] [--budget-ms 5000] file.pdf
//! ```

use std::hint::black_box;
use std::time::Instant;

use pdfrs::Document;
use pdfrs::text::TextExtractor;

struct Outcome {
    pages: usize,
    chars: usize,
    page_errors: usize,
}

fn run(data: &[u8]) -> Result<Outcome, pdfrs::Error> {
    let doc = Document::parse(data)?;
    let pages = doc.page_count()?;
    let mut extractor = TextExtractor::new(&doc);
    let mut out = Outcome {
        pages,
        chars: 0,
        page_errors: 0,
    };
    for i in 0..pages {
        match extractor.page_text(i) {
            Ok(text) => out.chars += black_box(text).chars().filter(|c| !c.is_whitespace()).count(),
            Err(_) => out.page_errors += 1,
        }
    }
    Ok(out)
}

fn json_escape(s: &str) -> String {
    s.chars()
        .flat_map(|c| match c {
            '"' => vec!['\\', '"'],
            '\\' => vec!['\\', '\\'],
            c if (c as u32) < 0x20 => format!("\\u{:04x}", c as u32).chars().collect(),
            c => vec![c],
        })
        .collect()
}

/// Peak resident memory of this process in KiB (`VmHWM`, Linux only). Unlike
/// the parent's `ru_maxrss`, it does not include memory from before `exec`.
fn peak_rss_kb() -> u64 {
    std::fs::read_to_string("/proc/self/status")
        .ok()
        .and_then(|s| {
            s.lines()
                .find(|l| l.starts_with("VmHWM:"))
                .and_then(|l| l.split_whitespace().nth(1)?.parse().ok())
        })
        .unwrap_or(0)
}

fn main() {
    let mut args = std::env::args().skip(1);
    let (mut warmup, mut iterations, mut budget_ms) = (2usize, 10usize, 5000u128);
    let mut file = None;
    while let Some(a) = args.next() {
        let mut num = || args.next().and_then(|v| v.parse::<u128>().ok()).unwrap_or(0);
        match a.as_str() {
            "--warmup" => warmup = num() as usize,
            "--iterations" => iterations = num().max(1) as usize,
            "--budget-ms" => budget_ms = num(),
            _ => file = Some(a),
        }
    }
    let Some(file) = file else {
        eprintln!("usage: bench_extract [--warmup N] [--iterations N] [--budget-ms N] file.pdf");
        std::process::exit(2);
    };
    let data = match std::fs::read(&file) {
        Ok(d) => d,
        Err(e) => {
            println!("{{\"error\": \"{}\"}}", json_escape(&e.to_string()));
            std::process::exit(1);
        }
    };

    let start = Instant::now();
    let first = run(&data);
    let cold_ms = start.elapsed().as_secs_f64() * 1000.0;
    let outcome = match first {
        Ok(o) => o,
        Err(e) => {
            println!("{{\"error\": \"{}\"}}", json_escape(&e.to_string()));
            std::process::exit(1);
        }
    };
    for _ in 1..warmup {
        let _ = black_box(run(&data));
    }
    let mut times = Vec::with_capacity(iterations);
    let budget = Instant::now();
    while times.len() < iterations {
        let t = Instant::now();
        let _ = black_box(run(&data));
        times.push(t.elapsed().as_secs_f64() * 1000.0);
        if budget.elapsed().as_millis() > budget_ms {
            break;
        }
    }
    times.sort_by(f64::total_cmp);
    let warm_ms = times[times.len() / 2];
    println!(
        "{{\"library\": \"pdfrs\", \"version\": \"{}\", \"pages\": {}, \"chars\": {}, \"page_errors\": {}, \"cold_ms\": {cold_ms:.3}, \"warm_ms\": {warm_ms:.3}, \"iterations\": {}, \"peak_rss_kb\": {}}}",
        env!("CARGO_PKG_VERSION"),
        outcome.pages,
        outcome.chars,
        outcome.page_errors,
        times.len(),
        peak_rss_kb()
    );
}
