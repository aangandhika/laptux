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

## Cara pakai lewat terminal

`lenovoctl --help` menampilkan daftar perintah lengkap, dan `lenovoctl PERINTAH --help` menjelaskan satu perintah. Bantuan ini ikut bahasa yang dipilih di aplikasi, atau pakai `--lang id`.

**Perintah**

| Perintah | Fungsi |
|---|---|
| `lenovoctl` atau `lenovoctl status [--json]` | Ringkasan baterai, kesehatan baterai, dan semua pengaturan |
| `lenovoctl battery [--json]` | Kesehatan baterai, kapasitas, jumlah siklus, dan daya |
| `lenovoctl info` | Model, versi BIOS dan EC, OS, kernel, CPU, RAM, dan GPU |
| `lenovoctl list [--json]` | Semua pengaturan yang didukung laptop ini, beserta ID, nilai sekarang, dan nilai yang diterima |
| `lenovoctl get ID` | Tampilkan satu pengaturan, misalnya `lenovoctl get battery.charge_mode` |
| `lenovoctl set ID NILAI` | Ubah satu pengaturan, misalnya `lenovoctl set device.usb_charging on` |
| `lenovoctl doctor [--report]` | Cek driver, dukungan kernel, dan konflik. `--report` membuat laporan lengkap untuk bug report |

**Pengaturan**

Setiap pengaturan punya perintah pendek. Jalankan tanpa nilai untuk melihat nilai sekarang, misalnya `lenovoctl conservation` menampilkan `on` atau `off`.

| Perintah | Nilai | Keterangan |
|---|---|---|
| `conservation` | `on`, `off` | Mode Konservasi: baterai ditahan di sekitar 60–80% selama dicolok. `off` kembali ke Standar. |
| `rapid` | `on`, `off` | Pengisian Cepat. Menyalakannya otomatis mematikan Mode Konservasi, karena hanya satu mode pengisian yang bisa aktif. `off` kembali ke Standar. |
| `threshold` | `STOP` atau `START-STOP`, misalnya `80` atau `75-80` | Batas pengisian untuk ThinkPad dan laptop lain yang mendukungnya. |
| `profile` (atau `mode`) | `quiet`, `balanced`, `performance` | Mode daya, sama dengan <kbd>Fn</kbd>+<kbd>Q</kbd>. Beberapa model punya nilai tambahan, misalnya `balanced-performance` dan `custom` di Legion. |
| `fnlock` | `on`, `off` | Sama dengan <kbd>Fn</kbd>+<kbd>Esc</kbd>. |
| `usb` | `on`, `off` | USB Selalu Aktif: tetap mengisi daya HP walau laptop tidur atau mati. |
| `kbd` | `off`, `low`, `high`, `max`, atau angka level | Lampu keyboard. Jumlah level tergantung keyboard. |
| `touchpad` | `on`, `off`, `auto` | `auto` mematikan touchpad selama mouse tersambung (GNOME). |
| `camera` | `on`, `off` | Saklar kamera di level hardware, pada model yang punya. |
| `mic` | `on`, `off` | `on` artinya mikrofon dibisukan. |
| `fan` | `silent`, `standard`, `dust`, `cooling` | Mode kipas, khusus IdeaPad lama. Model baru memakai mode daya. |
| `gpu` | `hybrid`, `nvidia`, `integrated` | Butuh `prime-select` atau `envycontrol`. Berlaku setelah restart. |
| *(tanpa perintah pendek)* | `auto`, `inhibit-charge`, `force-discharge` | `lenovoctl set battery.charge_behaviour NILAI`. Sementara; kembali ke `auto` setelah reboot. |

Saklar on/off (`conservation`, `rapid`, `fnlock`, `usb`, `camera`, `mic`) juga menerima `1`/`0`, `true`/`false`, `yes`/`no`, dan `enable`/`disable`.

> [!NOTE]
> `conservation off` dan `rapid off` hanya mematikan mode masing-masing. Contohnya, `lenovoctl rapid off` saat Mode Konservasi menyala tidak mengubah apa pun, dan cukup memberi tahu bahwa Pengisian Cepat memang sudah mati.

Yang muncul hanya pengaturan yang didukung hardware dan kernel laptop kamu. `lenovoctl list` menunjukkan persis nilai apa saja yang diterima.

**Contoh**

```bash
lenovoctl                          # ringkasan
lenovoctl conservation on          # tahan baterai di ~60–80% selama dicolok
lenovoctl rapid on                 # Pengisian Cepat (Mode Konservasi ikut mati)
lenovoctl rapid off                # kembali ke pengisian Standar
lenovoctl profile performance      # quiet | balanced | performance
lenovoctl threshold 75-80          # ThinkPad dan lainnya: batas mulai/berhenti mengisi
lenovoctl kbd high
lenovoctl set battery.charge_behaviour inhibit-charge
lenovoctl status --json            # output untuk skrip
```

## Ikut berkontribusi

Kontribusi sangat diterima, dan kamu tidak perlu punya laptop Lenovo karena ada mode demo. Seluruh dokumentasi kontribusi memakai bahasa Inggris agar bisa dibaca semua orang:

- [CONTRIBUTING.md](CONTRIBUTING.md): cara setup, standar commit, dan alur pull request
- [docs/TRANSLATING.md](docs/TRANSLATING.md): cara memperbaiki atau menambah terjemahan
- [SECURITY.md](SECURITY.md): cara melaporkan masalah keamanan

Lisensi: [GPL-3.0-or-later](LICENSE). Proyek ini tidak berafiliasi dengan Lenovo.
