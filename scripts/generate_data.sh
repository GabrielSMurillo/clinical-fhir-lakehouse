#!/usr/bin/env bash
# Regenerate the synthetic FHIR R4 cohort. Needs Java 17+ and the Synthea v4.0.0 jar.
# Usage: scripts/generate_data.sh [output_dir]   (default: data/fhir)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
OUT="${1:-$ROOT/data/fhir}"
mkdir -p "$OUT"
OUT="$(cd "$OUT" && pwd)"
JAR="${SYNTHEA_JAR:-$ROOT/.tools/synthea-4.0.0.jar}"
JAVA="${JAVA_BIN:-java}"
SHA=ed43c20ad40ba5c3bc724503a5af032715fe3c491620b766148e7c2361e6ecc1
URL=https://github.com/synthetichealth/synthea/releases/download/v4.0.0/synthea-with-dependencies.jar

if [ ! -f "$JAR" ]; then
  mkdir -p "$(dirname "$JAR")"
  curl -sSfL -o "$JAR" "$URL"
fi
echo "$SHA  $JAR" | shasum -a 256 -c - >/dev/null

WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT
cd "$WORK"
"$JAVA" -Duser.timezone=UTC -Duser.language=en -Duser.country=US -jar "$JAR" \
  -s 20261222 -cs 20261222 -r 20260101 -e 20260101 -p 100 \
  --exporter.baseDirectory="$WORK/out/" \
  --exporter.years_of_history=5 \
  --exporter.fhir.bulk_data=true \
  --exporter.fhir.included_resources=Patient,Encounter,Condition,MedicationRequest,Medication,Observation \
  --exporter.hospital.fhir.export=false \
  --exporter.practitioner.fhir.export=false \
  Massachusetts > synthea.log 2>&1 || { tail -30 synthea.log; exit 1; }
python3 "$ROOT/scripts/pack_fhir.py" "$WORK/out/fhir" "$OUT"
