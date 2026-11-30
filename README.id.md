# Lenovo Control (Bahasa Indonesia)

> Ini ringkasan berbahasa Indonesia. Dokumentasi utama dan paling lengkap ada di [README.md](README.md) (English).

**Mode Konservasi baterai, Pengisian Cepat, mode daya, dan pengaturan perangkat untuk laptop Lenovo di Linux.** Alternatif open source untuk Lenovo Vantage, yang hanya tersedia di Windows.

![Dasbor Lenovo Control](docs/screenshots/dashboard-id.png)

## Kenapa ada aplikasi ini?

Kalau laptop dicolok charger seharian, mengisi baterai sampai 100% terus-menerus membuat baterai cepat aus dan bisa menggembung. Di Windows, Lenovo Vantage mengatasinya dengan **Mode Konservasi**: baterai berhenti diisi di sekitar 60–80% (tergantung model). Setelah itu laptop mengambil daya langsung dari adaptor, sementara baterai beristirahat dan tetap siaga kalau listrik padam.

Di Linux, kamu **tidak butuh software Lenovo** untuk itu. Driver `ideapad_laptop` di kernel sudah bisa mengatur fitur ini sejak Linux 4.14. Lenovo Control menyediakan tampilan, ikon tray, dan perintah terminal di atasnya, ditambah fitur lain yang biasa kamu pakai di Vantage.

## Fitur utama

- **Baterai:** Mode Konservasi, Pengisian Cepat, batas pengisian (ThinkPad), serta info kesehatan baterai, jumlah siklus, dan daya.
- **Performa:** mode daya Senyap / Seimbang / Performa (sama dengan Fn+Q), status dan mode GPU NVIDIA.
- **Perangkat:** Fn Lock, USB Selalu Aktif, lampu keyboard, touchpad, kamera, mikrofon, dan mode kipas.
- **Sistem:** info perangkat, cek pembaruan firmware, dan diagnostik.
- **Ikon tray:** menutup jendela tidak menutup aplikasi; keluar lewat menu **Quit** di tray.
- **17 bahasa**, dengan bahasa Inggris sebagai bawaan. Bahasa Indonesia tersedia di Settings → Language.
- **9 tema warna** dan mode terang/gelap.

## Instalasi singkat

```bash
git clone https://github.com/aangandhika/lenovo-control.git
cd lenovo-control
./install.sh
```

Untuk paket `.deb`, Arch, dan RPM, lihat bagian [Installation](README.md#installation).

## Cara pakai singkat

```bash
lenovoctl                     # ringkasan baterai dan semua pengaturan
lenovoctl conservation on     # tahan baterai di ~60–80% selama dicolok
lenovoctl rapid on            # Pengisian Cepat
lenovoctl profile quiet       # quiet | balanced | performance
lenovoctl doctor              # cek driver, dukungan kernel, dan konflik
```

## Ikut berkontribusi

Kontribusi sangat diterima, dan kamu tidak perlu punya laptop Lenovo karena ada mode demo. Seluruh dokumentasi kontribusi memakai bahasa Inggris agar bisa dibaca semua orang:

- [CONTRIBUTING.md](CONTRIBUTING.md): cara setup, standar commit, dan alur pull request
- [docs/TRANSLATING.md](docs/TRANSLATING.md): cara memperbaiki atau menambah terjemahan
- [SECURITY.md](SECURITY.md): cara melaporkan masalah keamanan

Lisensi: [GPL-3.0-or-later](LICENSE). Proyek ini tidak berafiliasi dengan Lenovo.
