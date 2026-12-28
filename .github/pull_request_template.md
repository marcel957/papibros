## Ringkasan

Jelaskan perubahan dan alasan singkatnya.

## Jenis perubahan

- [ ] Perbaikan bug
- [ ] Fitur baru
- [ ] Hardening / keamanan
- [ ] Dokumentasi / CI

## Cara uji

Tulis perintah atau langkah yang sudah dijalankan beserta hasilnya.

## Checklist

- [ ] `cd backend && python -m pytest` lulus
- [ ] `cd frontend && npm run build` lulus (jika frontend berubah)
- [ ] Tidak ada `.env`, password, token, atau data sensitif di diff
- [ ] `CHANGELOG.md` diperbarui bila perubahan berdampak ke pengguna
- [ ] Dokumentasi dijalankan ulang/diperbarui bila perintah berubah
