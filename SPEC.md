# Laptux — Spesifikasi Proyek

Disusun: 3 Desember 2026, diperbarui 4 Desember 2026 setelah Fase 5 · Pemelihara: aangandhika (GitHub) · Dokumen ini adalah sumber kebenaran tertinggi untuk proyek.

Kata kunci mengikuti gaya RFC 2119: **HARUS** = wajib, **SEBAIKNYA** = dianjurkan, **BOLEH** = opsional.

---

## 1. Konteks

Laptux adalah control center open source (GPL-3.0-or-later) untuk laptop di Linux. Aplikasi ini menggantikan aplikasi vendor yang hanya tersedia di Windows, seperti Lenovo Vantage, MSI Center, Armoury Crate, OMEN Gaming Hub, dan AcerSense. Laptux ditulis dengan Python (GTK 4 + libadwaita, CLI, helper pkexec) dan disusun sebagai **inti generik + plugin per vendor**. Penggunanya adalah pemilik laptop yang memakai distro desktop Linux. Target uji hardware asli adalah AnduinOS 2.0 LTS.

## 2. Tujuan

- Pengguna laptop merek apa pun mendapat fitur dasar (mode daya, batas pengisian baterai, backlight keyboard, sensor suhu dan kipas) selama kernel menyediakan interface standar, **tanpa** plugin vendor.
- Pengguna Lenovo mendapat semua fitur Lenovo yang sudah ada tanpa regresi.
- Pengguna MSI mendapat batas pengisian baterai (msi-ec versi mainline). Bila mereka memasang msi-ec versi DKMS dan menyalakan fitur eksperimental, mereka juga mendapat mode performa, mode kipas, cooler boost, kamera, dan swap Fn/Win.
- Kontributor bisa menambah vendor baru dengan menyalin `laptux/vendors/_template/` tanpa mengubah inti.
- Pemelihara bisa mengerjakan vendor berikutnya dalam **paket kerja kecil yang mandiri**, kapan saja ada sisa kuota Claude Code sebelum reset mingguan (lihat §17).

## 3. Di luar cakupan v1

- Vendor selain Lenovo dan MSI. Semuanya masuk roadmap (§17), tetapi arsitektur v1 HARUS sudah siap untuk mereka.
- Fan curve berbasis software (loop yang terus berjalan). v1 hanya memakai mode kipas yang disediakan firmware.
- Efek RGB keyboard dan pencahayaan per tombol.
- Overclock, undervolt, dan pengaturan TDP manual.
- Memasang atau membangun modul kernel (DKMS) dari dalam aplikasi.
- Paket Flatpak dan Snap, karena helper root, polkit, dan unit systemd harus terpasang di host.
- Windows dan macOS.
- Daemon sistem permanen (D-Bus system service).

## 4. Profil proyek

- **Platform target:** Linux desktop x86_64 dengan systemd dan polkit.
- **Distro yang didukung:** sama seperti repo saat ini (Ubuntu 24.04+, Debian 13+, Fedora versi yang masih didukung, openSUSE Tumbleweed, Arch, dan turunannya seperti Linux Mint, Pop!_OS, AnduinOS, CachyOS, EndeavourOS, Manjaro).
- **Hardware uji milik pemelihara:** laptop MSI (tipe persis dicatat di Fase 0) dan Lenovo IdeaPad Gaming 3. Keduanya akan dipasangi AnduinOS 2.0 LTS (basis Ubuntu 26.04 LTS, kernel 7.0, GNOME 50).
- **Pemelihara:** satu orang, menguasai Python. Kontributor komunitas diharapkan.
- **Umur proyek:** jangka panjang. Jumlah vendor bertambah bertahap.
- **Server:** tidak ada. Aplikasi lokal, tanpa backend dan tanpa cloud.
- **Anggaran token AI:** Ultra. Fase boleh besar, dan paket roadmap boleh dikerjakan paralel di beberapa worktree. `CLAUDE.md` tetap ringkas supaya konteks hemat.

## 5. Lingkungan pengembangan

Proyek ini aplikasi Linux, tetapi pemelihara bekerja dari Windows. Pembagiannya: **file diedit dari Windows, semua perintah Linux dijalankan di WSL2.**

- **Host:** Windows 11 (laptop MSI). Claude Code berjalan **native di Windows** dan dimulai dari **Orca IDE** (worktree per fitur). Perintah di spec ini ditulis untuk PowerShell.
- **Lokasi repo:** filesystem Windows, di `$HOME\projects\laptux`, bersama proyek lain pemelihara (dipindah dari `$HOME\src\laptux` pada 3 Desember 2026). Repo didaftarkan sebagai project Orca dengan path Windows ini, sehingga worktree paralel memakai path Windows biasa.
- **Perintah Linux** (test, lint, typecheck, build paket, GUI demo) HARUS dijalankan di distro WSL2 `Ubuntu-26.04` lewat wrapper `tools/wsl.ps1`, karena kode memakai PyGObject, path Linux, polkit, dan systemd. Contoh: `powershell -NoProfile -ExecutionPolicy Bypass -File tools/wsl.ps1 make test`. Wrapper selalu menyebut distro secara eksplisit karena PC ini juga punya distro `docker-desktop`.
- **Cek lingkungan di awal setiap sesi:** `wsl -l -v` menampilkan `Ubuntu-26.04` dengan VERSION 2, dan `tools/wsl.ps1 uname -s` bernilai `Linux`. Sebelum wrapper ada di repo, pakai `wsl -d Ubuntu-26.04 --exec uname -s`. Bila salah satu gagal, agent berhenti dan memberi tahu pemelihara.
- **Line ending:** repo di-clone dengan `git clone -c core.autocrlf=false -c core.eol=lf`, dan HARUS punya `.gitattributes` dengan `* text=auto eol=lf` plus aturan `binary` untuk gambar dan arsip. Alasannya, script shell, unit systemd, aturan polkit, dan file `.desktop` rusak bila memakai CRLF.
- **Bit eksekusi:** Git for Windows tidak membaca bit eksekusi dari filesystem. File yang harus executable (isi `bin/`, helper, script) HARUS ditandai dengan `git add --chmod=+x <file>`. CI HARUS memeriksa mode file ini (§15).
- **Build paket:** dari WSL, file di `/mnt/c` selalu berizin 777 dan `chmod` tidak berpengaruh, sehingga `dpkg-deb` menolak membangun paket di sana. Target build paket HARUS menyalin source ke direktori di filesystem WSL (`~/.cache/laptux-build/`) sebelum membangun. Test, lint, dan typecheck BOLEH berjalan langsung dari `/mnt/c`.
- **Python di WSL:** dependensi sistem (PyGObject, GTK 4, libadwaita, `make`, `dpkg-dev`) dipasang lewat apt, dengan daftar diambil dari `install.sh` repo. Tool pengembangan (test runner, Ruff, mypy) dipasang di venv `~/.venvs/laptux` yang dibuat dengan `--system-site-packages`, supaya PyGObject dari apt tetap terlihat. Target `make` HARUS memakai venv lewat variabel `VENV ?= $(HOME)/.venvs/laptux`, sehingga kontributor di Linux bisa menggantinya.
- **Sysfs:** WSL2 tidak punya sysfs laptop asli. Semua pengujian memakai **fixture sysfs** (§15).
- **GUI:** BOLEH dicoba lewat WSLg dalam mode demo (`tools/wsl.ps1 make demo`; nama target ditetapkan di Fase 0). Uji hardware asli hanya dilakukan di AnduinOS.
- **Model laptop MSI:** dibaca langsung di PowerShell dengan `Get-CimInstance Win32_ComputerSystemProduct | Select-Object Vendor,Name,Version` dan `Get-CimInstance Win32_BIOS | Select-Object SMBIOSBIOSVersion`. Nomor seri TIDAK BOLEH dicatat di mana pun.
- **GitHub:** `git` dan `gh` versi Windows. Bila `gh` belum ada, agent meminta pemelihara menjalankan `winget install GitHub.cli`. Bila `gh auth status` gagal, agent meminta pemelihara menjalankan `gh auth login` sendiri.
- **`sudo` di WSL:** agent menuliskan perintahnya dan meminta pemelihara menjalankannya di terminal Ubuntu (`wsl -d Ubuntu-26.04`).

## 6. Stack

| Lapisan | Pilihan | Versi | Alasan singkat |
|---|---|---|---|
| Bahasa | Python | minimum **3.11** (Fase 0: distro target paling tua memakai 3.12); CI menguji 3.11 sampai 3.15 | Dikuasai pemelihara dan kodenya sudah ada; 3.11 menyediakan `tomllib` untuk data perangkat |
| GUI | GTK 4 + libadwaita via PyGObject | minimum mengikuti repo saat ini (libadwaita ≥ 1.4) | Native GNOME/AnduinOS, sudah dipakai |
| CLI | `laptux`, hanya stdlib Python | — | Bisa dipakai tanpa GUI dan di server tanpa layar |
| Hak akses | pkexec + polkit + helper root | — | Pola yang sudah ada, tanpa daemon root |
| Persistensi | unit systemd untuk restore saat boot dan resume | — | Tanpa proses latar belakang permanen |
| Data perangkat | file TOML per vendor | — | Kontributor bisa menambah model tanpa menulis Python; mendukung komentar |
| Test | framework test yang sudah dipakai repo | — | Konsisten dengan kode yang ada |
| Lint dan format | tool yang sudah dipakai repo; bila belum ada, tambahkan Ruff (format + lint) | versi stabil terbaru saat implementasi | Satu tool cepat untuk keduanya |
| Pengecekan tipe | type hints + mypy untuk `core`, `backends`, `vendors`, `helper`, `cli` | versi stabil terbaru saat implementasi | Kesalahan agent tertangkap sebelum runtime; `ui` dikecualikan karena stub PyGObject terbatas |
| Paket | deb, RPM, PKGBUILD (yang sudah ada) | — | Distribusi native yang bisa memasang helper dan polkit |
| CI | GitHub Actions, memperbarui workflow yang ada | — | Repo di GitHub |
| Kualitas desain | GNOME Human Interface Guidelines + widget libadwaita | — | UI GTK, bukan web, sehingga Impeccable tidak dipakai |
| Jembatan Windows → Linux | `tools/wsl.ps1` (kompatibel Windows PowerShell 5.1) | — | Agent jalan di Windows dari Orca; semua perintah Linux dieksekusi di WSL2 |

Versi minimum yang dipakai repo saat ini HARUS dicatat di `docs/AUDIT.md` pada Fase 0.

## 7. Identitas

| Hal | Nilai |
|---|---|
| Nama tampilan | Laptux, dengan tagline "Laptux — laptop control center for Linux" |
| Repo GitHub | `aangandhika/laptux` |
| Paket Python | `laptux` |
| Perintah GUI | `laptux-gui` (dijalankan dari file .desktop) |
| CLI | `laptux` |
| App ID dan nama D-Bus | `io.github.aangandhika.Laptux` |
| Helper | `/usr/libexec/laptux/laptux-helper` |
| Aturan polkit | `/etc/polkit-1/rules.d/50-laptux.rules` |
| Action polkit | `io.github.aangandhika.Laptux.helper` |
| Konfigurasi UI | `~/.config/laptux/ui.json` |
| State | `/var/lib/laptux/state.json` |
| Unit systemd | `laptux-restore.service`, `laptux-shutdown.service`, dan hook `system-sleep/laptux` |
| Domain gettext | `laptux` |
| Environment variable | prefiks `LAPTUX_` |
| Paket distro | `laptux` |

Aturan identitas:
- Semua teks publik (kode, dokumentasi, paket, metadata, deskripsi dan topics repo) hanya memakai nama Laptux.
- Kode yang memang khusus Lenovo (backend `ideapad_laptop`, `thinkpad_acpi`, `lenovo-wmi-gamezone`, label "Conservation mode") tetap memakai nama Lenovo. Kode itu dipindah ke `laptux/vendors/lenovo/`.
- Ikon dan logo tidak boleh memakai unsur merek vendor, dan logo vendor tidak boleh dipakai di aplikasi.
- Ikon adalah desain orisinal pilihan pemelihara di Fase 1: laptop cerah yang layarnya menampilkan kepala pinguin dari samping di atas sebuah slider. Ikon tidak menyalin gambar Tux.
- Screenshot di README, README.id.md, dan metainfo dibuat otomatis dengan `make screenshots` (`tools/screenshots.py`: GUI mode demo di Xvfb). Semuanya diambil ulang setelah Fase 1 (keputusan pemelihara 3 Desember 2026), lalu sekali lagi di Fase 5 setelah UI Fase 2–4 selesai.
- Topics repo dan keyword aplikasi menyebut merek laptop dan aplikasi vendor yang digantikan Laptux, seperti Lenovo Vantage, MSI Center, Armoury Crate, OMEN Gaming Hub, dan PredatorSense. GitHub membatasi topics maksimal 20.
- Per 3 Desember 2026 belum ada repo GitHub bernama persis `laptux`, dan nama `laptux` masih kosong di PyPI. Fase 0 HARUS mengecek AUR, Debian/Ubuntu, dan Fedora. Bila ada paket distro bernama `laptux`, agent berhenti dan bertanya ke pemelihara.

## 8. Arsitektur dan struktur repo

Prinsip: aplikasi disusun **per kemampuan (capability), bukan per merek**. Kernel Linux sudah menyeragamkan banyak fitur laptop lewat class sysfs standar. Backend generic memberi fitur dasar ke banyak merek sekaligus, dan plugin vendor hanya mengisi fitur tambahan.

```
laptux/
  core/              # model fitur, registry, probe kapabilitas, state, config, SysfsRoot
  backends/generic/  # interface kernel standar dan layanan sistem
  vendors/
    _template/       # titik awal vendor baru
    lenovo/
    msi/
  helper/            # helper root yang dipanggil lewat pkexec
  cli/               # CLI laptux
  ui/                # GTK 4 + libadwaita
bin/  data/  po/  packaging/  tools/      # tetap seperti sekarang, isinya disesuaikan
tools/wsl.ps1      # wrapper perintah Linux untuk host Windows (§5)
docs/
  AUDIT.md           # hasil Fase 0
  HANDOFF.md         # catatan serah terima antar sesi agent
  vendors/<vendor>.md
  hardware/          # laporan uji hardware asli, tanpa nomor seri
  roadmap/README.md
  roadmap/packages/<ID>.md
  testing/manual-checklist.md
tests/
  fixtures/sysfs/<vendor>/<nama-fixture>/   # manifest.toml + tree.toml (pohon sysfs tersimpan sebagai teks)
SPEC.md  CLAUDE.md  .mcp.json  .claude/skills/  .gitattributes
```

Aturan registry:
- Untuk setiap fitur, registry mencoba backend **plugin vendor yang cocok lebih dulu, lalu backend generic**, dan memakai backend pertama yang berfungsi. Backend vendor lebih spesifik, misalnya mode daya tambahan Legion lewat `lenovo-wmi-gamezone`.
- Semua akses sysfs HARUS lewat satu abstraksi `SysfsRoot` di `core`, supaya test dan mode demo bisa memakai fixture.
- Plugin vendor HANYA BOLEH mengimpor dari `core` dan `backends.generic`, tidak dari vendor lain. Aturan ini membuat paket vendor bisa dikerjakan paralel di worktree berbeda tanpa konflik.

## 9. Model fitur dan kontrak plugin vendor

### ID fitur
ID fitur netral vendor dengan format `<area>.<nama>`. Daftar awal v1:

`power.profile`, `battery.charge_start_threshold`, `battery.charge_end_threshold`, `battery.charge_mode`, `battery.charge_behaviour`, `fan.mode`, `fan.boost`, `keyboard.backlight`, `keyboard.fn_lock`, `keyboard.fn_win_swap`, `camera.power`, `usb.always_on`, `input.touchpad`, `audio.mic_mute`, `gpu.mode`, `gpu.telemetry`, `firmware.updates`, `sensors.temperature`, `sensors.fan_speed`.

Fase 0 HARUS memetakan setiap fitur yang sudah ada ke ID ini di `docs/AUDIT.md`. Fitur yang tidak cocok mendapat ID baru dengan pola yang sama.

ID yang ditambahkan lewat paket roadmap: `power.on_lid_open` (laptop menyala saat lid dibuka) dan `privacy.block_recording` (memblokir kamera dan mikrofon sekaligus), keduanya dari PK-V01 (Samsung Galaxy Book); `fan.cpu_boost` dan `fan.gpu_boost` dari PK-V03 (Dell).

`fan.boost` tetap saklar on/off: kipas berputar maksimum atau kembali ke firmware (MSI Cooler Boost, HP). Tambahan kecepatan bertingkat per kipas memakai `fan.cpu_boost` (kipas CPU) dan `fan.gpu_boost` (kipas GPU), bertipe `int` 0–100 persen: 0 berarti kurva firmware apa adanya, 100 berarti kecepatan penuh. Satu ID mencakup semua kipas dengan peran yang sama menurut label driver dan menulis nilai yang sama ke semuanya. Pembagian per peran dipakai karena ID fitur tetap dan tidak bernomor, sedangkan jumlah kipas berbeda per model. Kipas dengan peran lain tidak diatur.

Kurva kipas (PK-X04, keputusan §16) memakai `fan.cpu_curve`, `fan.gpu_curve`, dan `fan.mid_curve` (kipas tengah di sebagian laptop ASUS), bertipe `curve` (`laptux/core/curves.py`). Nilainya `firmware` (kurva bawaan firmware) atau titik `SUHU:KECEPATAN` dipisah koma, misalnya `30:0,40:10,50:20,60:35,70:50,80:70,90:90,100:100`, dengan suhu dalam °C dan kecepatan dalam persen. Bentuk teks yang sama dipakai CLI, helper, dan `state.json`. Feature dan helper HARUS menolak kurva yang:
- jumlah titiknya tidak sama dengan yang diterima hardware;
- suhunya di luar 0–120 °C atau kecepatannya di luar 0–100 %;
- suhu atau kecepatannya turun dari satu titik ke titik berikutnya;
- di bawah batas bawah: mulai 80 °C kipas minimal 20 %, mulai 90 °C minimal 40 %. Kecepatan pada suatu suhu dihitung dari titik terakhir pada atau di bawah suhu itu, dan 0 di bawah titik pertama.

Menulis `power.profile` mematikan kurva custom di sebagian firmware, jadi kurva ditulis setelah mode daya, dan kurva yang tersimpan ditulis ulang setelah Laptux mengganti mode daya (`REAPPLY_AFTER` di `laptux/core/model.py`).

Setiap definisi fitur memuat: `id`, tipe nilai (`enum`, `bool`, `int` dengan rentang, `curve`, `readonly`), label dan deskripsi yang bisa diterjemahkan, `persistent` (dipulihkan saat boot dan resume), `needs_root`, dan `tier`.

### Tier dan tingkat dukungan
- `tier = "stable"`: memakai interface kernel mainline. Tampil secara default.
- `tier = "experimental"`: memakai atribut khusus modul out-of-tree. Hanya tampil bila pengguna menyalakan "Fitur eksperimental" di Preferensi.
- Tier ditentukan oleh interface yang dipakai aplikasi, bukan oleh asal driver-nya. Atribut standar kernel (misalnya `charge_control_*_threshold` di `power_supply`) tetap `stable` walaupun yang menyediakannya modul out-of-tree. Atribut yang hanya ada di modul out-of-tree (misalnya `/sys/devices/platform/msi-ec/*`) selalu `experimental`.
- `support = "verified"`: sudah diuji di hardware asli dan tercatat di `docs/hardware/`. Selain itu `support = "unverified"`. Vendor atau model TIDAK BOLEH ditandai `verified` hanya berdasarkan fixture.

### Kontrak plugin vendor
Setiap folder `laptux/vendors/<id>/` HARUS berisi:
- Metadata `VENDOR`: `id`, nama tampilan, pencocokan DMI (`sys_vendor`), modul kernel yang dipakai, kernel minimum.
- `backends`: pemetaan ID fitur ke kelas backend.
- `write_manifest`: daftar penulisan yang boleh dilakukan helper, berisi ID fitur, lokasi dasar driver di `/sys`, nama atribut, dan aturan validasi. Helper hanya menulis apa yang ada di manifest generic dan manifest vendor yang terpasang.
- `devices.toml`: quirk per model (pencocokan `product_name`, `product_version`, `board_name`), misalnya mematikan fitur, mengganti label, atau mencatat keterbatasan yang diketahui.
- Label vendor BOLEH menimpa label generic, misalnya "Conservation mode" untuk Lenovo pada `battery.charge_mode`.
- Pendamping wajib: `docs/vendors/<id>.md`, minimal satu fixture, dan test.

## 10. Keamanan helper root

- Pemanggil HANYA mengirim ID fitur dan nilai. Helper menentukan path sysfs sendiri dari manifest dan hasil probe langsung di `/sys`, karena path dari pemanggil bisa diarahkan ke file sensitif.
- Pemanggil BOLEH menambahkan flag `--experimental` (sejak Fase 4) supaya helper memilih backend dengan aturan yang sama seperti UI atau CLI saat fitur eksperimental menyala. Flag ini tidak menambah path atau nilai yang boleh ditulis, karena backend dari tier mana pun tetap terikat manifest yang sama. Restore saat boot tidak pernah memakai flag ini, dan fitur eksperimental tidak pernah `persistent`.
- Helper HARUS menolak path yang hasil `realpath`-nya keluar dari `/sys`.
- Nilai `enum` HARUS divalidasi terhadap pilihan yang dibaca dari hardware. Nilai angka divalidasi terhadap rentang di manifest. Threshold baterai berupa integer 0–100 dengan start < end.
- Helper HARUS dijalankan dengan Python mode terisolasi (`-I`), hanya memuat plugin dari direktori paket yang terpasang (milik root), dan mengabaikan semua environment variable termasuk `LAPTUX_SYSFS_ROOT`.
- Tidak ada `shell=True`. Tool eksternal dipanggil dengan path absolut dan argumen berupa list.
- Dilarang: menulis langsung ke embedded controller (misalnya `/sys/kernel/debug/ec/*` atau atribut debug seperti `ec_set`), `acpi_call`, MSR atau undervolt, serta memuat atau membangun modul kernel. Alasannya, salah tulis bisa merusak hardware atau membuat sistem tidak bisa boot.
- Semantik kebijakan polkit TIDAK BOLEH lebih longgar daripada yang dipakai repo saat ini.
- Setiap penolakan di atas HARUS punya test.

## 11. Kebutuhan fungsional v1

### 11.1 Backend generic
- **Mode daya (`power.profile`):** lewat D-Bus power-profiles-daemon atau tuned-ppd bila salah satunya aktif, seperti perilaku sekarang, supaya tidak ada dua program yang berebut menulis. Bila tidak ada, pakai `/sys/firmware/acpi/platform_profile` dan `platform_profile_choices`. Handler per driver di `/sys/class/platform-profile/platform-profile-*/` ditampilkan di Diagnostik.
- **Baterai:** `/sys/class/power_supply/BAT*/` dengan atribut `charge_control_start_threshold`, `charge_control_end_threshold`, `charge_types`, dan `charge_behaviour`. Hanya atribut yang ada yang ditampilkan, dan pilihan nilainya dibaca dari hardware.
- **Backlight keyboard:** lewat UPower (D-Bus `KbdBacklight`) tanpa root. Bila tidak tersedia, pakai `/sys/class/leds/*::kbd_backlight` lewat helper.
- **Sensor:** hwmon baca-saja (`temp*_input`, `fan*_input`). Diperbarui tiap 2 detik saat jendela terlihat, dan berhenti saat jendela disembunyikan.
- **Fitur lintas vendor yang sudah ada** (touchpad, mic mute, GPU dan prime-select, telemetri NVIDIA, fwupd) dipindah ke `backends/generic/` tanpa perubahan perilaku.
- **Diagnostik:** daftar driver yang terdeteksi, DMI tanpa nomor seri, backend yang terpilih untuk setiap fitur, dan alasan backend lain tidak tersedia.

### 11.2 Lenovo
- Semua fitur Lenovo yang sudah ada (Conservation mode, Rapid Charge, threshold dan charge behaviour ThinkPad, mode daya termasuk mode tambahan Legion, Fn Lock, Always-on USB, power kamera, mode kipas, backlight keyboard, touchpad, mic mute, GPU) HARUS tetap berfungsi lewat arsitektur baru. Daftar persisnya diambil dari `docs/AUDIT.md`.
- Driver: `ideapad_laptop`, `thinkpad_acpi`, `lenovo-wmi-gamezone`, dengan aturan yang sama seperti sekarang (tanpa modul tambahan, tanpa `acpi_call`, tanpa path ACPI yang di-hardcode).

### 11.3 MSI
- Pencocokan DMI: `sys_vendor` = `Micro-Star International Co., Ltd.` (string ini diverifikasi di Fase 0).
- Driver msi-ec **tidak** mengenali model lewat DMI, melainkan lewat versi firmware embedded controller (EC). Daftar firmware yang didukung ada di discussion #277 repo BeardOverflow/msi-ec (kini dialihkan ke MControlSuite/msi-ec) dan di file `msi-ec.c`.
- **Stable:** batas pengisian baterai lewat backend generic `power_supply`. Kernel mainline ≥ 6.4 sudah memuat bagian msi-ec ini. Fitur ini tetap `stable` walaupun atributnya disediakan msi-ec versi DKMS (§9).
- **Experimental:** hanya bila atributnya ada di `/sys/devices/platform/msi-ec/` (yang menandakan versi DKMS) **dan** fitur eksperimental dinyalakan:
  - `shift_mode` → `power.profile`
  - `fan_mode` → `fan.mode`
  - `cooler_boost` → `fan.boost`
  - `webcam` → `camera.power`
  - `fn_key` / `win_key` → `keyboard.fn_win_swap`
  - `fw_version` → ditampilkan di Diagnostik
  - Pilihan nilai HARUS dibaca dari atribut daftar pilihan bila driver menyediakannya. Bila tidak, pakai daftar di dokumentasi msi-ec yang diverifikasi saat implementasi.
- Bila laptop terdeteksi MSI tetapi `/sys/devices/platform/msi-ec` tidak ada, tampilkan kartu info: driver belum dimuat atau firmware EC belum didukung, dengan tautan ke `docs/vendors/msi.md`. Dokumen itu menjelaskan beda mainline dan DKMS, cara mengecek firmware EC, dan tautan daftar dukungan. Aplikasi TIDAK memasang DKMS.
- Bila MControlCenter terpasang, tampilkan peringatan bahwa kedua aplikasi menulis atribut yang sama.
- **Ditemukan di Fase 4:** msi-ec (mainline dan DKMS) menyimpan satu nilai di EC, sehingga start threshold selalu stop − 10. Plugin MSI menyembunyikan `battery.charge_start_threshold` (`DISABLE`) dan hanya menawarkan stop threshold (10–100). msi-ec mainline tidak membuat `/sys/devices/platform/msi-ec`, jadi kartu info membedakan tiga keadaan: driver tidak dimuat, driver mainline (hanya threshold), dan driver DKMS yang tidak mengenali firmware EC.
- **Katana GF66 12UE** (laptop uji pemelihara, board MS-1583) kemungkinan memakai EC `1583EMS1.111`, yang tidak dikenali msi-ec mainline. Model ini butuh msi-ec versi DKMS, bahkan untuk batas pengisian baterai. `docs/vendors/msi.md` dan `docs/hardware/msi.md` HARUS mencatat ini, beserta tautan upstream dan cara mengecek `fw_version`. Status model ini `unverified` sampai dites di AnduinOS. Aplikasi tetap tidak memasang DKMS.

### 11.4 CLI `laptux`
- `laptux --help` dan `laptux --version` HARUS berjalan tanpa memuat GTK, karena CLI dipakai juga di sistem tanpa layar. GUI dijalankan lewat perintah terpisah `laptux-gui`.
- Subperintah yang sudah ada dipertahankan dengan nama baru.
- Subperintah yang HARUS ada: `status`, `list` (fitur, backend, tier), `get <fitur>`, `set <fitur> <nilai>` (lewat helper bila butuh root), dan `report`.
- `status`, `list`, dan `report` mendukung `--json`.
- `laptux bios [--json] [CARI]` (PK-X01) menampilkan pengaturan BIOS dari `/sys/class/firmware-attributes`, hanya dibaca. `authentication/` tidak pernah dibaca, dan pengaturan yang namanya mirip password, nomor seri, asset tag, ownership tag, UUID, atau CT number dilewati, juga di `report --capture`. Menulis pengaturan BIOS butuh keputusan tersendiri di SPEC.md dulu.
- `laptux report --capture <dir>` membuat arsip `.tar.gz` berisi daftar putih path sysfs (DMI tanpa nomor seri, `power_supply/BAT*`, platform-profile, LED `kbd_backlight`, nama dan nilai hwmon, perangkat platform dari driver yang dikenal) beserta `manifest.toml`. Arsip ini HARUS tidak memuat `product_serial`, `board_serial`, `chassis_serial`, `product_uuid`, maupun alamat MAC. Pengguna diminta memeriksa isinya sebelum melampirkannya ke issue.

### 11.5 GUI
- Halaman dikelompokkan per area: Daya, Baterai, Keyboard & Input, Grafis, Firmware, Diagnostik. Hanya fitur yang tersedia yang ditampilkan.
- Badge "Eksperimental" pada fitur tier eksperimental. Toggle "Fitur eksperimental" di Preferensi menampilkan dialog peringatan sebelum aktif.
- Perubahan yang bisa membuat pengguna kehilangan kursor (touchpad dimatikan, `Feature.takes_away_pointer()`) menampilkan dialog "Keep this change?" dengan hitung mundur 15 detik. Tanpa jawaban, atau dengan Enter dan Escape, nilai lama dipulihkan; hanya "Keep Change" mempertahankannya. Laptop tanpa mouse tidak boleh terkunci tanpa jalan kembali.
- Mode demo memilih salah satu fixture. Laptop simulasi lama dikonversi menjadi fixture.
- 9 tema dan bahasa yang sudah ada dipertahankan.

### 11.6 Restore
- Unit systemd memulihkan fitur `persistent` dari `state.json` saat boot dan setelah resume.
- Fitur yang tidak tersedia dilewati dan dicatat ke journal. Unit tidak gagal hanya karena satu fitur gagal.
- **Isi penuh saat laptop mati** (PK-X13, `laptux/core/offcharge.py`). Mode pengisian seperti Conservation mode disimpan firmware dan tetap berlaku saat laptop mati. Di Windows, pengguna harus mematikannya sebelum shutdown supaya baterai penuh. Pengaturan ini (default mati, `state.json` → `full_charge_off`) membuat helper mengangkat batasnya hanya saat sistem power off. Pengguna yang ingin batasnya tetap berlaku saat laptop mati cukup membiarkannya mati. Sebelum pengaturan ini menyala, GUI menampilkan peringatan yang menjelaskan cara kerjanya dan risikonya (hanya saat shutdown; baterai yang lama di 100% lebih cepat aus; dual boot; tombol power ditahan atau listrik padam), dan pengaturan baru menyala setelah pengguna memilih "Turn On".
  - `laptux-shutdown.service` aktif sejak boot tanpa proses. Perintah stop-nya, `laptux-helper shutdown`, berjalan saat shutdown, sebelum mount dilepas.
  - Helper hanya bertindak bila ada job start untuk `poweroff.target` (`systemctl list-jobs`). Reboot, halt, dan suspend tidak mengubah apa pun.
  - Bila `battery.charge_mode` sedang membatasi (`conservation`, `adaptive`, `custom`, `bypass`) dan firmware menawarkan `standard`, helper lebih dulu mencatat nilainya di `state.json` → `lifted`, lalu menulis `standard`.
  - Restore berikutnya memasang kembali nilai di `lifted` dan menghapusnya, walaupun restore pengaturan tersimpan dimatikan. Nilai yang fiturnya belum ada di mesin ini tetap disimpan untuk boot berikutnya. Nilai yang diubah pengguna lewat `set` menggantikan nilai di `lifted`.
  - Batas start/stop tidak diangkat: batas start di atas level baterai membuat baterai tetap tidak mengisi, dan belum ada laporan hardware soal perilaku tiap firmware.

### 11.7 Kontribusi perangkat
- Issue form GitHub "Device support request" yang meminta output `laptux report --json` dan, opsional, arsip `--capture`.

## 12. Kebutuhan non-fungsional

- **Keamanan:** §10.
- **Privasi:** tidak ada telemetri. Koneksi jaringan hanya lewat fwupd (seperti sekarang) dan tautan yang diklik pengguna.
- **Kinerja:** probe semua fitur pada fixture selesai ≤ 300 ms (dicek di test). Tidak ada proses latar belakang baru selain tray yang sudah ada.
- **Keandalan:** atribut yang hilang membuat fitur disembunyikan, bukan crash. Bila penulisan gagal, UI menampilkan pesan berisi nama fitur dan alasan dari kernel, lalu kembali ke nilai yang dibaca ulang dari hardware.
- **Kompatibilitas kernel:** backend generic tidak punya syarat kernel minimum. Plugin vendor mencatat kernel minimum di metadata.

## 13. Konfigurasi

| Nama | Default | Keterangan |
|---|---|---|
| `LAPTUX_SYSFS_ROOT` | tidak diset | Root sysfs alternatif untuk test dan mode demo. Diabaikan oleh helper dan saat proses berjalan sebagai root. |
| Variabel mode demo yang sudah ada | sama seperti sekarang | Prefiks diganti menjadi `LAPTUX_`. |
| `ui.json` → `experimental_features` | `false` | Menampilkan fitur tier eksperimental. |
| `ui.json` → tema, bahasa | sama seperti sekarang | — |
| `state.json` | — | Nilai tersimpan per ID fitur untuk restore (`settings`, `restore`), serta `full_charge_off` dan `lifted` untuk isi penuh saat laptop mati (§11.6). |

## 14. Antarmuka pengguna

- **Pendekatan layout:** desktop-first adaptif dengan breakpoint libadwaita, karena aplikasi dipakai di laptop. Lebar jendela minimum 360 px tetap bisa dipakai.
- **Gaya:** GNOME HIG dan widget libadwaita. Tidak ada komponen buatan sendiri bila libadwaita punya padanannya.
- **Bahasa:** string sumber dalam bahasa Inggris. Terjemahan bahasa Indonesia HARUS ada untuk setiap string baru. Bahasa lain yang sudah ada memakai fallback bahasa Inggris sampai diterjemahkan.
- **Gerbang terjemahan:**
  - Gerbang merge (CI): bahasa Inggris (bahasa sumber) dan Indonesia HARUS lengkap. CI gagal bila ada string Indonesia yang kurang.
  - 15 bahasa lain hanya mendapat laporan coverage yang tidak memblokir CI.
  - Gerbang rilis: semua bahasa dilengkapi sekaligus menjelang rilis (`make check-release`, dicek lagi oleh workflow rilis).
- **Contoh pesan error:** "Couldn't change Power mode: the driver rejected 'performance' (Invalid argument)." / "Gagal mengubah Mode daya: driver menolak 'performance' (Invalid argument)."
- **Peringatan eksperimental:** "These features use a driver that isn't part of the official kernel. They may be unstable on some models. Turn them on only if you understand the risk."
- **Disclaimer wajib** (dialog About dan README): "Laptux is an independent project and is not affiliated with, endorsed by, or sponsored by Lenovo, Micro-Star International (MSI), or any other laptop manufacturer. All trademarks belong to their respective owners."
- **Aksesibilitas:** semua kontrol punya label untuk screen reader, dan semua aksi bisa dilakukan dengan keyboard.

## 15. Pengujian

- Test unit per backend memakai fixture lewat `SysfsRoot`.
- Test helper untuk setiap penolakan di §10.
- Test registry: backend vendor dipilih sebelum generic, dan generic dipakai bila vendor tidak tersedia.
- Test paritas Lenovo: setiap fitur di `docs/AUDIT.md` bisa dibaca dan ditulis pada fixture yang sesuai.
- Test MSI: fixture mainline (hanya threshold) dan fixture DKMS (fitur tambahan muncul hanya bila `experimental_features = true`).
- Test CLI: snapshot output `--json` untuk `status` dan `list`. Test `report --capture` memastikan tidak ada nomor seri, UUID, atau MAC.
- Fixture v1: Lenovo IdeaPad, Lenovo ThinkPad, Lenovo Legion (dari data mode demo yang ada), MSI mainline, MSI DKMS, dan satu laptop "generic-only" (hanya `platform_profile`, `charge_control_end_threshold`, `kbd_backlight`).
- Pohon sysfs fixture disimpan sebagai teks di `tree.toml` (file, direktori kosong, symlink, nilai layanan D-Bus untuk mode demo), bukan sebagai file sungguhan, karena nama sysfs seperti `VPC2004:00` atau `platform::kbd_backlight` tidak bisa di-checkout Git di Windows. `laptux.core.fixtures.build()` membentuk pohonnya saat dipakai. Fixture juga dipasang ke direktori data aplikasi untuk mode demo.
- Fixture sintetis HARUS ditandai `synthetic = true` di `manifest.toml`. Setelah AnduinOS terpasang, fixture asli dari kedua laptop pemelihara ditambahkan lewat `laptux report --capture`.
- Checklist uji manual di `docs/testing/manual-checklist.md` untuk kedua laptop di AnduinOS 2.0.
- CI pada setiap push dan PR: lint, mypy, test di Python 3.11 sampai 3.15, cek terjemahan sesuai §14, build `.deb` di container Ubuntu 26.04, tes install dan uninstall `.deb` di container yang sama, hal yang sama untuk `.rpm` di container Fedora 45 dan paket Arch di container Arch Linux, cek bahwa tidak ada file teks ber-line-ending CRLF, dan cek bahwa file di `bin/` serta helper ber-mode `100755` di git.

## 16. Keputusan arsitektur

- **Tetap Python + GTK 4/libadwaita.** Alasan: pemelihara menguasai Python dan kodenya sudah ada. Ditolak: menulis ulang di Rust seperti asusctl, karena biayanya besar dan tidak memberi fitur baru.
- **Helper pkexec + unit restore, tanpa daemon sistem di v1.** Alasan: permukaan serangan dan proses latar tetap kecil. Ditolak: daemon root permanen. Ditinjau ulang di PK-X03 (5 Desember 2026): tetap berlaku untuk semua pengaturan, dengan satu pengecualian, yaitu service fan curve di bawah.
- **Isi penuh saat laptop mati lewat perintah stop unit yang aktif sejak boot, hanya saat power off** (PK-X13, 9 Desember 2026). Unit ini tanpa proses latar, jadi keputusan "tanpa daemon" di atas tetap berlaku. Ditolak: unit yang dipicu `poweroff.target`, karena saat itu mount seperti `/var` bisa sudah dilepas. Ditolak juga: mengangkat batas saat reboot, karena di laptop dual boot Windows berikutnya ikut mengisi penuh.
- **Disusun per kemampuan: backend generic + plugin vendor.** Ditolak: aplikasi terpisah per merek, karena kode duplikat dan perawatan berlipat.
- **Data perangkat TOML per vendor.** Ditolak: hardcode di Python, karena kontributor harus menulis kode. Ditolak juga satu file global, karena memicu konflik saat worktree paralel.
- **Fitur yang memakai atribut khusus modul out-of-tree hanya tier eksperimental, dan aplikasi tidak memasang modul kernel.** Atribut standar kernel tetap stable walaupun disediakan modul out-of-tree (§9). Ditolak: installer DKMS bawaan, karena berisiko dengan Secure Boot dan pembaruan kernel, dan menambah beban dukungan.
- **Tanpa Flatpak di v1.** Alasan: helper root, polkit, dan unit systemd harus dipasang di host.
- **ASUS (roadmap): backend D-Bus ke asusd dan supergfxd bila terpasang.** Ditolak: menulis sysfs ASUS sendiri ketika asusd aktif, karena dua program akan berebut menulis atribut yang sama.
- **Fan curve dalam dua tahap (PK-X03, kedua tahap disetujui pemelihara 5 Desember 2026).** Riset: `docs/research/fan-curves.md`.
  - **Tahap 1, tanpa daemon: kurva yang dijalankan firmware.** Titik kurva ditulis sekali lewat helper dengan aturan manifest dan validasi yang sama seperti pengaturan lain: kurva custom ASUS lewat `asus-wmi` (stable), atau lewat `xyz.ljones.FanCurves` bila asusd aktif, dan tabel kurva Gigabyte lewat gigabyte-laptop-wmi (eksperimental, setelah formatnya dicek). Kurva ASUS tanpa asusd adalah fitur `persistent`: unit restore memasangnya setelah mode daya saat boot dan setelah resume (§11.6), karena ganti mode daya mematikan kurva custom. Laptux HARUS menolak kurva yang suhunya atau kecepatannya turun, dan kurva di bawah batas bawah pada suhu tinggi. Kembali ke kurva firmware selalu bisa dengan satu klik.
  - **Tahap 2: service kecil untuk interface yang butuh loop** (HP mode manual, Acer, Framework, Lenovo `fanX_target`, ThinkPad). Service systemd ini hanya berjalan selama pengguna menyalakan kurva, bukan daemon permanen dan bukan service D-Bus. Ia membaca file kurva milik root yang ditulis helper setelah validasi, mencari kipas dan sensor dari manifest, dan tidak pernah menerima path dari pengguna. Model keamanannya:
    - `ExecStopPost=` mengembalikan setiap kipas ke firmware (`pwmN_enable` otomatis, `fanX_target` 0) setiap kali service berhenti, termasuk saat crash atau gagal start.
    - `WatchdogSec=` dengan ping `WATCHDOG=1`: loop yang macet dibunuh, kipas dikembalikan lewat `ExecStopPost=`, lalu `Restart=` menyalakannya lagi.
    - Sebelum suspend kipas kembali ke firmware; setelah resume service mulai dari awal.
    - Sensor yang gagal dibaca, suhu di atas batas, atau nilai yang tidak diterima driver mengembalikan kipas ke firmware dan menghentikan kontrol sampai pengguna menyalakan kurva lagi.
    - Di ThinkPad, watchdog `fan_watchdog` milik `thinkpad_acpi` dipasang.
    - Service menolak berjalan bila fancontrol, CoolerControl, NBFC, atau thinkfan aktif (§17, PK-X02).
  - **Ditolak:** daemon root permanen; menulis embedded controller langsung seperti NBFC (§10); loop di proses GUI atau tray, karena berhenti saat pengguna logout atau aplikasi crash; kurva di board HP tanpa laporan hardware.
  - **Paket lanjutan:** PK-X04 sampai PK-X12 (§17). Tahap 1 adalah PK-X04 sampai PK-X06, Tahap 2 adalah PK-X07 sampai PK-X12. Kurva di board HP (PK-X12) baru dikerjakan setelah ada laporan hardware dari board itu.

## 17. Roadmap vendor dan alur "sisa kuota mingguan"

### Alur kerja
1. Menjelang reset kuota mingguan, pemelihara mengecek sisa kuota (perintah `/usage` di Claude Code atau tampilan usage di Orca).
2. Pemelihara memilih paket sesuai sisa kuota. Ukuran: **S** ≈ satu sesi, **M** ≈ 2–3 sesi, **L** > 3 sesi.
3. Satu paket = satu worktree Orca = satu branch `pk/<id-huruf-kecil>-<slug>`. Pemelihara menjalankan `/lanjut-paket <ID>`. Paket vendor yang berbeda BOLEH berjalan paralel di worktree terpisah, karena plugin vendor terisolasi (§8). Saat paralel, ID paket HARUS ditulis eksplisit.
4. Agent membuat commit kecil setiap kali sebuah langkah lulus test, mencentang langkah di file paket, push, dan membuka draft PR. Setelah paket selesai dan semua check CI lulus, agent menandai PR ready lalu merge sendiri (§19).
5. Bila kuota hampir habis, pemelihara menjalankan `/simpan-progres`. Agent mencatat status, langkah berikutnya, dan cara verifikasi, lalu commit dan push.
6. Sesi berikutnya, kapan pun itu, melanjutkan dari bagian Log di file paket.

### Format file paket `docs/roadmap/packages/<ID>.md`
Frontmatter: `id`, `title`, `size` (S/M/L), `status` (`todo` / `in-progress` / `blocked` / `done`), `depends_on`. Bagian: Ruang lingkup, Sumber (tautan dokumentasi kernel dan kode driver untuk kernel target), Langkah (checklist; setiap langkah diakhiri test lulus dan commit), Kriteria selesai, Log sesi.

`docs/roadmap/README.md` hanya berisi indeks dan penjelasan alur, **tanpa kolom status**, supaya worktree paralel tidak bentrok. Status hanya ada di file paket masing-masing.

### Daftar paket setelah v1

| ID | Paket | Ukuran | Interface kernel atau sumber | Catatan |
|---|---|---|---|---|
| PK-V01 | Samsung Galaxy Book | S | `samsung-galaxybook`: platform_profile, `charge_control_end_threshold` (tanpa start), LED `kbd_backlight`, firmware-attributes | Hampir semua lewat generic; isinya data perangkat, label, dan fixture |
| PK-V02 | HP OMEN dan Victus | M | `hp-wmi`: platform_profile, hwmon `pwm1_enable`/`pwm*` (Victus S dan sebagian OMEN, kernel ≥ 7.0, per board ID) | Kontrol kipas manual tetap eksperimental sampai ada laporan hardware |
| PK-V03 | Dell Alienware dan seri G | M | `alienware-wmi`: platform_profile termasuk G-Mode, hwmon, `fan*_boost` 0–255 | — |
| PK-V04 | Acer Predator dan Nitro | M | `acer-wmi` (quirk `predator_v4`): platform_profile, hwmon; Linuwu-Sense sebagai eksperimental | — |
| PK-V05 | ASUS | M | Backend D-Bus asusd + supergfxd bila aktif; fallback generic (`asus-wmi`, `asus-armoury`) | Tidak menyaingi asusctl |
| PK-V06 | HP dan Dell lini bisnis | M | `hp-bioscfg`, `dell-wmi-sysman` lewat firmware-attributes | Bergantung pada PK-X01 |
| PK-V07 | Huawei dan Honor | S | `huawei-wmi` | Riset dulu |
| PK-V08 | Framework | S | ChromeOS EC (`cros_ec`) | Riset dulu |
| PK-V09 | Gigabyte dan AORUS | S | Belum diketahui | Spike riset; hasilnya laporan, bukan kode (selesai: `docs/research/gigabyte.md`) |
| PK-V10 | Gigabyte AERO dan AORUS | M | `gigabyte-laptop-wmi` (out-of-tree, DKMS): `charge_mode`/`charge_limit`, `fan_mode`, hwmon | Usulan dari PK-V09; semua pengaturan eksperimental, aplikasi tidak memasang modul |
| PK-X01 | Penampil firmware-attributes (BIOS) | M | `/sys/class/firmware-attributes/` | Baca-saja dulu |
| PK-X02 | Deteksi konflik tool lain | S | TLP, auto-cpufreq, asusd, supergfxd, MControlCenter | Peringatan di UI dan `laptux status` |
| PK-X03 | Fan curve software | L | Riset interface kipas dan ADR soal daemon | Selesai: `docs/research/fan-curves.md` dan keputusan di §16; kodenya di PK-X04 sampai PK-X12 |
| PK-X04 | Fan curve: model dan kurva firmware ASUS | M | `asus-wmi` hwmon `asus_custom_fan_curve` (`pwmN_auto_point*`, `pwmN_enable`); asusd `xyz.ljones.FanCurves` | Tahap 1 (§16): ID fitur dan format kurva, validasi di core dan helper, CLI, restore setelah mode daya |
| PK-X05 | Editor fan curve di GUI | M | — | Editor titik kurva, preset, kembali ke kurva firmware; bergantung pada PK-X04 |
| PK-X06 | Fan curve Gigabyte | S | gigabyte-laptop-wmi (out-of-tree): `fan_curve_index`/`fan_curve_data`, `fan_mode` 3 | Eksperimental; formatnya dicek dulu dari kode modul; bergantung pada PK-X04 |
| PK-X07 | Service fan curve | L | hwmon `pwmN`/`pwmN_enable` dan `fanN_target`; systemd `ExecStopPost=`, `WatchdogSec=`, `sd_notify` | Tahap 2 (§16) dengan model keamanannya; bergantung pada PK-X04 dan PK-X05 |
| PK-X08 | Fan curve di Framework | S | `cros_ec_hwmon`: `pwmN`, `pwmN_enable` | Bergantung pada PK-X07 |
| PK-X09 | Fan curve di Lenovo Legion | S | `lenovo-wmi-other`: `fanX_target`, `fanX_min`/`fanX_max` | Bergantung pada PK-X07 |
| PK-X10 | Fan curve di Acer Predator dan Nitro | S | `acer-wmi` (Linux 6.19+): `pwmN`, `pwmN_enable` | Bergantung pada PK-X07 |
| PK-X11 | Fan curve di ThinkPad | S | `thinkpad_acpi`: `pwm1`, `pwm1_enable`, `fan_watchdog`; opsi modul `fan_control=1` dipasang pengguna sendiri | Bergantung pada PK-X07 |
| PK-X12 | Fan curve di HP OMEN dan Victus | S | `hp-wmi`: `pwm1_enable` 1 dengan `pwm1`/`pwm2` (board dengan tabel kipas) | Eksperimental; baru dikerjakan setelah ada laporan hardware dari board Victus S atau OMEN; bergantung pada PK-X07 |
| PK-X13 | Isi penuh saat laptop mati | S | `power_supply` `charge_types` (dan `conservation_mode` lama) lewat `battery.charge_mode`; systemd `ExecStop=`, `systemctl list-jobs` | Diminta pemelihara setelah IdeaPad Gaming 3 verified (§11.6) |

Aturan paket vendor tanpa hardware:
- Sumber kebenaran adalah dokumentasi kernel (`docs.kernel.org/admin-guide/laptops/…`) dan kode driver untuk versi kernel target, dicek lewat Context7 atau web saat itu juga, bukan dari ingatan.
- Buat fixture sintetis (`synthetic = true`) dan tandai vendor `unverified`.
- Status vendor di README (tabel dukungan) HARUS menyebut tingkat dukungannya: verified, unverified, atau eksperimental.

## 18. Lingkungan vibe coding

- **Agent:** Claude Code native Windows di Orca IDE. Perintah Linux lewat `tools/wsl.ps1` (§5).
- **MCP:** hanya Context7 (dokumentasi PyGObject, GTK 4, libadwaita, dan tool test terbaru), dikonfigurasi di `.mcp.json` tanpa rahasia. GitHub diakses lewat `gh` CLI, tanpa GitHub MCP, supaya konteks tetap ringan.
- **Skill project:** `/lanjut-paket [ID]` dan `/simpan-progres` di `.claude/skills/`. Tanpa argumen, `/lanjut-paket` menampilkan tabel dari `tools/packages.py` (Fase 5), yang hanya membaca front matter file paket.
- **Urutan prioritas dokumen:** `SPEC.md` → file paket aktif → `docs/AUDIT.md` → `docs/HANDOFF.md`. Bila bertentangan, `SPEC.md` menang. Perubahan keputusan besar dilakukan di `SPEC.md` lebih dulu.
- **Bahasa:** agent melapor ke pemelihara dalam bahasa Indonesia. Kode, komentar, commit, PR, dan dokumentasi publik dalam bahasa Inggris. `README.id.md` diselaraskan dengan `README.md`. `SPEC.md` tetap dalam bahasa Indonesia.
- **Perintah standar:** target `make` yang sudah ada dicatat di Fase 0. Bila belum ada, tambahkan `make test`, `make lint`, `make typecheck`, dan `make deb`.

## 19. Alur git

- `main` selalu siap rilis.
- Satu branch dan satu PR per fase v1, misalnya `refactor/f2-core`, `refactor/f3-lenovo-plugin`, `feat/f4-msi`, `docs/f5-roadmap`.
- Commit memakai Conventional Commits dalam bahasa Inggris. Commit kecil, dan setiap commit lulus test.
- Agent push branch dan membuka PR lewat `gh`. Setelah semua check CI di commit head PR lulus, agent BOLEH merge PR-nya sendiri ke `main` dengan rebase merge (`gh pr merge --rebase --delete-branch --match-head-commit <sha>`). Ini izin tetap dari pemelihara sejak 3 Desember 2026.
- Checkpoint yang butuh pemelihara tetap berlaku, misalnya persetujuan sebelum fase v1 berikutnya.
- Agent TIDAK BOLEH force-push ke `main` atau menghapus branch orang lain.
- Mengganti nama atau menghapus repo GitHub HANYA dilakukan setelah pemelihara menjawab "ya" secara eksplisit di sesi itu.
- Git for Windows dengan `core.autocrlf=false` di repo ini. File executable baru ditandai dengan `git add --chmod=+x`.
- Tag rilis dibuat oleh pemelihara.
- Setiap commit lewat pemindai rahasia: hook `pre-commit` dari `lefthook.yml` menjalankan gitleaks atas perubahan yang di-stage, dan job CI "Secret scan" memindai semua commit. Temuan tidak pernah dilewati dengan `--no-verify` atau `LEFTHOOK=0`: rahasianya dikeluarkan dari commit, dan dicabut bila sempat terkirim (pemelihara, 20 Desember 2026, standar dev lintas perangkat).

## 20. Deliverable

1. `docs/AUDIT.md`.
2. Identitas lengkap sesuai §7 di kode, packaging, CHANGELOG, README, README.id.md, deskripsi repo, dan topics repo.
3. Inti baru (`core`, `backends/generic`, `helper`, `cli`) beserta test.
4. Plugin Lenovo dengan paritas penuh dan fixture-nya.
5. Plugin MSI, fixture-nya, dan `docs/vendors/msi.md`.
6. `laptux report` dan issue form "Device support request".
7. `vendors/_template/`, `docs/vendors/_template.md`, dan bagian "Adding a vendor" di CONTRIBUTING.md.
8. `docs/roadmap/README.md` dan file paket PK-V01 sampai PK-X03.
9. `CLAUDE.md`, `.mcp.json`, dan `.claude/skills/` dari kit. Setiap perubahan aturan di file-file ini HARUS juga dicatat di `SPEC.md`.
10. `docs/HANDOFF.md`, `docs/testing/manual-checklist.md`, dan `docs/hardware/msi.md` (model dan versi BIOS, tanpa nomor seri).
11. Workflow CI yang diperbarui.
12. `.gitattributes`, `tools/wsl.ps1`, dan target `make` yang memakai venv serta direktori build di filesystem WSL (§5).

## 21. Kriteria selesai v1

- [x] Kode, paket, metadata, dan dokumentasi memakai identitas §7.
- [x] Setiap fitur Lenovo di `docs/AUDIT.md` punya test yang lulus pada fixture (`tests/test_lenovo_parity.py`).
- [x] Fixture generic-only menampilkan `power.profile`, `battery.charge_end_threshold`, dan `keyboard.backlight` tanpa plugin vendor (`tests/test_features.py`).
- [x] Fixture MSI mainline hanya menampilkan threshold. Fixture MSI DKMS menampilkan fitur tambahan hanya bila `experimental_features = true` (`tests/test_msi.py`).
- [x] Test helper membuktikan penolakan untuk: fitur tidak dikenal, nilai di luar rentang, start ≥ end, nilai berbentuk path, nilai di luar pilihan hardware, serta bahwa `LAPTUX_SYSFS_ROOT` diabaikan (`tests/test_helper.py`).
- [x] Arsip `laptux report --capture` terbukti tidak memuat nomor seri, UUID, atau MAC (`tests/test_report.py`).
- [x] Probe semua fitur pada fixture ≤ 300 ms (`tests/test_fixtures.py`).
- [x] CI lulus: lint, mypy, test, build `.deb`, install dan uninstall `.deb` di container Ubuntu 26.04, cek CRLF, dan cek mode `100755` (job container sejak Fase 5).
- [x] Dari PowerShell di Windows, `tools/wsl.ps1 make test` dan `tools/wsl.ps1 make deb` berhasil.
- [ ] `/lanjut-paket` tanpa argumen menampilkan daftar paket beserta ukuran, status, dan dependensinya. Tabelnya dibuat `tools/packages.py` (diuji di `tests/test_roadmap.py`); skill ini hanya bisa dijalankan pemelihara, jadi centang setelah pemelihara mencobanya.
- [ ] Gerbang rilis v1.0 (bukan gerbang merge fase): pemelihara menyelesaikan checklist uji manual di kedua laptop dengan AnduinOS 2.0. Pada 9 Desember 2026 pemelihara memutuskan merilis v0.2.0 sebelum Katana GF66 dites: baru IdeaPad Gaming 3 15ACH6 yang lulus, dan catatan rilis menyebut MSI belum diverifikasi di hardware asli. Gerbang ini tetap berlaku untuk v1.0.

## 22. Asumsi dan pertanyaan terbuka

- **Asumsi:** belum ada pengguna, sehingga tidak ada konfigurasi lama yang perlu dimigrasi.
- **Terverifikasi di Fase 0:** semua distro target memakai Python ≥ 3.11. Yang paling tua 3.12.3 (Ubuntu 24.04 dan turunannya). Lihat `docs/AUDIT.md` §9.
- **Asumsi:** Windows PowerShell 5.1 bawaan Windows cukup untuk `tools/wsl.ps1`, tanpa PowerShell 7.
- **Asumsi:** test di `/mnt/c` lebih lambat daripada di filesystem WSL, tetapi masih wajar untuk ukuran proyek ini. Bila suite test melebihi 60 detik, agent melaporkannya ke pemelihara.
- **Sebagian terjawab di Fase 0:** laptop MSI adalah Katana GF66 12UE (lihat §11.3). Versi firmware EC baru bisa dipastikan setelah AnduinOS terpasang.
- **Terjawab di Fase 0:** tidak ada paket `laptux` di AUR, Arch, Debian, Ubuntu, Fedora, PyPI, Flathub, maupun Snap (`docs/AUDIT.md` §12).
- **Terjawab 9 Desember 2026:** rilis berikutnya adalah v0.2.0 (naik satu versi minor dari 0.1.0, yang tidak pernah di-tag), dengan ke-17 bahasa lengkap sesuai gerbang rilis §14.

## 23. Cara kerja

Laporkan ke pemelihara dalam bahasa Indonesia. Sebelum menulis kode di setiap fase, jelaskan rencana singkat dan asumsinya. Setelah setiap fase: lint, typecheck, dan test HARUS lulus; perbarui `docs/HANDOFF.md`; push branch; buka PR; merge setelah CI lulus (§19); ringkas apa yang selesai dan apa yang belum; lalu **berhenti dan tunggu persetujuan** sebelum fase berikutnya.

**Fase 0 — Persiapan dan audit (tidak mengubah kode aplikasi)**

Fase 0 BOLEH mengubah tooling pengembangan (`.gitattributes`, `tools/wsl.ps1`, target `make` untuk venv dan build), tetapi tidak kode aplikasi.

1. Cek lingkungan sesuai §5: `wsl -l -v`, `tools/wsl.ps1 uname -s`, `tools/wsl.ps1 pwd`, `git --version`, `git config core.autocrlf` (harus `false` di repo), dan `gh auth status`.
2. Tambahkan atau lengkapi `.gitattributes`. Jalankan `git add --renormalize .`, lalu pastikan tidak ada perubahan isi selain line ending. Bila ada, laporkan sebelum commit.
3. Pasang dependensi pengembangan di WSL dan buat venv `~/.venvs/laptux`. Perintah `sudo` diberikan ke pemelihara untuk dijalankan sendiri.
4. Jalankan test yang ada lewat `tools/wsl.ps1` dan catat hasilnya sebagai baseline.
5. Catat model dan versi BIOS laptop MSI lewat PowerShell (tanpa nomor seri). Cocokkan dengan sumber dukungan msi-ec, dengan catatan bahwa kecocokan pasti ditentukan oleh firmware EC.
6. Cek ketersediaan nama `laptux` di AUR, Debian/Ubuntu, Fedora, dan PyPI. Cek juga app ID `io.github.aangandhika.Laptux` di Flathub.
7. Verifikasi versi Python bawaan setiap distro target (§4).
8. Tulis `docs/AUDIT.md`: identitas aplikasi beserta lokasinya, daftar fitur dan pemetaannya ke ID fitur (§9), backend dan driver setiap fitur, target `make`, versi minimum dependensi, struktur test, workflow CI, versi sekarang, dan risiko.
9. **Checkpoint:** laporkan ringkasan, lalu tunggu persetujuan.

**Tindak lanjut Fase 0 (`chore/f0-followups`)**
1. Catat keputusan pemelihara 3 Desember 2026 di SPEC: tier menurut interface, gerbang terjemahan, Python 3.11, ikon, screenshot, dan izin merge.
2. Perbaiki 8 error mypy tanpa mengubah perilaku, lalu jadikan mypy wajib di CI.
3. Terapkan gerbang terjemahan §14.
4. Naikkan minimum Python ke 3.11 dengan matrix CI 3.11–3.15.

**Fase 1 — Identitas Laptux (selesai)**
1. Terapkan identitas §7 dalam satu PR, beserta packaging, CHANGELOG, README, README.id.md, dan kenaikan versi.
2. Ikon baru: buat 3 opsi SVG orisinal (§7), tunjukkan ke pemelihara, tunggu pilihannya, lalu pakai opsi yang dipilih.
3. Perbaiki direktori root paket `.deb` yang ber-mode 0700 (`build-deb.sh` membuat staging dengan `mktemp -d`).
4. Pastikan test baseline tetap lulus.
5. Repo GitHub `aangandhika/laptux`: remote lokal, deskripsi, dan topics (§7).

**Fase 2 — Inti dan backend generic (`refactor/f2-core`, selesai)**
1. `SysfsRoot`, model fitur, registry (vendor lalu generic), `write_manifest`, dan helper baru sesuai §10.
2. Backend generic sesuai §11.1 dan konversi mode demo ke fixture.
3. `laptux report` beserta `--capture` dan redaksi data.
4. Lenovo tetap berfungsi di akhir fase ini (test baseline lulus).

**Fase 3 — Plugin Lenovo (`refactor/f3-lenovo-plugin`, selesai)**
1. Pindahkan kode khusus Lenovo ke `vendors/lenovo/` beserta `devices.toml`.
2. Fixture IdeaPad, ThinkPad, dan Legion, serta test paritas untuk setiap fitur di `docs/AUDIT.md`.

**Fase 4 — Plugin MSI (`feat/f4-msi`, selesai)**
1. Implementasi §11.3, fixture MSI mainline dan DKMS, `docs/vendors/msi.md`, dan `docs/hardware/msi.md`.

**Fase 5 — Dokumentasi dan roadmap (`docs/f5-roadmap`, selesai)**
1. `vendors/_template/`, CONTRIBUTING "Adding a vendor", tabel dukungan di README, issue form, dan `docs/testing/manual-checklist.md`.
2. `docs/roadmap/README.md` dan semua file paket di §17.
3. Uji `/lanjut-paket` tanpa argumen.
4. Buat ulang screenshot README, README.id.md, dan metainfo (§7).
5. Ringkasan akhir v1 dan daftar yang perlu diuji pemelihara di hardware asli.
