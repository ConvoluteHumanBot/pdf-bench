// Signing benchmark harness for OpenPDF, used by run.py.
//
// Each iteration parses the document and signs it incrementally in memory
// (append mode, adbe.pkcs7.detached with SHA-256 through PdfPKCS7, RSA or
// ECDSA key, invisible field), using OpenPDF's public API and BouncyCastle (its
// optional signing dependency). OpenPDF has no PAdES mode.
//
//   java -cp openpdf-core.jar:lib/*:classes OpenPdfSignBench --key key.pem --cert cert.pem [--out out.pdf] file.pdf

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.security.KeyFactory;
import java.security.MessageDigest;
import java.security.PrivateKey;
import java.security.cert.Certificate;
import java.security.cert.CertificateFactory;
import java.security.spec.PKCS8EncodedKeySpec;
import java.util.ArrayList;
import java.util.Base64;
import java.util.Calendar;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

import org.openpdf.text.pdf.PdfDate;
import org.openpdf.text.pdf.PdfDictionary;
import org.openpdf.text.pdf.PdfName;
import org.openpdf.text.pdf.PdfPKCS7;
import org.openpdf.text.pdf.PdfReader;
import org.openpdf.text.pdf.PdfSignature;
import org.openpdf.text.pdf.PdfSignatureAppearance;
import org.openpdf.text.pdf.PdfStamper;
import org.openpdf.text.pdf.PdfString;

public class OpenPdfSignBench {

    static final int RESERVED = 8192;

    static PrivateKey key;
    static Certificate[] chain;

    static byte[] sign(byte[] data) throws Exception {
        PdfReader reader = new PdfReader(data);
        ByteArrayOutputStream out = new ByteArrayOutputStream(data.length + 2 * RESERVED + 4096);
        PdfStamper stamper = PdfStamper.createSignature(reader, out, null, null, true);
        PdfSignatureAppearance sap = stamper.getSignatureAppearance();
        sap.setVisibleSignature(new org.openpdf.text.Rectangle(0, 0, 0, 0), 1, "BenchSig");
        sap.setCrypto(null, chain, null, PdfSignatureAppearance.SELF_SIGNED);
        Calendar cal = Calendar.getInstance();
        sap.setSignDate(cal);
        PdfSignature dic = new PdfSignature(PdfName.ADOBE_PPKLITE, PdfName.ADBE_PKCS7_DETACHED);
        dic.setReason("Benchmark");
        dic.setDate(new PdfDate(cal));
        sap.setCryptoDictionary(dic);
        Map<PdfName, Integer> exclusion = new HashMap<>();
        exclusion.put(PdfName.CONTENTS, RESERVED * 2 + 2);
        sap.preClose(exclusion);

        MessageDigest md = MessageDigest.getInstance("SHA-256");
        try (InputStream range = sap.getRangeStream()) {
            byte[] buf = new byte[65536];
            int n;
            while ((n = range.read(buf)) > 0) {
                md.update(buf, 0, n);
            }
        }
        byte[] hash = md.digest();
        PdfPKCS7 pkcs7 = new PdfPKCS7(key, chain, null, "SHA-256", null, false);
        byte[] attrs = pkcs7.getAuthenticatedAttributeBytes(hash, cal, null);
        pkcs7.update(attrs, 0, attrs.length);
        byte[] encoded = pkcs7.getEncodedPKCS7(hash, cal);
        byte[] contents = new byte[RESERVED];
        System.arraycopy(encoded, 0, contents, 0, encoded.length);
        PdfDictionary update = new PdfDictionary();
        update.put(PdfName.CONTENTS, new PdfString(contents).setHexWriting(true));
        sap.close(update);
        reader.close();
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
        java.security.Security.addProvider(new org.bouncycastle.jce.provider.BouncyCastleProvider());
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
        try {
            key = KeyFactory.getInstance("RSA").generatePrivate(spec);
        } catch (java.security.spec.InvalidKeySpecException notRsa) {
            key = KeyFactory.getInstance("EC").generatePrivate(spec);
        }
        chain = new Certificate[] {CertificateFactory.getInstance("X.509").generateCertificate(
                new ByteArrayInputStream(pem(Files.readString(Path.of(certPath)), "CERTIFICATE")))};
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
            "{\"library\": \"openpdf\", \"output_bytes\": %d, \"cold_ms\": %.3f, \"warm_ms\": %.3f, \"iterations\": %d, \"peak_rss_kb\": %d}%n",
            first.length, coldMs, times.get(times.size() / 2), times.size(), peakRssKb());
    }
}
