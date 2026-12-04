// Signing benchmark harness for iText Core, used by run.py.
//
// Each iteration parses the document and signs it incrementally in memory
// (append mode, PAdES ETSI.CAdES.detached with SHA-256, RSA or ECDSA key,
// invisible field) through PdfSigner, iText's public signing API. Digest and
// key operation use the default JCA providers, as in the OpenPDF harness; iText
// builds the CMS with BouncyCastle (through its bouncy-castle-adapter).
// The signature space is iText's own estimate (estimatedSize 0).
//
//   java -cp itext/lib/*:itext/classes ITextSignBench --key key.pem --cert cert.pem [--out out.pdf] file.pdf

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.PrivateKey;
import java.security.cert.Certificate;
import java.security.cert.CertificateFactory;
import java.security.spec.PKCS8EncodedKeySpec;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Collections;
import java.util.List;

import com.itextpdf.kernel.geom.Rectangle;
import com.itextpdf.kernel.pdf.PdfReader;
import com.itextpdf.kernel.pdf.StampingProperties;
import com.itextpdf.signatures.IExternalDigest;
import com.itextpdf.signatures.IExternalSignature;
import com.itextpdf.signatures.PdfSigner;
import com.itextpdf.signatures.PrivateKeySignature;
import com.itextpdf.signatures.ProviderDigest;
import com.itextpdf.signatures.SignerProperties;

public class ITextSignBench {

    static IExternalSignature signature;
    static IExternalDigest digest;
    static Certificate[] chain;

    static byte[] sign(byte[] data) throws Exception {
        PdfReader reader = new PdfReader(new ByteArrayInputStream(data));
        ByteArrayOutputStream out = new ByteArrayOutputStream(data.length + 32768);
        PdfSigner signer = new PdfSigner(reader, out, new StampingProperties().useAppendMode());
        signer.setSignerProperties(new SignerProperties()
                .setFieldName("BenchSig")
                .setReason("Benchmark")
                .setPageNumber(1)
                .setPageRect(new Rectangle(0, 0, 0, 0)));
        signer.signDetached(digest, signature, chain, null, null, null, 0, PdfSigner.CryptoStandard.CADES);
        return out.toByteArray();
    }

    static byte[] pem(String text, String label) {
        String body = text.substring(text.indexOf("-----BEGIN " + label + "-----") + label.length() + 16,
                text.indexOf("-----END " + label + "-----"));
        return Base64.getMimeDecoder().decode(body);
    }

    static long peakRssKb() {
        try {
            for (String line : Files.readAllLines(Path.of("/proc/self/status"))) {
                if (line.startsWith("VmHWM:")) {
                    return Long.parseLong(line.replaceAll("[^0-9]", ""));
                }
            }
        } catch (Exception ignored) {
            // Not Linux.
        }
        return 0;
    }

    public static void main(String[] args) throws Exception {
        int warmup = 2;
        int iterations = 10;
        long budgetMs = 5000;
        String keyPath = null, certPath = null, outPath = null, file = null;
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--warmup" -> warmup = Integer.parseInt(args[++i]);
                case "--iterations" -> iterations = Math.max(1, Integer.parseInt(args[++i]));
                case "--budget-ms" -> budgetMs = Long.parseLong(args[++i]);
                case "--key" -> keyPath = args[++i];
                case "--cert" -> certPath = args[++i];
                case "--out" -> outPath = args[++i];
                default -> file = args[i];
            }
        }
        PKCS8EncodedKeySpec spec = new PKCS8EncodedKeySpec(pem(Files.readString(Path.of(keyPath)), "PRIVATE KEY"));
        PrivateKey key;
        try {
            key = KeyFactory.getInstance("RSA").generatePrivate(spec);
        } catch (java.security.spec.InvalidKeySpecException notRsa) {
            key = KeyFactory.getInstance("EC").generatePrivate(spec);
        }
        chain = new Certificate[] {CertificateFactory.getInstance("X.509").generateCertificate(
                new ByteArrayInputStream(pem(Files.readString(Path.of(certPath)), "CERTIFICATE")))};
        signature = new PrivateKeySignature(key, "SHA-256", null);
        digest = new ProviderDigest(null);
        byte[] data = Files.readAllBytes(Path.of(file));

        byte[] first;
        long start = System.nanoTime();
        try {
            first = sign(data);
        } catch (Throwable e) {
            System.out.println("{\"error\": \"" + String.valueOf(e).replace("\\", "\\\\").replace("\"", "'") + "\"}");
            System.exit(1);
            return;
        }
        double coldMs = (System.nanoTime() - start) / 1e6;
        if (outPath != null) {
            Files.write(Path.of(outPath), first);
        }
        for (int i = 1; i < warmup; i++) {
            sign(data);
        }
        List<Double> times = new ArrayList<>();
        long budgetStart = System.nanoTime();
        while (times.size() < iterations) {
            long t = System.nanoTime();
            sign(data);
            times.add((System.nanoTime() - t) / 1e6);
            if ((System.nanoTime() - budgetStart) / 1_000_000 > budgetMs) {
                break;
            }
        }
        Collections.sort(times);
        System.out.printf(java.util.Locale.ROOT,
            "{\"library\": \"itext\", \"output_bytes\": %d, \"cold_ms\": %.3f, \"warm_ms\": %.3f, \"iterations\": %d, \"peak_rss_kb\": %d}%n",
            first.length, coldMs, times.get(times.size() / 2), times.size(), peakRssKb());
    }
}
