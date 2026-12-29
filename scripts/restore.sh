#!/usr/bin/env bash
# Restore backup PostgreSQL Papibros ke service db (menimpa tabel yang ada).
set -Eeuo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BACKUP_FILE=""
ASSUME_YES=0

usage() {
  cat <<'EOF'
Pemakaian: bash scripts/restore.sh <file-backup.dump> [--yes]

Menimpa database PostgreSQL di service `db` dengan isi file backup.
  --yes, -y   lewati konfirmasi interaktif (wajib untuk CI/otomasi)
  --help, -h  tampilkan bantuan ini
EOF
}

for arg in "$@"; do
  case "$arg" in
    --yes|-y) ASSUME_YES=1 ;;
    --help|-h) usage; exit 0 ;;
    -*) echo "Error: opsi tidak dikenal: $arg" >&2; usage >&2; exit 2 ;;
    *)
      if [ -n "$BACKUP_FILE" ]; then
        echo "Error: hanya satu file backup yang boleh diberikan." >&2
        exit 2
      fi
      BACKUP_FILE="$arg"
      ;;
  esac
done

if [ -z "$BACKUP_FILE" ]; then
  usage >&2
  exit 2
fi

if [ ! -f "$BACKUP_FILE" ]; then
  echo "Error: file backup tidak ditemukan: $BACKUP_FILE" >&2
  exit 1
fi

if ! command -v docker >/dev/null 2>&1; then
  echo "Error: Docker CLI tidak ditemukan." >&2
  exit 1
fi

BACKUP_DIR="$(cd "$(dirname "$BACKUP_FILE")" && pwd)"
BACKUP_BASE="$(basename "$BACKUP_FILE")"
BACKUP_FILE="$BACKUP_DIR/$BACKUP_BASE"
CHECKSUM_FILE="$BACKUP_FILE.sha256"

cd "$ROOT_DIR"

if ! docker compose ps --status running --services 2>/dev/null | tr -d '\r' | grep -qx 'db'; then
  echo "Error: service db belum berjalan. Jalankan 'docker compose up -d --wait' dulu." >&2
  exit 1
fi

if [ -f "$CHECKSUM_FILE" ]; then
  echo "Memeriksa checksum..."
  if command -v sha256sum >/dev/null 2>&1; then
    (cd "$BACKUP_DIR" && sha256sum -c "$BACKUP_BASE.sha256" > /dev/null)
  elif command -v shasum >/dev/null 2>&1; then
    (cd "$BACKUP_DIR" && shasum -a 256 -c "$BACKUP_BASE.sha256" > /dev/null)
  else
    echo "Peringatan: sha256sum/shasum tidak tersedia; verifikasi checksum dilewati." >&2
  fi
else
  echo "Peringatan: file checksum tidak ada; verifikasi checksum dilewati." >&2
fi

echo "Memvalidasi arsip backup..."
docker compose exec -T db pg_restore --list < "$BACKUP_FILE" > /dev/null

if [ "$ASSUME_YES" -ne 1 ]; then
  if [ ! -t 0 ]; then
    echo "Error: restore non-interaktif butuh opsi --yes." >&2
    exit 2
  fi
  printf 'Restore %s ke database service db? Semua tabel akan ditimpa. Ketik RESTORE: ' "$BACKUP_BASE"
  read -r confirmation
  if [ "$confirmation" != "RESTORE" ]; then
    echo "Restore dibatalkan."
    exit 1
  fi
fi

echo "Me-restore database (single transaction, --clean --if-exists)..."
docker compose exec -T db sh -c \
  'pg_restore -U "$POSTGRES_USER" -d "$POSTGRES_DB" --clean --if-exists --no-owner --no-privileges --single-transaction --exit-on-error' \
  < "$BACKUP_FILE"

if docker compose ps --status running --services 2>/dev/null | tr -d '\r' | grep -qx 'api'; then
  echo "Me-restart api untuk membersihkan connection pool..."
  docker compose restart api > /dev/null
  docker compose up -d --wait api > /dev/null
fi

echo "Restore selesai."
