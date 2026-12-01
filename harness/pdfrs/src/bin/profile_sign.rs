//! Stage-by-stage timing of a pdfrs signature (diagnostic, not part of the
//! comparison): parse, prepare (new revision + placeholder), CMS signing
//! (digest + signed attributes + key operation), embed, and the raw key
//! operation alone.
//!
//! ```sh
//! profile_sign --key key.pem --cert cert.pem [--iterations 50] file.pdf...
//! ```

use std::hint::black_box;
use std::time::Instant;

use pdfrs::Document;
use pdfrs::sign::SignOptions;
use pdfrs::sign::pades::{Certificate, CmsSigner, DigestAlgorithm, PrivateKey, RawSigner};
use pdfrs::sign::{Signer, prepare};

fn median(mut v: Vec<f64>) -> f64 {
    v.sort_by(f64::total_cmp);
    v[v.len() / 2]
}

fn time<T>(n: usize, mut f: impl FnMut() -> T) -> f64 {
    let mut times = Vec::with_capacity(n);
    for _ in 0..n {
        let t = Instant::now();
        black_box(f());
        times.push(t.elapsed().as_secs_f64() * 1e6);
    }
    median(times)
}

fn main() {
    let mut args = std::env::args().skip(1);
    let (mut key, mut cert, mut n, mut files) = (None, None, 50usize, Vec::new());
    while let Some(a) = args.next() {
        match a.as_str() {
            "--key" => key = args.next(),
            "--cert" => cert = args.next(),
            "--iterations" => n = args.next().and_then(|v| v.parse().ok()).unwrap_or(50),
            _ => files.push(a),
        }
    }
    let key_pem = std::fs::read_to_string(key.expect("--key")).unwrap();
    let cert_pem = std::fs::read_to_string(cert.expect("--cert")).unwrap();
    let raw_key = PrivateKey::from_pkcs8_pem(&key_pem).unwrap();
    let signer = CmsSigner::new(PrivateKey::from_pkcs8_pem(&key_pem).unwrap(), Certificate::from_pem(&cert_pem).unwrap()).unwrap();
    let options = SignOptions::default()
        .with_field_name("BenchSig")
        .with_sub_filter(signer.sub_filter())
        .with_reserved_size(signer.estimated_size()); // What pades::sign reserves.

    println!("key: {:?}; all times are medians in microseconds", raw_key.algorithm());
    println!("{:>9} {:>8} {:>9} {:>9} {:>9} {:>8} {:>9} {:>9}", "file KB", "parse", "prepare", "cms+key", "raw key", "embed", "sum", "full sign");
    for file in files {
        let data = std::fs::read(&file).unwrap();
        let doc = Document::parse(&data).unwrap();
        let prepared = prepare(&doc, &options).unwrap();
        let signature = signer.sign(&prepared.signed_data()).unwrap();

        let parse = time(n, || Document::parse(&data).unwrap());
        let prep = time(n, || prepare(&doc, &options).unwrap());
        let cms = time(n, || signer.sign(&prepared.signed_data()).unwrap());
        let raw = time(n, || raw_key.sign_raw(b"0123456789abcdef0123456789abcdef", DigestAlgorithm::Sha256).unwrap());
        // embed consumes the prepared document: time it including a clone, minus the clone.
        let clone = time(n, || prepared.clone());
        let embed = (time(n, || prepared.clone().embed(&signature).unwrap()) - clone).max(0.0);
        let full = time(n, || {
            let doc = Document::parse(&data).unwrap();
            pdfrs::sign::pades::sign(&doc, &SignOptions::default().with_field_name("BenchSig"), &signer).unwrap()
        });
        println!(
            "{:>9.1} {parse:>8.0} {prep:>9.0} {cms:>9.0} {raw:>9.0} {embed:>8.0} {:>9.0} {full:>9.0}",
            data.len() as f64 / 1024.0,
            parse + prep + cms + embed
        );
    }
}
