# Changelog

Semua perubahan penting pada proyek ini dicatat di file ini. Format mengikuti [Keep a Changelog](https://keepachangelog.com/id-ID/1.1.0/) dan versi mengikuti [Semantic Versioning](https://semver.org/lang/id/).

## [Unreleased]

### Added

- Docker: `backend/Dockerfile` multi-stage (Python 3.12.8 slim, virtualenv terpisah, user non-root `1001:1001`, healthcheck `/health`), `backend/.dockerignore`, `compose.yaml` (service `api` + PostgreSQL 16.10, healthcheck, volume `pgdata`, port API loopback), dan `.env.example` root.
- Script operasi: `scripts/backup.sh` (`pg_dump` format custom, validasi arsip, checksum SHA-256, retensi 7 hari) dan `scripts/restore.sh` (verifikasi checksum, `pg_restore --clean --single-transaction`, konfirmasi interaktif / `--yes`, restart `api`).
- `docs/ARSITEKTUR_DOCKER.md`: diagram arsitektur, komponen, cara menjalankan, backup/restore, CI, dan runbook.
- CI: job `lint` (`ruff` + `shellcheck`) dan job `docker` (build image, `compose up --wait` dengan PostgreSQL, smoke `/health` + login demo, uji backup/restore), plus `ruff==0.8.6` dan `backend/ruff.toml`.

### Changed

- Rapikan import tidak terpakai dan urutan import di backend agar lolos `ruff` (`levels.py`, `models/__init__.py`, `database.py`, `main.py`).
- `.gitignore` mengabaikan folder `/backups/`; `.gitattributes` memaksa `*.sh` memakai LF.

## [0.2.0] - 2026-12-28

### Added

- Test suite backend FastAPI dengan `pytest` (`backend/tests/`): healthcheck, CORS, register/login/Google, proteksi token, levels, runs, leaderboard, rooms, dan WebSocket. Memakai SQLite sementara tanpa menyentuh database lokal.
- `backend/requirements-dev.txt` dan `backend/pytest.ini`.
- Workflow GitHub Actions `.github/workflows/ci.yml`: pytest backend (termasuk smoke test `uvicorn` + `/health`) dan build frontend.
- Template issue (`bug_report.yml`, `feature_request.yml`, `config.yml`) dan pull request template di `.github/`.
- `docs/PANDUAN_JALANKAN.md`: panduan menjalankan backend, frontend, healthcheck, test, CI, dan troubleshooting.
- File ini (`CHANGELOG.md`).

### Changed

- `/health` kini mengembalikan `503` dengan body generik saat database bermasalah; detail exception tidak lagi dikirim ke klien.
- `POST /runs/{run_id}/finish` menghitung skor di server (`coins * 10 + max(0, 60000 - time_ms) // 100`) dan mengabaikan `score` kiriman klien.
- `POST /runs` menandai run aktif sebelumnya sebagai `abandoned` agar hanya ada satu run aktif per pemain.
- Leaderboard mengurutkan skor tertinggi lalu waktu tercepat, dengan filter `status = finished` dan `validated = true`.
- `/auth/login` menyertakan `username` di respons; email dinormalisasi ke huruf kecil.
- Startup memakai lifespan FastAPI; seed level/akun demo dipusatkan di `app/seed.py`.
- `.env.example` default memakai SQLite (`sqlite:///./papibros.db`) supaya bisa jalan tanpa XAMPP.
- README root dan `backend/README.md` diperbarui dengan cara menjalankan, test, dan healthcheck.

### Fixed

- Request tanpa token kini mengembalikan `401` (sebelumnya `403`) dengan header `WWW-Authenticate: Bearer`.
- Token JWT tanpa `exp`/`sub` valid dan akun nonaktif ditolak; WebSocket room menolak akun nonaktif.
- Duplikasi username/email saat race condition ditangani lewat `IntegrityError` (tidak lagi `500`).
- Login Google menolak email yang belum terverifikasi dan akun nonaktif.
- Validasi input auth/run: username 3–50 (`A-Za-z0-9_.-`), password 8–72 byte, email valid, `time_ms`/`coins`/`score` dibatasi.
- Frontend menampilkan pesan error validasi `422` dengan rapi dan menyamakan aturan username/password saat registrasi.

### Removed

- Modul legacy yang tidak terpakai dan rusak (`backend/app/routes/`, `backend/app/utils/`, `backend/app/security.py`) serta skrip manual `backend/test_endpoints.py` yang sudah digantikan test pytest.

### Security

- `JWT_SECRET` wajib minimal 32 karakter.
- Default `CORS_ORIGINS` dibatasi ke origin lokal; wildcard `*` tidak lagi dipakai bersama `allow_credentials=True`.

## [0.1.0] - 2026-11-05

### Added

- Rilis awal Papibros: game platformer Phaser 3 + Vite, room online via MQTT publik, backend FastAPI opsional (auth, levels, runs, leaderboard, rooms), deploy Vercel + Render + Supabase.
