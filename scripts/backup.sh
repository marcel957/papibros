#!/usr/bin/env bash
# Backup PostgreSQL Papibros dari container compose ke file .dump (format custom).
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_DIR="${BACKUP_DIR:-$ROOT_DIR/backups}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-7}"

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: Docker CLI tidak ditemukan." >&2
  exit 1
fi

if ! [[ "$RETENTION_DAYS" =~ ^[0-9]+$ ]]; then
  echo "Error: BACKUP_RETENTION_DAYS harus berupa angka >= 0 (0 = tanpa hapus otomatis)." >&2
  exit 2
fi

umask 077
mkdir -p "$BACKUP_DIR"
cd "$ROOT_DIR"

if ! docker compose ps --status running --services 2>/dev/null | tr -d '\r' | grep -qx 'db'; then
  echo "Error: service db belum berjalan. Jalankan 'docker compose up -d --wait' dulu." >&2
  exit 1
fi

TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
FINAL_FILE="$BACKUP_DIR/papibros-$TIMESTAMP.dump"
TMP_FILE="$FINAL_FILE.partial"
CHECKSUM_FILE="$FINAL_FILE.sha256"

cleanup() {
  rm -f "$TMP_FILE"
}
trap cleanup EXIT

echo "Membuat backup PostgreSQL dari service db..."
docker compose exec -T db sh -c \
  'pg_dump -U "$POSTGRES_USER" -d "$POSTGRES_DB" --format=custom --no-owner --no-privileges' \
  > "$TMP_FILE"

if [ ! -s "$TMP_FILE" ]; then
  echo "Error: file backup kosong; backup dibatalkan." >&2
  exit 1
fi

echo "Memvalidasi arsip backup..."
docker compose exec -T db pg_restore --list < "$TMP_FILE" > /dev/null

mv "$TMP_FILE" "$FINAL_FILE"
trap - EXIT

if command -v sha256sum >/dev/null 2>&1; then
  (cd "$BACKUP_DIR" && sha256sum "$(basename "$FINAL_FILE")" > "$(basename "$CHECKSUM_FILE")")
elif command -v shasum >/dev/null 2>&1; then
  (cd "$BACKUP_DIR" && shasum -a 256 "$(basename "$FINAL_FILE")" > "$(basename "$CHECKSUM_FILE")")
else
  echo "Peringatan: sha256sum/shasum tidak tersedia; checksum tidak dibuat." >&2
fi

if [ "$RETENTION_DAYS" -gt 0 ]; then
  find "$BACKUP_DIR" -maxdepth 1 -type f \
    \( -name 'papibros-*.dump' -o -name 'papibros-*.dump.sha256' \) \
    -mtime +"$RETENTION_DAYS" -delete
fi

SIZE="$(wc -c < "$FINAL_FILE" | tr -d ' ')"
echo "Backup selesai: $FINAL_FILE ($SIZE byte)"
if [ -f "$CHECKSUM_FILE" ]; then
  echo "Checksum: $CHECKSUM_FILE"
fi
