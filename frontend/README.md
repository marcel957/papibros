# Papibros Frontend

Game **Papibros** — pixel platformer multiplayer lintas device. Stack: Vite + Phaser 3 + MQTT (WebSocket). Backend FastAPI di `http://localhost:8000` bersifat opsional untuk akun/leaderboard server.

## Jalankan

```powershell
npm ci
npm run dev
```

Buka <http://localhost:5173>. Jika backend belum jalan, auth memakai fallback lokal perangkat (`localStorage`) dan room online tetap memakai MQTT publik.

Build produksi:

```powershell
npm run build
npm run preview
```

## Environment (opsional)

Salin `.env.example` menjadi `.env` bila perlu:

| Variabel | Fungsi |
|---|---|
| `VITE_PUBLIC_API` | URL backend FastAPI, mis. `https://papibros-api.onrender.com`. Kosong = `http://localhost:8000` saat lokal. |
| `VITE_PUBLIC_WS` | URL WebSocket backend (bila dipakai). |
| `VITE_PUBLIC_ORIGIN` | Origin publik untuk link undangan room. |
| `VITE_GOOGLE_CLIENT_ID` | Client ID Google untuk tombol login Google. |
| `VITE_MQTT_URL` | Override broker MQTT; default `wss://broker.emqx.io:8084/mqtt`. |

## Kontrol

- Kiri/kanan: `A`/`D` atau panah
- Lompat: `W`/`↑`/Spasi
- Dodge: `Space`, serang: klik kiri, parry: klik kanan
- Mobile: joystick + tombol sentuh

Panduan lengkap menjalankan backend + frontend + test ada di [`../docs/PANDUAN_JALANKAN.md`](../docs/PANDUAN_JALANKAN.md).
