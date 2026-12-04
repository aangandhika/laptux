---
name: lanjut-paket
description: Lanjutkan satu paket kerja roadmap Laptux (vendor atau lintas fitur) dari docs/roadmap/packages/. Dipakai saat pemelihara ingin memakai sisa kuota untuk mengerjakan paket berikutnya.
disable-model-invocation: true
argument-hint: "[ID paket, mis. PK-V01]"
---

Kerjakan paket roadmap: $ARGUMENTS

1. Baca `CLAUDE.md` dan bagian `SPEC.md` berikut: §8 Arsitektur, §9 Model fitur dan kontrak plugin vendor, §10 Keamanan helper, §17 Roadmap.
2. Cek lingkungan. Di Windows, `powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 uname -s` harus bernilai `Linux`, dan semua perintah Linux (test, lint, typecheck, build) dijalankan lewat wrapper itu. Di Linux, `uname -s` langsung. Bila gagal, berhenti dan beri tahu pemelihara.
3. Bila argumen kosong:
   - Jalankan `python3 tools/packages.py` (di Windows lewat `tools/wsl.ps1`). Skrip itu membaca front matter semua file di `docs/roadmap/packages/` tanpa mengubah apa pun.
   - Tampilkan tabelnya ke pemelihara: ID, judul, ukuran, status, jumlah langkah yang sudah dicentang, dan dependensi.
   - Rekomendasikan paket yang disarankan skrip: berstatus `todo`, semua dependensinya `done`, ukuran paling kecil lebih dulu.
   - Berhenti dan tunggu pemelihara memilih. Jangan mengubah file apa pun.
4. Bila ada ID:
   - Pastikan branch saat ini bukan `main`. Bila masih di `main`, buat branch `pk/<id-huruf-kecil>-<slug>`.
   - Bila status paket `done`, berhenti dan beri tahu pemelihara.
   - Baca file paket, terutama bagian Log. Lanjutkan dari langkah pertama yang belum dicentang. Ubah status menjadi `in-progress` dan commit.
5. Kerjakan langkah satu per satu. Setiap langkah: implementasi, test, commit (Conventional Commits, bahasa Inggris), lalu centang langkahnya di file paket.
6. Vendor tanpa hardware: sumber kebenaran adalah dokumentasi kernel dan kode driver untuk versi kernel target, dicek lewat Context7 atau web saat itu juga. Buat fixture sintetis dengan `synthetic = true` dan tandai vendor `unverified`.
7. Saat paket selesai:
   - Jalankan lint, typecheck, dan test.
   - Perbarui `docs/vendors/<vendor>.md`, tabel dukungan di README dan README.id.md, file paket (status `done` dan entri Log), serta `docs/HANDOFF.md`.
   - Push branch dan buka draft PR dengan `gh pr create --draft`.
   - Setelah semua check CI di commit head lulus, tandai PR ready (`gh pr ready`) lalu merge dengan `gh pr merge --rebase --delete-branch --match-head-commit <sha>` (SPEC §19).
8. Laporkan ke pemelihara dalam bahasa Indonesia: apa yang selesai, apa yang belum, cara verifikasi, dan tautan PR.
