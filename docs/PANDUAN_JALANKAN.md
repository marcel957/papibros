# Panduan Menjalankan Papibros (Lokal & Test)

Panduan ini membahas cara menjalankan backend FastAPI, frontend, healthcheck, dan test pytest dari nol. Untuk deploy ke cloud, lihat [`PANDUAN_DAFTAR_DEPLOY.md`](PANDUAN_DAFTAR_DEPLOY.md).

## Ringkasan cepat

Butuh dua terminal:

```powershell
# Terminal 1 — backend
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements-dev.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm ci
npm run dev
```

Lalu buka:

- Game: <http://localhost:5173>
- Healthcheck: <http://127.0.0.1:8000/health>
- Swagger: <http://127.0.0.1:8000/docs>

Linux/macOS: ganti aktivasi venv dengan `source .venv/bin/activate` dan `cp .env.example .env`.

## 1. Prasyarat

| Tool | Versi disarankan | Catatan |
|---|---|---|
| Python | **3.12** | Sama dengan `render.yaml`. Python 3.15 belum didukung `psycopg==3.2.3` yang terkunci di requirements. |
| Node.js + npm | 20+ (disarankan 22) | Untuk build frontend Vite. |
| Git | terbaru | Clone repo. |

Opsional: `uv` bisa dipakai untuk menyiapkan Python 3.12 jika versi global berbeda:

```powershell
uv venv .venv --python 3.12
uv pip install --python .venv\Scripts\python.exe -r requirements-dev.txt
```

## 2. Backend

```powershell
git clone https://github.com/marcel957/papibros.git
cd papibros\backend
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
```

Default `.env.example` memakai SQLite (`DATABASE_URL=sqlite:///./papibros.db`), jadi tidak perlu install MySQL/XAMPP untuk mulai. Tabel, tiga level, dan akun demo `demo/demo1234` dibuat otomatis saat startup.

Jalankan server:

```powershell
uvicorn app.main:app --reload --port 8000
```

Cek dari terminal lain:

```powershell
curl.exe http://127.0.0.1:8000/health
# {"status":"ok","db":"ok"}
```

Atau PowerShell murni:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/health
```

### Opsi database lain

- **MySQL/XAMPP**: buat database `db_papibros`, lalu set
  `DATABASE_URL=mysql+pymysql://root@127.0.0.1:3306/db_papibros` di `backend/.env`.
- **Supabase/Postgres**: jalankan `database/schema.sql` di SQL Editor, lalu set
  `DATABASE_URL=postgresql+psycopg://postgres.PROJECT:PASSWORD@HOST:5432/postgres?sslmode=require`.

### Environment penting

| Key | Contoh | Catatan |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./papibros.db` | Wajib. |
| `JWT_SECRET` | string acak ≥ 32 karakter | Wajib; startup gagal jika < 32 karakter. |
| `CORS_ORIGINS` | `http://localhost:5173,http://127.0.0.1:5173` | Pisahkan dengan koma. |
| `GOOGLE_CLIENT_ID` | kosong | Kosong = tombol login Google mendapat `503`. |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | `1440` | Umur token JWT. |
| `PUBLIC_HOST` | kosong | Override host untuk `/network-info`. |

## 3. Healthcheck

`GET /health` tidak butuh token dan selalu mengecek database dengan `SELECT 1`.

| Kondisi | HTTP | Body |
|---|---|---|
| DB sehat | `200` | `{"status":"ok","db":"ok"}` |
| DB mati/error | `503` | `{"status":"degraded","db":"error"}` |

Detail exception hanya masuk log server, tidak dikirim ke klien. Render memakai path `/health` sebagai healthcheck service (`render.yaml`).

Uji kondisi DB mati saat server jalan: hentikan MySQL (jika pakai MySQL), arahkan `DATABASE_URL` ke host yang tidak bisa dijangkau, atau ubah sementara nama file SQLite; request `/health` harus mengembalikan `503`, bukan `200`.

## 4. Frontend

Di terminal terpisah:

```powershell
cd frontend
npm ci
npm run dev
```

Buka <http://localhost:5173>. Jika `VITE_PUBLIC_API` kosong, frontend otomatis memanggil `http://localhost:8000`. Untuk build produksi:

```powershell
npm run build
npm run preview
```

## 5. Test backend (pytest)

```powershell
cd backend
.venv\Scripts\python.exe -m pytest
```

- Test memakai file SQLite sementara di folder temp, bukan database lokal.
- Tidak butuh MySQL, Postgres, Render, atau akses internet.
- Cakupan: healthcheck, CORS, register/login/Google, validasi token, levels, runs + skor server, leaderboard, rooms/WebSocket.

Untuk menjalankan satu file:

```powershell
.venv\Scripts\python.exe -m pytest tests/test_health.py -v
```

## 6. CI (GitHub Actions)

Workflow `.github/workflows/ci.yml` berjalan otomatis saat push/PR ke `main` dan bisa dijalankan manual (`workflow_dispatch`):

1. **Backend** — Python 3.12, install `requirements-dev.txt`, jalankan `pytest`, lalu smoke test `uvicorn` + `curl /health`.
2. **Frontend** — Node 22, `npm ci`, `npm run build`.

Cek status lokal tanpa menunggu CI:

```powershell
cd backend; .venv\Scripts\python.exe -m pytest
cd ..\frontend; npm run build
```

## 7. Troubleshooting

| Gejala | Penyebab umum | Perbaikan |
|---|---|---|
| `No module named app` | Menjalankan Python dari folder yang salah | Jalankan `uvicorn`/`pytest` dari folder `backend/`. |
| Gagal install `psycopg`/`psycopg-binary` | Python 3.15 belum punya wheel untuk versi terkunci | Pakai Python 3.12 (atau `uv venv --python 3.12`). |
| Startup gagal: `JWT_SECRET` kurang dari 32 karakter | Nilai contoh lama / secret pendek | Isi `JWT_SECRET` dengan string acak minimal 32 karakter. |
| `Address already in use` di port 8000 | Server lain masih jalan | Hentikan proses lama atau pakai `--port 8001` dan set `VITE_PUBLIC_API=http://localhost:8001`. |
| `/health` membalas `503` | `DATABASE_URL` salah, DB mati, atau kredensial salah | Cek koneksi database; lihat log server. |
| Frontend bilang backend belum terhubung | Backend belum jalan / URL API salah | Jalankan backend di port 8000 atau isi `VITE_PUBLIC_API` di `frontend/.env`. |
| Login Google `503` | `GOOGLE_CLIENT_ID` kosong | Isi di backend dan `VITE_GOOGLE_CLIENT_ID` di frontend. |
| CORS error | Origin frontend tidak ada di `CORS_ORIGINS` | Tambahkan origin (pisah koma), restart backend. |

## 8. Keamanan file `.env`

- Jangan commit `backend/.env` atau `frontend/.env`; keduanya sudah di-ignore.
- Jangan menempel password DB, `JWT_SECRET`, atau token ke issue/chat.
- Jika `.env` bocor: ganti password DB dan generate ulang `JWT_SECRET`, lalu deploy ulang.
