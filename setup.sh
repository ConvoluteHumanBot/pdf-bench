#!/bin/bash
# One-time setup of the comparison benchmark (Linux / WSL, no sudo needed).
#
# Installs, under $BENCH_HOME (default ~/pdfrs-bench):
#   - Eclipse Temurin JDK 21           (to build and run OpenPDF)
#   - uv + a Python venv with pypdf and PyMuPDF (MuPDF's official binding)
#   - OpenPDF, built from a git clone of $OPENPDF_REPO: a path or URL; default
#     a checkout next to this repository (../OpenPDF or ../openPDF), else the
#     upstream GitHub repository
#   - iText Core, the latest release on Maven Central (or $ITEXT_VERSION), with
#     its runtime dependencies, under $BENCH_HOME/itext
#
# The OpenPDF working tree is never modified: it is cloned (committed HEAD)
# and built inside $BENCH_HOME.
#
# Usage: ./setup.sh            (re-running is safe; finished steps are skipped)
set -euo pipefail

ROOT="$(cd "$(dirname "$0")" && pwd)"
BENCH_HOME="${BENCH_HOME:-$HOME/pdfrs-bench}"
if [ -z "${OPENPDF_REPO:-}" ]; then
  OPENPDF_REPO="https://github.com/LibrePDF/OpenPDF.git"
  for d in "$ROOT/../OpenPDF" "$ROOT/../openPDF"; do
    [ -d "$d/.git" ] && { OPENPDF_REPO="$(cd "$d" && pwd)"; break; }
  done
fi
mkdir -p "$BENCH_HOME"
cd "$BENCH_HOME"

# --- JDK 21 -------------------------------------------------------------
if [ ! -x jdk/bin/java ]; then
  case "$(uname -m)" in
    x86_64 | amd64) arch=x64 ;;
    aarch64 | arm64) arch=aarch64 ;;
    *) echo "unsupported CPU architecture: $(uname -m)" >&2; exit 1 ;;
  esac
  echo ">> downloading Temurin JDK 21 ($arch)"
  curl -fsSL -o jdk.tar.gz \
    "https://api.adoptium.net/v3/binary/latest/21/ga/linux/$arch/jdk/hotspot/normal/eclipse"
  mkdir -p jdk && tar -xzf jdk.tar.gz -C jdk --strip-components=1 && rm jdk.tar.gz
fi
export JAVA_HOME="$BENCH_HOME/jdk"
export PATH="$JAVA_HOME/bin:$PATH"
java -version 2>&1 | head -1

# --- uv + Python venv ---------------------------------------------------
if [ ! -x uv/uv ]; then
  echo ">> installing uv"
  curl -fsSL https://astral.sh/uv/install.sh | env UV_INSTALL_DIR="$BENCH_HOME/uv" UV_NO_MODIFY_PATH=1 sh >/dev/null
fi
if [ ! -x venv/bin/python ]; then
  echo ">> creating Python venv"
  uv/uv venv -q venv
fi
uv/uv pip install -q --python venv/bin/python --upgrade pypdf pymupdf pyhanko pyhanko-certvalidator
venv/bin/python -c "import pypdf, pymupdf; from importlib.metadata import version; print('pypdf', pypdf.__version__, '| PyMuPDF', pymupdf.VersionBind, '(MuPDF', pymupdf.VersionFitz + ') | pyHanko', version('pyhanko'))"

# --- Signing keys (shared by all signing harnesses) -----------------------
# RSA-2048 (sign-key.pem, the default) and ECDSA P-256 (sign-key-p256.pem),
# each with a self-signed certificate; existing files are kept.
echo ">> signing keys"
venv/bin/python - <<'EOF'
import datetime, os
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, rsa
from cryptography.x509.oid import NameOID
for suffix, make, label in [
    ("", lambda: rsa.generate_private_key(public_exponent=65537, key_size=2048), "RSA-2048"),
    ("-p256", lambda: ec.generate_private_key(ec.SECP256R1()), "ECDSA P-256"),
]:
    if os.path.exists(f"sign-key{suffix}.pem"):
        continue
    print(f"   generating the {label} key and self-signed certificate")
    key = make()
    cn = "pdfrs benchmark signer" + ("" if not suffix else f" ({label})")
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key())
            .serial_number(x509.random_serial_number()).not_valid_before(now - datetime.timedelta(days=1))
            .not_valid_after(now + datetime.timedelta(days=3650))
            .add_extension(x509.KeyUsage(True, True, False, False, False, False, False, False, False), critical=True)
            .sign(key, hashes.SHA256()))
    open(f"sign-key{suffix}.pem", "wb").write(key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
    open(f"sign-cert{suffix}.pem", "wb").write(cert.public_bytes(serialization.Encoding.PEM))
EOF

# --- OpenPDF ------------------------------------------------------------
if [ ! -d openpdf-src/.git ]; then
  echo ">> cloning OpenPDF from $OPENPDF_REPO"
  git clone -q "$OPENPDF_REPO" openpdf-src
else
  git -C openpdf-src fetch -q origin && git -C openpdf-src reset -q --hard origin/HEAD
fi
echo ">> building openpdf-core ($(git -C openpdf-src log -1 --format='%h %s'))"
(cd openpdf-src && sh ./mvnw -q -B -pl openpdf-core -am package \
   -DskipTests -Dcheckstyle.skip -Dmaven.javadoc.skip=true -Dgpg.skip -Djacoco.skip=true)
jar=$(ls openpdf-src/openpdf-core/target/openpdf-*.jar | grep -v -e sources -e javadoc -e tests | head -1)
cp "$jar" openpdf-core.jar
echo "openpdf-core.jar <- $jar"
# BouncyCastle: OpenPDF's optional dependency for signing, at the version its pom uses.
echo ">> fetching OpenPDF's BouncyCastle dependencies"
rm -rf lib && mkdir -p lib
(cd openpdf-src && sh ./mvnw -q -B -pl openpdf-core dependency:copy-dependencies \
   -DincludeGroupIds=org.bouncycastle -DoutputDirectory="$BENCH_HOME/lib")
ls lib

# --- Java harnesses -----------------------------------------------------
mkdir -p classes
javac -d classes -cp "openpdf-core.jar:lib/*" "$ROOT/harness/OpenPdfBench.java" "$ROOT/harness/OpenPdfSignBench.java"
git -C openpdf-src log -1 --format='%h' > openpdf-commit.txt
sed -n 's:.*<version>\(.*\)</version> *<!-- artifact.version -->.*:\1:p' openpdf-src/pom.xml | head -1 > openpdf-version.txt

# --- iText Core -----------------------------------------------------------
# Jars from Maven Central (kernel, sign, iText's BouncyCastle adapter and their
# dependencies), collected with the Maven wrapper of the OpenPDF clone. Kept
# apart from OpenPDF's lib/, which may use another BouncyCastle version.
ITEXT_VERSION="${ITEXT_VERSION:-$(curl -fsSL https://repo1.maven.org/maven2/com/itextpdf/kernel/maven-metadata.xml \
  | sed -n 's:.*<release>\(.*\)</release>.*:\1:p')}"
[ -n "$ITEXT_VERSION" ] || { echo "could not find the latest iText version (set ITEXT_VERSION)" >&2; exit 1; }
if [ "$(cat itext/version.txt 2>/dev/null)" != "$ITEXT_VERSION" ]; then
  echo ">> fetching iText Core $ITEXT_VERSION"
  rm -rf itext && mkdir -p itext
  deps=""
  for a in kernel sign bouncy-castle-adapter; do
    deps="$deps<dependency><groupId>com.itextpdf</groupId><artifactId>$a</artifactId><version>$ITEXT_VERSION</version></dependency>"
  done
  cat > itext/pom.xml <<EOF
<project xmlns="http://maven.apache.org/POM/4.0.0">
  <modelVersion>4.0.0</modelVersion>
  <groupId>local.bench</groupId><artifactId>itext-deps</artifactId><version>1</version><packaging>pom</packaging>
  <dependencies>$deps</dependencies>
</project>
EOF
  sh openpdf-src/mvnw -q -B -f itext/pom.xml dependency:copy-dependencies \
    -DincludeScope=runtime -DoutputDirectory="$BENCH_HOME/itext/lib"
  echo "$ITEXT_VERSION" > itext/version.txt
fi
echo "iText Core $(cat itext/version.txt): $(ls itext/lib | wc -l) jars"
mkdir -p itext/classes
javac -d itext/classes -cp "itext/lib/*" "$ROOT/harness/ITextBench.java" "$ROOT/harness/ITextSignBench.java"

echo ">> setup complete in $BENCH_HOME"
