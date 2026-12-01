//! Signing benchmark harness for pdfrs, used by `run.py`.
//!
//! Each iteration parses the document and signs it incrementally in memory
//! (PAdES baseline, RSA or ECDSA key, SHA-256, invisible field). Prints one JSON line
//! like the extraction harness.
//!
//! ```sh
//! bench_sign --key key.pem --cert cert.pem [--warmup 2] [--iterations 10] [--budget-ms 5000] [--out signed.pdf] file.pdf
//! ```

use std::hint::black_box;
use std::time::Instant;

use pdfrs::Document;
use pdfrs::sign::SignOptions;
use pdfrs::sign::pades::{Certificate, CmsSigner, PrivateKey};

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

fn fail(msg: impl std::fmt::Display) -> ! {
    println!("{{\"error\": {:?}}}", msg.to_string());
    std::process::exit(1);
}

fn main() {
    let mut args = std::env::args().skip(1);
    let (mut warmup, mut iterations, mut budget_ms) = (2usize, 10usize, 5000u128);
    let (mut key, mut cert, mut out, mut file) = (None, None, None, None);
    while let Some(a) = args.next() {
        match a.as_str() {
            "--warmup" => warmup = args.next().and_then(|v| v.parse().ok()).unwrap_or(2),
            "--iterations" => iterations = args.next().and_then(|v| v.parse().ok()).unwrap_or(10).max(1),
            "--budget-ms" => budget_ms = args.next().and_then(|v| v.parse().ok()).unwrap_or(5000),
            "--key" => key = args.next(),
            "--cert" => cert = args.next(),
            "--out" => out = args.next(),
            _ => file = Some(a),
        }
    }
    let (Some(key), Some(cert), Some(file)) = (key, cert, file) else {
        fail("usage: bench_sign --key key.pem --cert cert.pem [--out out.pdf] file.pdf");
    };
    let key_pem = std::fs::read_to_string(&key).unwrap_or_else(|e| fail(e));
    let cert_pem = std::fs::read_to_string(&cert).unwrap_or_else(|e| fail(e));
    let data = std::fs::read(&file).unwrap_or_else(|e| fail(e));
    let options = SignOptions::default()
        .with_field_name("BenchSig")
        .with_reason("Benchmark");

    // Key loading is setup, not part of the timed work (as in the other harnesses).
    let key = PrivateKey::from_pkcs8_pem(&key_pem).unwrap_or_else(|e| fail(e));
    let chain = Certificate::from_pem(&cert_pem).unwrap_or_else(|e| fail(e));
    let signer = CmsSigner::new(key, chain).unwrap_or_else(|e| fail(e));
    let run = || -> pdfrs::Result<Vec<u8>> {
        let doc = Document::parse(&data)?;
        pdfrs::sign::pades::sign(&doc, &options, &signer)
    };

    let start = Instant::now();
    let first = run().unwrap_or_else(|e| fail(e));
    let cold_ms = start.elapsed().as_secs_f64() * 1000.0;
    if let Some(out) = out {
        std::fs::write(out, &first).unwrap_or_else(|e| fail(e));
    }
    let output_bytes = first.len();
    drop(first);
    for _ in 1..warmup {
        let _ = black_box(run());
    }
    let mut times = Vec::with_capacity(iterations);
    let budget = Instant::now();
    while times.len() < iterations {
        let t = Instant::now();
        let _ = black_box(run());
        times.push(t.elapsed().as_secs_f64() * 1000.0);
        if budget.elapsed().as_millis() > budget_ms {
            break;
        }
    }
    times.sort_by(f64::total_cmp);
    println!(
        "{{\"library\": \"pdfrs\", \"version\": \"{}\", \"output_bytes\": {output_bytes}, \"cold_ms\": {cold_ms:.3}, \"warm_ms\": {:.3}, \"iterations\": {}, \"peak_rss_kb\": {}}}",
        env!("CARGO_PKG_VERSION"),
        times[times.len() / 2],
        times.len(),
        peak_rss_kb()
    );
}
