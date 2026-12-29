# Papibros Backend

FastAPI + SQLAlchemy. Mendukung **SQLite** (default lokal), **MySQL/XAMPP**, dan **PostgreSQL/Supabase** (produksi).

## Prasyarat

- **Python 3.12** (sama dengan `render.yaml`; dependensi terkunci seperti `psycopg==3.2.3` belum punya wheel untuk Python 3.15).
- Git.
- Node.js 20+ hanya jika ingin menjalankan frontend.

## Jalankan cepat (SQLite, tanpa XAMPP)

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1          # Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt # atau requirements.txt untuk runtime saja
Copy-Item .env.example .env         # Linux/macOS: cp .env.example .env
uvicorn app.main:app --reload --port 8000
```

Buka:

- Health check: <http://127.0.0.1:8000/health> → `{"status":"ok","db":"ok"}`
- Swagger UI: <http://127.0.0.1:8000/docs>

Dengan `.env.example` default (`DATABASE_URL=sqlite:///./papibros.db`), database dibuat otomatis di `backend/papibros.db` saat startup. Tabel dibuat lewat `Base.metadata.create_all`; tiga level (`hutan-01`, `hutan-02`, `hutan-03`) dan akun demo `demo/demo1234` ikut ter-seed.

## Environment

Salin `.env.example` menjadi `.env`, lalu sesuaikan:

| Variabel | Wajib | Keterangan |
|---|---|---|
| `DATABASE_URL` | ya | `sqlite:///./papibros.db`, `mysql+pymysql://...`, atau `postgresql+psycopg://...` |
| `JWT_SECRET` | ya | Minimal 32 karakter. Di produksi pakai nilai acak (Render `generateValue`). |
| `JWT_ALGORITHM` | tidak | Default `HS256`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | tidak | Default `1440` (24 jam), harus > 0. |
| `CORS_ORIGINS` | tidak | Daftar origin dipisah koma. Default lokal `http://localhost:5173,http://127.0.0.1:5173`. |
| `GOOGLE_CLIENT_ID` | tidak | Kosong = login Google mengembalikan `503`. |
| `PUBLIC_HOST` | tidak | Host LAN untuk `/network-info`; kosong = deteksi IP lokal. |

## Database

### SQLite (default)

Tidak perlu langkah tambahan. File DB ada di `backend/papibros.db` dan sudah di-ignore Git.

### MySQL / XAMPP

1. Jalankan Apache + MySQL di XAMPP.
2. Buat database:

```sql
CREATE DATABASE db_papibros CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

3. Set `DATABASE_URL=mysql+pymysql://root@127.0.0.1:3306/db_papibros` di `.env`.

### PostgreSQL / Supabase (produksi)

1. Jalankan `database/schema.sql` di SQL Editor Supabase.
2. Salin connection string **Session pooler**, ubah prefix menjadi `postgresql+psycopg://...`.
3. Isi `DATABASE_URL` di Render; jangan commit nilainya.

## Docker (opsional)

Dari root repo, `compose.yaml` menjalankan `api` (image dari `backend/Dockerfile`) + PostgreSQL 16:

```bash
cp .env.example .env   # ganti DB_PASSWORD dan JWT_SECRET
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8000/health
```

Image memakai multi-stage build, user non-root (`1001:1001`), dan healthcheck `/health`. Backup/restore: `bash scripts/backup.sh` dan `bash scripts/restore.sh backups/<file>.dump`. Detail arsitektur dan runbook ada di [`docs/ARSITEKTUR_DOCKER.md`](../docs/ARSITEKTUR_DOCKER.md).

## Healthcheck

`GET /health` menjalankan `SELECT 1` ke database:

- DB sehat → `200 {"status":"ok","db":"ok"}`
- DB bermasalah → `503 {"status":"degraded","db":"error"}` (detail error tidak dikembalikan ke klien, hanya dicatat di log server)

Render memakai path ini lewat `render.yaml` (`healthCheckPath: /health`), jadi instance dengan DB bermasalah tidak dianggap sehat.

## Test

```powershell
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe -m pytest
```

Test memakai SQLite sementara di folder temp dan tidak menyentuh database lokal. Cakupan: healthcheck (sehat + DB mati), auth/register/login/Google, proteksi token, levels, runs (skor dihitung server), leaderboard, dan room/WebSocket.

## Endpoint utama

| Method | Path | Auth | Keterangan |
|---|---|---|---|
| `GET` | `/health` | tidak | Healthcheck DB (200/503). |
| `GET` | `/network-info` | tidak | Host publik/LAN. |
| `POST` | `/auth/register` | tidak | Daftar akun; username 3–50 (`A-Za-z0-9_.-`), password 8–72 byte, email opsional. |
| `POST` | `/auth/login` | tidak | Login, mengembalikan JWT + `username`. |
| `POST` | `/auth/google` | tidak | Login Google `id_token` (butuh `GOOGLE_CLIENT_ID`). |
| `GET` | `/levels` | Bearer | Level yang dipublikasikan. |
| `POST` | `/runs` | Bearer | Mulai run baru; run aktif sebelumnya di-abandon. |
| `POST` | `/runs/{run_id}/finish` | Bearer | Selesaikan run; skor dihitung ulang di server. |
| `GET` | `/leaderboard/{level_code}` | Bearer | Top 10 skor terverifikasi. |
| `POST` | `/rooms` | Bearer | Buat kode room 6 karakter. |
| `GET` | `/rooms/{code}` | tidak | Info room (stage, status, jumlah pemain). |
| `WS` | `/ws/rooms/{code}?token=JWT` | token query | State room realtime. |

Catatan keamanan:

- Token JWT wajib `Bearer`, punya `exp`, dan akun harus aktif. Request tanpa token mengembalikan `401`.
- `POST /runs/{run_id}/finish` menghitung skor server-side: `coins * 10 + max(0, 60000 - time_ms) // 100`. Field `score` dari klien diabaikan; `time_ms` dan `coins` dibatasi lewat validasi Pydantic.
- Env `JWT_SECRET` divalidasi minimal 32 karakter saat startup.
- File `.env` tidak pernah di-commit.

Panduan langkah demi langkah ada di [`docs/PANDUAN_JALANKAN.md`](../docs/PANDUAN_JALANKAN.md).
