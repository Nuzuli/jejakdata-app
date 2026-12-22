# JejakData — Aplikasi Android (v0.1.1)

Cek jejak data **milikmu sendiri**: email, nomor HP, dan username,
plus panduan SLIK OJK dan langkah lapor kalau datamu disalahgunakan
(pinjaman yang tidak pernah kamu ambil, akun yang tidak pernah kamu buat).

Bukan database pinjol, bukan data bocoran, bukan data orang lain.

## Fitur
- **Email**: format, domain sekali pakai, penyedia dikenal, DNS, skor 0–100 (alamat tersensor di hasil)
- **Nomor HP**: normalisasi +62, deteksi operator dari prefix, skor 0–100 (nomor tersensor)
- **Username**: cek halaman profil publik di 10 platform; gagal jaringan dilaporkan "tidak terverifikasi"
- **Skor Gabungan** (baru di v0.1.1): ringkasan 0–100 dari cek yang sudah dijalankan — email berbobot 40%, nomor HP 30%, username 30%, lengkap dengan rincian poin tiap faktor. Yang belum dicek tidak ditebak; hasilnya ditandai sementara. Ini bukan skor kredit dan bukan SLIK OJK.
- **Panduan**: SLIK OJK (idebku.ojk.go.id), OJK 157, aduankonten.id, pembekuan fintech, laporan polisi, 2FA

Email & nomor HP diproses lokal di HP. Username yang dicek dikirim ke
platform publik yang bersangkutan (seperti membuka halaman profilnya).
Tanpa akun, tanpa tracking, tanpa iklan. Izin: INTERNET saja.

Mesin yang sama tersedia sebagai CLI: `pip install jejakdata`
(https://github.com/Nuzuli/jejakdata).

Dibuat oleh Zainal Nuzuli, developer indie dari Bogor, Indonesia.
Lisensi MIT.
