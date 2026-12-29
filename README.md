# PAPIBROS

[![CI](https://github.com/marcel957/papibros/actions/workflows/ci.yml/badge.svg)](https://github.com/marcel957/papibros/actions/workflows/ci.yml)

Pixel platformer multiplayer lintas device. Tiga map berulang, boss tiap level ke-3, room tetap jalan walau laptop pembuatnya mati.

![Tampilan awal Papibros](docs/preview.png)

## Teknologi

| Bagian | Dipakai |
|---|---|
| Game | Phaser 3 + JavaScript |
| Build | Vite |
| Realtime room | MQTT public broker lewat WebSocket |
| Akun | Disimpan per-device (localStorage); mode server opsional |
| Deploy | Vercel |
| Leaderboard | Supabase Postgres, cadangan GitHub JSON |
| Backend opsional | FastAPI + Supabase Postgres (Render) |
| Docker lokal | Docker Compose: backend FastAPI + PostgreSQL 16 |

## Alur main

1. Buka situs → **Daftar / Login** (akun tersimpan di device masing-masing).
2. Klik **BUAT ROOM ONLINE** → muncul kode 6 karakter.
3. Klik **SALIN** atau **BAGIKAN WA** → kirim link ke teman.
4. Teman buka link → daftar/login → otomatis masuk room.
5. Saat **2 pemain**, game mulai otomatis. Host keluar → pemain lain jadi host, game lanjut.
6. Stage 1 Hutan → 2 Rawa → 3 Guha + boss → 4 Hutan lagi, seterusnya.

## Alur cerita

Seorang petualang tiba di **Hutan Tua** saat malam. Di sana ia bertemu **Elder Rowan**, yang memintanya membersihkan hutan dari musuh dan mengumpulkan koin. Petualang itu lalu bertarung dengan goblin-goblin di platform hutan memakai **serangan, dodge, dan parry**, sambil mengumpulkan koin untuk menyelesaikan misi.

**1. Tujuan besar dan alasan koin dibutuhkan**
Koin yang berserakan di hutan adalah pecahan **Koin Bulan**, segel kuno yang menjaga Hutan Tua dari kegelapan. Segelnya retak, sehingga makhluk-makhluk jahat bermunculan setiap malam. Elder Rowan butuh koin-koin itu untuk menyegel ulang hutan.

**2. Musuh utama dan bos**
Goblin hanyalah pasukan awal. Bos Hutan Tua adalah **Raja Goblin Grak**. Dalang di belakangnya adalah **Penyihir Bayangan**, mantan murid Elder Rowan yang ingin menguasai kekuatan bulan.

**3. Level berikutnya**
Hutan Tua → Gua Kristal → Rawa Berkabut → **Benteng Bulan** (markas Penyihir Bayangan).

**4. Hubungan dengan “Papi Bros”**
Papi Bros adalah dua bersaudara petualang. Pemain 1 dan pemain 2 (mode 2 player lokal dan room online) adalah kedua saudara itu, yang bertarung bersama.

> Implementasi saat ini memakai 3 map yang berulang — Hutan Tua, Rawa, Guha — dengan bos tiap level ke-3. Gua Kristal dan Benteng Bulan adalah arah cerita untuk level berikutnya.

## Bos tiap putaran

1. **Raja Goblin Grak** — charge & shockwave.
2. **Raja Tulang** — serangan pedang; minion-nya tetap skeleton archer.
3. **Raja Zombie** — menyembuh 1 bar tiap 4 detik.
4. **Raja Slime** — summon minion setiap kali terkena serangan.
5. **Naga Merah** — adaptif mengikuti gerakan pemain; semburan mematikan tapi bisa di-dodge tepat waktu; hanya bisa dikalahkan lewat **titik lemah di belakang leher**.

## Animasi & latar

Semua karakter — hero, 5 bos, dan 4 jenis minion — memakai spritesheet animasi 128×128 dengan lima aksi: `idle`, `move`, `attack`, `hurt`, dan `special`. Totalnya 560 frame yang dibuat otomatis dari satu PNG per karakter; tiap frame diberi gerak badan, squash/stretch, lunge, serta overlay slash/aura. Semua frame dibungkus satu spritesheet WebP per karakter (grid 8 kolom, total ±280 KB) agar tetap ringan di HP.

```bash
python tools/make_animations.py
```

Latar ikut berubah mengikuti bos yang aktif: hutan goblin, kripta tulang, kuburan zombie, rawa slime, dan gunung berapi naga. Border layar, aura, dan kabut memakai warna bos tersebut.

## Alur sistem (singkat)

```text
[Pemain A] ─┐
            ├── topic MQTT: papibros/room/KODE ── posisi · stage · start
[Pemain B] ─┘

Vercel  → menyajikan game (HTML + JS)
Broker  → menghubungkan pemain tanpa server sendiri
```

Tidak ada `localhost` di link room, dan tidak perlu PC host menyala.

## Link

```text
https://papibros.vercel.app
https://papibros.vercel.app/ludo?room=C8YMVK
```

## Kontrol

`A/D` jalan · `W`/`↑` lompat · `Space` dodge · klik kiri serang · klik kanan parry.

## Menjalankan lokal

Panduan lengkap (Windows/Linux/macOS, SQLite/MySQL/Postgres, test, healthcheck): [`docs/PANDUAN_JALANKAN.md`](docs/PANDUAN_JALANKAN.md).

```bash
# Terminal 1 — backend (default SQLite, tanpa XAMPP)
cd backend
python -m venv .venv
# Windows: .venv\Scripts\Activate.ps1 | Linux/macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # Windows PowerShell: Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000

# Terminal 2 — frontend
cd frontend
npm ci
npm run dev
```

- Backend: <http://127.0.0.1:8000> (Swagger: <http://127.0.0.1:8000/docs>)
- Healthcheck: <http://127.0.0.1:8000/health> → `200 {"status":"ok","db":"ok"}`; `503 {"status":"degraded","db":"error"}` jika DB bermasalah.
- Frontend: <http://localhost:5173>

Butuh Python 3.12 (sama dengan `render.yaml`). Untuk MySQL/XAMPP atau Supabase, ganti `DATABASE_URL` di `backend/.env` — detailnya ada di panduan.

## Docker (opsional)

Stack lokal berisi backend FastAPI + PostgreSQL 16 lewat `compose.yaml` (butuh Docker Engine/Desktop dengan Compose v2):

```bash
cp .env.example .env   # ganti DB_PASSWORD dan JWT_SECRET
docker compose up -d --build --wait
curl -fsS http://127.0.0.1:8000/health
```

- API: <http://127.0.0.1:8000> (hanya loopback) · Swagger: <http://127.0.0.1:8000/docs>
- Stop tanpa menghapus data: `docker compose down` (jangan pakai `-v` tanpa backup)
- Backup: `bash scripts/backup.sh` → `backups/papibros-*.dump` + checksum
- Restore: `bash scripts/restore.sh backups/<file>.dump`

Arsitektur, keamanan container, runbook, dan detail CI ada di [`docs/ARSITEKTUR_DOCKER.md`](docs/ARSITEKTUR_DOCKER.md).

## Test & CI

```bash
cd backend
python -m pytest
```

Workflow GitHub Actions (`.github/workflows/ci.yml`) menjalankan lint (`ruff` + `shellcheck`), pytest backend, smoke test healthcheck via `uvicorn`, build frontend, serta job Docker (build image, jalankan stack dengan PostgreSQL, smoke `/health` + login demo, lalu uji backup/restore) di setiap push/PR ke `main`.

## Detail

- [`docs/PANDUAN_JALANKAN.md`](docs/PANDUAN_JALANKAN.md) — cara menjalankan backend, frontend, test, healthcheck
- [`docs/ARSITEKTUR_DOCKER.md`](docs/ARSITEKTUR_DOCKER.md) — arsitektur Docker, Compose, backup/restore, CI, runbook
- [`backend/README.md`](backend/README.md) — referensi backend, env, endpoint
- [`CHANGELOG.md`](CHANGELOG.md) — riwayat perubahan
- [`docs/PANDUAN_MULTIPLAYER.md`](docs/PANDUAN_MULTIPLAYER.md) — cara main & deploy
- [`docs/PANDUAN_DAFTAR_DEPLOY.md`](docs/PANDUAN_DAFTAR_DEPLOY.md) — daftar akun cloud (opsional)
