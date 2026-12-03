---
name: simpan-progres
description: Simpan progres kerja saat ini ke file paket dan docs/HANDOFF.md, commit, lalu push, supaya sesi berikutnya bisa melanjutkan. Dipakai saat kuota hampir habis atau sesi akan ditutup.
disable-model-invocation: true
---

1. Jangan memulai pekerjaan baru.
2. Bila ada perubahan yang test-nya belum lulus, commit ke branch saat ini dengan pesan berawalan `wip:` dan catat di Log bahwa langkah itu belum selesai.
3. Tambahkan entri di bagian Log file paket aktif. Untuk fase v1, tulis di `docs/HANDOFF.md`. Entri berisi:
   - tanggal,
   - yang sudah selesai,
   - yang setengah jalan (file dan fungsi),
   - langkah berikutnya yang persis,
   - perintah untuk memverifikasi.
4. Commit dengan pesan `docs(handoff): <ringkasan>` lalu push branch.
5. Tampilkan ringkasan maksimal 5 baris dalam bahasa Indonesia.
