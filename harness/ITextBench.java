// Benchmark harness for iText Core, used by run.py.
//
// Same protocol as the other harnesses: read the file once, then each
// iteration parses it and extracts the text of every page through the public
// API (PdfDocument + PdfTextExtractor, iText's default location-based
// strategy). Prints one JSON line.
//
//   java -cp itext/lib/*:itext/classes ITextBench [--warmup 2] [--iterations 10] [--budget-ms 5000] file.pdf

import java.io.ByteArrayInputStream;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;

import com.itextpdf.kernel.pdf.PdfDocument;
import com.itextpdf.kernel.pdf.PdfReader;
import com.itextpdf.kernel.pdf.canvas.parser.PdfTextExtractor;

public class ITextBench {

    static long sink;

    /** Returns {pages, nonWhitespaceChars, pageErrors}. */
    static long[] run(byte[] data) throws Exception {
        try (PdfDocument doc = new PdfDocument(new PdfReader(new ByteArrayInputStream(data)))) {
            int pages = doc.getNumberOfPages();
            long chars = 0;
            long errors = 0;
            for (int p = 1; p <= pages; p++) {
                try {
                    String text = PdfTextExtractor.getTextFromPage(doc.getPage(p));
                    for (int i = 0; i < text.length(); ) {
                        int cp = text.codePointAt(i);
                        if (!Character.isWhitespace(cp)) {
                            chars++;
                        }
                        i += Character.charCount(cp);
                    }
                } catch (Exception e) {
                    errors++;
                }
            }
            return new long[] {pages, chars, errors};
        }
    }

    /** Peak resident memory in KiB (VmHWM, Linux only), measured after exec. */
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

    static String escape(String s) {
        StringBuilder b = new StringBuilder();
        for (char c : String.valueOf(s).toCharArray()) {
            if (c == '"' || c == '\\') {
                b.append('\\').append(c);
            } else if (c < 0x20) {
                b.append(String.format("\\u%04x", (int) c));
            } else {
                b.append(c);
            }
        }
        return b.toString();
    }

    public static void main(String[] args) throws Exception {
        int warmup = 2;
        int iterations = 10;
        long budgetMs = 5000;
        String file = null;
        for (int i = 0; i < args.length; i++) {
            switch (args[i]) {
                case "--warmup" -> warmup = Integer.parseInt(args[++i]);
                case "--iterations" -> iterations = Math.max(1, Integer.parseInt(args[++i]));
                case "--budget-ms" -> budgetMs = Long.parseLong(args[++i]);
                default -> file = args[i];
            }
        }
        byte[] data = Files.readAllBytes(Path.of(file));

        long[] outcome;
        long start = System.nanoTime();
        try {
            outcome = run(data);
        } catch (Throwable e) {
            System.out.println("{\"error\": \"" + escape(e.toString()) + "\"}");
            System.exit(1);
            return;
        }
        double coldMs = (System.nanoTime() - start) / 1e6;
        for (int i = 1; i < warmup; i++) {
            sink += run(data)[1];
        }
        List<Double> times = new ArrayList<>();
        long budgetStart = System.nanoTime();
        while (times.size() < iterations) {
            long t = System.nanoTime();
            sink += run(data)[1];
            times.add((System.nanoTime() - t) / 1e6);
            if ((System.nanoTime() - budgetStart) / 1_000_000 > budgetMs) {
                break;
            }
        }
        Collections.sort(times);
        double warmMs = times.get(times.size() / 2);
        System.out.printf(java.util.Locale.ROOT,
            "{\"library\": \"itext\", \"pages\": %d, \"chars\": %d, \"page_errors\": %d, \"cold_ms\": %.3f, \"warm_ms\": %.3f, \"iterations\": %d, \"peak_rss_kb\": %d}%n",
            outcome[0], outcome[1], outcome[2], coldMs, warmMs, times.size(), peakRssKb());
    }
}
