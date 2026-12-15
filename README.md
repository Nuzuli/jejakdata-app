# JejakData — Aplikasi Android

Cek jejak data **milikmu sendiri**: email, nomor HP, dan username,
plus panduan SLIK OJK dan langkah lapor kalau datamu disalahgunakan
(pinjaman yang tidak pernah kamu ambil, akun yang tidak pernah kamu buat).

Bukan database pinjol, bukan data bocoran, bukan data orang lain.

## Fitur
- **Email**: format, domain sekali pakai, penyedia dikenal, DNS, skor 0–100 (alamat tersensor di hasil)
- **Nomor HP**: normalisasi +62, deteksi operator dari prefix, skor 0–100 (nomor tersensor)
- **Username**: cek halaman profil publik di 10 platform; gagal jaringan dilaporkan "tidak terverifikasi"
- **Panduan**: SLIK OJK (idebku.ojk.go.id), OJK 157, aduankonten.id, pembekuan fintech, laporan polisi, 2FA

Email & nomor HP diproses lokal di HP. Username yang dicek dikirim ke
platform publik yang bersangkutan (seperti membuka halaman profilnya).
Tanpa akun, tanpa tracking, tanpa iklan. Izin: INTERNET saja.

Mesin yang sama tersedia sebagai CLI: `pip install jejakdata`
(https://github.com/Nuzuli/jejakdata).

Dibuat oleh Zainal Nuzuli, developer indie dari Bogor, Indonesia.
Lisensi MIT.
