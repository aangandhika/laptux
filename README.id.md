# Lenovo Control

**Mode Konservasi baterai, Pengisian Cepat, mode daya, dan pengaturan perangkat untuk laptop Lenovo di Linux.**
Alternatif buatan komunitas untuk Lenovo Vantage (yang hanya ada di Windows), dibangun di atas antarmuka standar kernel Linux.

🇬🇧 [Read in English](README.md)

> Tidak berafiliasi dengan, didukung, atau disponsori oleh Lenovo. "Lenovo", "IdeaPad", "Legion", "ThinkPad", "Yoga", "LOQ", dan "ThinkBook" adalah merek dagang Lenovo dan di sini hanya dipakai untuk menyebut perangkat yang kompatibel.

![Dasbor Lenovo Control](docs/screenshots/dashboard-id.png)

## Kenapa aplikasi ini ada

Kalau laptop dicolok charger seharian, mengisi baterai sampai 100% terus-menerus bikin baterai cepat aus dan bisa menggembung. Di Windows, Lenovo Vantage mengatasinya dengan **Mode Konservasi**: baterai berhenti diisi di sekitar 60–80% (tergantung model). Setelah itu laptop mengambil daya langsung dari adaptor dan baterai hanya beristirahat, siaga kalau listrik padam.

Di Linux kamu **tidak butuh software dari Lenovo** untuk itu. Driver `ideapad_laptop` di kernel sudah bisa mengatur embedded controller yang sama sejak Linux 4.14. Aplikasi ini menyediakan tampilan yang nyaman untuk fitur itu, ditambah fitur lain yang biasa kamu pakai di Vantage.

## Fitur

| Fitur | Untuk | Antarmuka Linux | Perlu root |
|---|---|---|---|
| Mode Konservasi | IdeaPad, IdeaPad Gaming, Legion, LOQ, Yoga, ThinkBook | `charge_types` = `Long_Life` (6.17+), atau `VPC2004:*/conservation_mode` | ya¹ |
| Pengisian Cepat (Rapid Charge) | Model yang melaporkannya | `charge_types` = `Fast` (6.19+) | ya¹ |
| Batas mulai/berhenti mengisi | ThinkPad, ASUS, Framework, dll. | `charge_control_{start,end}_threshold` | ya¹ |
| Kesehatan baterai, kapasitas, siklus, daya | Semua laptop | `/sys/class/power_supply` | tidak |
| Mode daya (Senyap / Seimbang / Performa, Fn+Q) | Hampir semua laptop modern | power-profiles-daemon, atau `platform_profile` | tidak / ya¹ |
| Fn Lock, USB Selalu Aktif, kamera, mode kipas | Keluarga IdeaPad | atribut `VPC2004:*` | ya¹ |
| Lampu keyboard | Semua | UPower, atau kelas LED | tidak / ya¹ |
| Touchpad, mute mikrofon | GNOME, PipeWire/PulseAudio | gsettings, `wpctl` | tidak |
| Status GPU hybrid (tidur/aktif) | Laptop NVIDIA hybrid | runtime PM PCI (tidak membangunkan GPU) | tidak |
| Mode GPU (hybrid / NVIDIA / terintegrasi) | Keluarga Ubuntu, Arch, Fedora | `prime-select` atau `envycontrol` | ya¹ |
| Cek pembaruan firmware | Model yang ada di LVFS | fwupd | tidak |
| Diagnostik dan deteksi konflik | Semua | TLP, UPower, ekstensi GNOME, driver | tidak |

¹ Lewat helper kecil yang dijalankan dengan `pkexec`, jadi kamu diminta kata sandi sekali (atau tidak sama sekali, lihat di bawah).

Ada juga:

* **Ikon tray.** Menutup jendela tidak menutup aplikasi; aplikasi tetap berjalan di tray. Klik kiri ikonnya untuk membuka jendela lagi. Menu klik kanan berisi status baterai, Mode Konservasi, Pengisian Cepat, mode daya, dan **Keluar**. Bisa juga diatur untuk jalan tersembunyi saat login.
* **17 bahasa:** English (bawaan), Bahasa Indonesia, 中文（简体）, हिन्दी, Español, Français, العربية, বাংলা, Português, Русский, اردو, Deutsch, 日本語, Türkçe, Tiếng Việt, 한국어 dan ไทย. Aplikasi dibuka dalam bahasa Inggris. Pilih bahasa lain di Pengaturan, dan jendela langsung berganti bahasa. Bahasa Arab dan Urdu ditampilkan dari kanan ke kiri.
* Tool baris perintah (`lenovoctl`), penerapan ulang otomatis setelah boot dan bangun dari sleep, 9 tema warna, serta mode terang/gelap.

Fitur hanya muncul kalau laptop dan kernel memang mendukungnya. Tidak ada daftar model yang ditulis manual.

## Instalasi

Butuh: Python 3.9+, GTK 4, libadwaita 1.4+ (Ubuntu 24.04+, Debian 13+, Fedora 39+, Arch terbaru), polkit. Tool baris perintah hanya butuh Python.

### Ubuntu / AnduinOS / Mint / Pop!_OS, Fedora, Arch / CachyOS / EndeavourOS, openSUSE

```bash
git clone https://github.com/NAMA-AKUN-KAMU/lenovo-control.git
cd lenovo-control
./install.sh
```

Script ini memasang dependensi lewat package manager, memasang aplikasi, mengaktifkan layanan restore, lalu menanyakan apakah user admin boleh mengubah pengaturan tanpa kata sandi. Opsi: `--passwordless`, `--no-passwordless`, `--cli-only`, `--no-deps`, `--uninstall [--purge]`.

### Paket .deb

```bash
make deb
sudo apt install ./dist/lenovo-control_*_all.deb
```

### Arch Linux

```bash
cd packaging/arch && makepkg -si
```

## Cara pakai

Buka **Lenovo Control** dari menu aplikasi, atau lewat terminal:

```bash
lenovoctl                          # ringkasan: baterai, kesehatan, semua pengaturan
lenovoctl conservation on          # tahan baterai di ~60–80% selama dicolok
lenovoctl rapid on                 # Pengisian Cepat (otomatis mematikan Mode Konservasi)
lenovoctl profile quiet            # quiet | balanced | performance
lenovoctl fnlock on
lenovoctl battery                  # kesehatan, kapasitas, siklus, daya
lenovoctl doctor                   # cek driver, dukungan kernel, dan konflik
```

Bahasa default-nya Inggris. Ganti di halaman **Pengaturan**; perintah `lenovoctl` ikut memakai bahasa yang kamu pilih di aplikasi. Bisa juga dipaksa per perintah, misalnya `--lang id`.

## Cara kerjanya

* **Tanpa modul kernel tambahan, tanpa `acpi_call`, tanpa path ACPI yang ditulis manual.** Hanya antarmuka resmi dari driver bawaan kernel (`ideapad_laptop`, `thinkpad_acpi`, kelas power-supply, `platform_profile`) dan layanan desktop standar (power-profiles-daemon, UPower, PipeWire, gsettings).
* **Hak akses.** Pengaturan yang cukup dengan akun biasa (mode daya lewat power-profiles-daemon, lampu keyboard lewat UPower, touchpad, mikrofon) diubah langsung. Sisanya lewat `lenovo-control-helper` yang dijalankan dengan `pkexec`. Helper hanya menerima `set <pengaturan-yang-dikenal> <nilai-tervalidasi>`, `restore`, dan `set-restore on|off`, tidak pernah menerima path file, dan selalu mencocokkan nilai dengan yang dilaporkan perangkat keras.
* **Tanpa kata sandi (opsional).** `./install.sh --passwordless` menambahkan aturan polkit supaya anggota grup `sudo`/`wheel`/`admin` bisa mengubah pengaturan tanpa kata sandi selama duduk di depan laptop itu sendiri, mirip Vantage.
* **Restore.** Pengaturan baterai yang kamu pilih disimpan di `/var/lib/lenovo-control/state.json` lalu diterapkan ulang saat boot dan setelah bangun dari sleep. Firmware Lenovo biasanya sudah mengingatnya sendiri, jadi ini hanya pengaman tambahan.

## Kalau ada masalah

Jalankan `lenovoctl doctor` dulu. Kasus yang sering terjadi:

* **"Kontrol pengisian baterai tidak ditemukan".** Cek apakah driver termuat (`lsmod | grep ideapad`). Beberapa model murah memang tidak menyediakan Mode Konservasi untuk Linux.
* **Pengisian Cepat tidak muncul.** Fitur ini butuh Linux 6.19 ke atas, dan hanya muncul kalau firmware melaporkan dukungannya.
* **Mode Konservasi mati sendiri.** Ada aplikasi lain yang ikut mengatur pengisian: TLP (`START/STOP_CHARGE_THRESH_BAT0`), ekstensi baterai GNOME, atau Settings → Power → "Preserve Battery Health". Pakai salah satu saja. `doctor` bisa mendeteksinya.
* **Ikon tray tidak muncul / menutup jendela malah keluar dari aplikasi.** Desktop-mu belum punya tray. Ubuntu dan turunannya sudah membawa ekstensi AppIndicator; di GNOME biasa, pasang dan aktifkan "AppIndicator and KStatusNotifierItem Support".
* **Huruf bahasa tertentu tampil sebagai kotak.** Pasang font Noto: `sudo apt install fonts-noto-core fonts-noto-cjk`.
* **Baterai tetap 100% setelah Mode Konservasi dinyalakan.** Itu normal. Baterai tidak dikuras otomatis, hanya berhenti diisi. Pakai laptop tanpa charger sampai baterai turun di bawah batasnya.

## Ikut mengembangkan

Kamu tidak perlu punya laptop Lenovo untuk berkontribusi. Seluruh aplikasi, termasuk GUI, bisa dijalankan dengan laptop simulasi:

```bash
./bin/lenovo-control --demo
./bin/lenovo-control --demo-profile thinkpad-t14
make test
```

Lihat [CONTRIBUTING.md](CONTRIBUTING.md) dan [docs/HARDWARE.md](docs/HARDWARE.md). Laporan dari laptop asli sangat membantu: lampirkan output `lenovoctl doctor --report`.

## Lisensi

GPL-3.0-or-later. Lihat [LICENSE](LICENSE).
