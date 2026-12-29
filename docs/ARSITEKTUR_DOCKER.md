# Arsitektur Docker Papibros Backend

Dokumen ini menjelaskan stack Docker lokal untuk backend FastAPI Papibros (`devops-lab`): image, Compose, database, backup/restore, dan alur CI. Frontend tetap berjalan di luar stack (Vite lokal atau Vercel).

## Diagram

```mermaid
flowchart LR
  F["Frontend Vite / Vercel"] -->|"HTTP + WS, CORS_ORIGINS"| A["api: papibros-api<br/>FastAPI + Uvicorn :8000"]
  A -->|"postgresql+psycopg :5432"| D["db: postgres:16.10-alpine3.22"]
  D --> V[("volume pgdata")]
  B["scripts/backup.sh"] -->|"pg_dump --format=custom"| D
  R["scripts/restore.sh"] -->|"pg_restore --clean"| D
  CI["GitHub Actions"] -->|"build + smoke + uji backup/restore"| A
```

Alur data singkat:

1. Frontend memanggil API di `http://127.0.0.1:8000` (hanya terikat ke loopback host).
2. Container `api` terhubung ke `db` lewat network internal Compose memakai `DATABASE_URL=postgresql+psycopg://...@db:5432/...`.
3. `db` menyimpan data di named volume `pgdata`; port `5432` tidak dibuka ke host.
4. `api` dan `db` sama-sama punya healthcheck. `api` baru jalan setelah `db` sehat (`depends_on: condition: service_healthy`).

## Komponen

| Komponen | File | Peran |
|---|---|---|
| Image backend | `backend/Dockerfile` | Multi-stage: stage `build` memasang dependensi ke `/opt/venv`, stage `runtime` hanya membawa venv + `app/`, jalan sebagai UID/GID `1001`. |
| Build context | `backend/.dockerignore` | Mengecualikan `.env*`, `.venv`, test, cache, database lokal, dan file rahasia dari context. |
| Stack lokal | `compose.yaml` | Service `api` (build `./backend`, port loopback) + `db` (PostgreSQL 16.10 Alpine) + volume `pgdata`. |
| Env Compose | `.env.example` | Contoh override untuk `DB_*`, `JWT_SECRET`, `API_PORT`, `IMAGE_TAG`, `CORS_ORIGINS`. Salin ke `.env` (di-ignore Git). |
| Backup | `scripts/backup.sh` | `pg_dump` format custom + validasi arsip + checksum SHA-256 + retensi otomatis. |
| Restore | `scripts/restore.sh` | Verifikasi checksum, validasi arsip, `pg_restore --clean --if-exists --single-transaction`, lalu restart `api`. |
| CI | `.github/workflows/ci.yml` | Job `lint`, `backend`, `frontend`, dan `docker` (build image, jalankan stack, smoke test, uji backup/restore). |

### Pilihan teknis

- **PostgreSQL, bukan MySQL**: production Papibros memakai Supabase Postgres, dan `requirements.txt` sudah membawa `psycopg[binary]`. Satu dialek database untuk lokal dan produksi mengurangi beda perilaku.
- **Kenapa bukan `code-smk`**: `code-smk` adalah kumpulan project PHP + MySQL terpisah tanpa satu entrypoint backend tunggal. Backend Papibros sudah punya test suite, healthcheck, dan CI sehingga cocok dijadikan lab Docker/Compose/CI.
- **Port**: API dipublikasikan di `127.0.0.1:${API_PORT:-8000}`. Database tidak dipublikasikan; akses admin lewat `docker compose exec`.
- **Hardening container `api`**: user non-root `1001:1001`, `read_only: true`, `/tmp` sebagai tmpfs, `cap_drop: [ALL]`, `no-new-privileges:true`, base image dipin ke `python:3.12.8-slim-bookworm`.
- **Rahasia**: tidak ada secret produksi di repo. Nilai fallback di `compose.yaml` hanya untuk lokal dan diberi label `dev-only`; produksi wajib menyetel `.env`/secret manager.

## Menjalankan lokal

Prasyarat: Docker Engine/Desktop dengan Compose v2 (`docker compose version`). Di Windows, Docker Desktop membutuhkan WSL2 dan hak admin saat instalasi.

```powershell
# Dari root repo
Copy-Item .env.example .env
# Edit .env: ganti DB_PASSWORD dan JWT_SECRET (minimal 32 karakter)

docker compose up -d --build --wait
Invoke-RestMethod http://127.0.0.1:8000/health
# {"status":"ok","db":"ok"}
```

Linux/macOS/Git Bash: gunakan `cp .env.example .env` dan `curl -fsS http://127.0.0.1:8000/health`.

- Swagger: <http://127.0.0.1:8000/docs>
- Login demo hasil seed: `demo` / `demo1234`
- Log: `docker compose logs -f api db`
- Status: `docker compose ps`
- Masuk ke psql: `docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'`
- Stop tanpa menghapus data: `docker compose down`

> **Hati-hati:** `docker compose down -v` (atau `down --volumes`) menghapus volume `pgdata` beserta seluruh data database. Jangan jalankan tanpa backup dan konfirmasi eksplisit.

## Backup & restore

Script memakai `docker compose exec`, jadi kredensial database tidak perlu disalin ke host. Jalankan dari root repo dengan Bash (Linux, macOS, WSL, atau Git Bash di Windows).

```bash
# Backup → backups/papibros-YYYYMMDDTHHMMSSZ.dump + .sha256
bash scripts/backup.sh

# Restore interaktif (ketik RESTORE untuk konfirmasi)
bash scripts/restore.sh backups/papibros-YYYYMMDDTHHMMSSZ.dump

# Restore non-interaktif (CI/otomasi)
bash scripts/restore.sh backups/papibros-YYYYMMDDTHHMMSSZ.dump --yes
```

| Variabel | Default | Keterangan |
|---|---|---|
| `BACKUP_DIR` | `<root>/backups` | Folder output backup (sudah di-ignore Git). |
| `BACKUP_RETENTION_DAYS` | `7` | Backup lebih tua dari N hari dihapus otomatis; `0` = tanpa hapus otomatis. |

Cara kerja:

1. `backup.sh` menjalankan `pg_dump --format=custom --no-owner --no-privileges` di container `db`, menulis ke file `.partial`, memvalidasi dengan `pg_restore --list`, baru memindahkan ke nama final dan membuat checksum.
2. `restore.sh` memeriksa checksum (jika `.sha256` ada), memvalidasi arsip, lalu menjalankan `pg_restore --clean --if-exists --single-transaction --exit-on-error` ke database aktif. Setelah itu `api` di-restart agar connection pool bersih.
3. Restore bersifat **menimpa**: objek di database yang tidak ada di arsip backup akan hilang. Ambil backup baru sebelum restore bila ragu.

## CI/CD (GitHub Actions)

Workflow: `.github/workflows/ci.yml`, trigger `push`/`pull_request` ke `main` dan `workflow_dispatch`.

| Job | Isi |
|---|---|
| `lint` | `ruff check .` (backend) dan `shellcheck` untuk `scripts/*.sh`. |
| `backend` | pytest 40 test + smoke test `uvicorn` dengan SQLite + `/health`. |
| `frontend` | `npm ci` + `npm run build`. |
| `docker` | Build image `papibros-api:ci`, `docker compose config`, `docker compose up -d --wait` (Postgres asli), smoke `/health` + login demo, lalu uji `backup.sh` → daftar user → `restore.sh` → user penanda hilang. Job ini butuh `lint` dan `backend` hijau. |

Validasi statis yang bisa dijalankan tanpa Docker: `ruff check .`, `pytest`, `shellcheck scripts/*.sh`, `docker compose config --quiet`, `hadolint backend/Dockerfile`, `actionlint .github/workflows/ci.yml`.

## Runbook singkat

| Gejala | Cek |
|---|---|
| `api` tidak sehat / restart | `docker compose ps`, `docker compose logs api db`; pastikan `JWT_SECRET` ≥ 32 karakter dan `db` healthy. |
| `/health` → `503 {"status":"degraded","db":"error"}` | Database belum siap, kredensial salah, atau volume rusak; cek log `db`. |
| Port 8000 dipakai aplikasi lain | Set `API_PORT=8001` di `.env`, lalu `docker compose up -d`. |
| Perlu rollback kode | Checkout commit sebelumnya, `docker compose up -d --build --wait`; atau `git revert` commit terkait. |
| Perlu rollback data | Ambil backup terbaru, lalu jalankan `scripts/restore.sh` dengan arsip yang benar. |

## Lanjutan

Setelah stack ini hijau di CI dan sudah pernah dijalankan lokal, langkah berikutnya yang masuk akal adalah manifest Kubernetes (Deployment/Service untuk `api`, StatefulSet/Service atau database terkelola untuk Postgres, Secret, dan probe `/health`) di folder terpisah.
