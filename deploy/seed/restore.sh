#!/bin/bash
# Seed the Prometheus volume with captured load-test data.
# Run once on the droplet BEFORE the first `docker compose up`.
# Safe to re-run: overwrites existing data in the volume.
#
# Usage: bash deploy/seed/restore.sh
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TARBALL="${SCRIPT_DIR}/prometheus-data.tar"
VOLUME="prom_data"   # matches the explicit volume name in docker-compose.yml

if [ ! -f "$TARBALL" ]; then
    echo "SKIP: $TARBALL not found."
    echo "      Capture it from RunPod after the storm:"
    echo "        docker compose stop prometheus"
    echo "        docker run --rm -v prom_data:/src -v \$(pwd):/out busybox tar czf /out/prometheus-data.tar -C /src ."
    echo "      Place it in deploy/seed/ then re-run this script."
    exit 0
fi

echo "Creating volume '$VOLUME' (no-op if it already exists)..."
docker volume create "$VOLUME" 2>/dev/null || true

echo "Seeding from $TARBALL..."
docker run --rm \
    -v "${VOLUME}:/prometheus" \
    -v "${TARBALL}:/seed.tar:ro" \
    busybox sh -c "rm -rf /prometheus/* /prometheus/..?* /prometheus/.[!.]* 2>/dev/null; tar xzf /seed.tar -C /prometheus"

echo "Done. Prometheus data seeded into volume '$VOLUME'."
