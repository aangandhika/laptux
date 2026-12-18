# Laptux (Bahasa Indonesia)

> Ini ringkasan berbahasa Indonesia. Dokumentasi utama dan paling lengkap ada di [README.md](README.md) (English).

### Kendalikan laptopmu di Linux.

**Perawatan baterai, mode daya, dan semua saklar perangkat dalam satu aplikasi.** Laptux adalah jawaban open source dan asli Linux untuk aplikasi Windows bawaan pabrikan laptop: Acer PredatorSense dan NitroSense, ASUS Armoury Crate dan MyASUS, Alienware Command Center, GIGABYTE Control Center, HONOR PC Manager, HP OMEN Gaming Hub, Huawei PC Manager, Lenovo Vantage, MSI Center, dan Samsung Settings. Laptux memakai interface resmi kernel, juga mendukung laptop Framework, dan merek lain menyusul.

**Dicolok seharian, penuh saat dibawa pergi:** Mode Konservasi menjaga baterai di level sehat, sekitar 60%, selama kamu bekerja dengan charger terpasang, dan Laptux membiarkannya terisi sampai 100% selama laptop dimatikan.

> [!NOTE]
> Laptux adalah proyek independen dan tidak berafiliasi dengan, didukung, atau disponsori oleh Lenovo, Micro-Star International (MSI), maupun produsen laptop lainnya. Semua merek dagang adalah milik pemiliknya masing-masing.

![Dasbor Laptux](docs/screenshots/dashboard-id.png)

## Sorotan

- 🔋 **Dicolok seharian, penuh saat dibawa pergi.** Laptop yang dicolok di 100% seharian membuat baterainya cepat aus. Nyalakan **Mode Konservasi** sekali saja: selama charger terpasang, baterai berhenti di sekitar 60% (sampai 80% di sebagian model) dan laptop mengambil daya langsung dari adaptor, jadi aman dicolok setiap hari.
  Laptop mana pun memang terisi sampai 100% saat mati, tapi hanya bila tidak ada batas pengisian. Mode Konservasi tetap membatasi walau laptop mati, sehingga di Windows kamu harus mematikannya sebelum shutdown lalu menyalakannya lagi. Nyalakan **Isi penuh saat laptop mati** dan Laptux mengerjakan keduanya: batasnya diangkat saat shutdown, baterai terisi sampai 100% selama laptop mati, dan Mode Konservasi menyala lagi sendiri saat laptop dinyalakan.
  Hasilnya: baterai awet bertahun-tahun di meja kerja, dan penuh saat laptop dibawa pergi, tanpa sekali pun mengubah setelan.
- 🚀 **Mode daya sekali klik.** Senyap, Seimbang, dan Performa (sama dengan <kbd>Fn</kbd>+<kbd>Q</kbd>), plus mode khas merek seperti Extreme Mode, G-Mode, Turbo Acer, dan shift mode MSI.
- 🎮 **Tahu apa yang dilakukan GPU-mu.** Lihat apakah GPU NVIDIA sedang tidur atau menyala dan memakan daya, tanpa membangunkannya. Pindah mode hybrid, NVIDIA, atau integrated.
- ⌨️ **Semua saklar perangkat di satu tempat.** Fn Lock, lampu keyboard, touchpad, USB Selalu Aktif, saklar kamera, dan mikrofon.
- 🌡️ **Suhu dan kipas.** Suhu, kecepatan kipas, boost kipas, dan kurva kipas yang dijalankan firmware di ASUS ROG dan TUF.
- 🛡️ **Aman sejak dirancang.** Hanya interface kernel resmi dan layanan desktop standar: tanpa modul kernel tambahan, tanpa menulis langsung ke embedded controller, tanpa `acpi_call`.
- 🩺 **Menemukan masalahnya.** `laptux doctor` mengecek driver dan dukungan kernel, serta menyebut tool lain yang berebut pengaturan yang sama, seperti TLP atau auto-cpufreq.
- 🧰 **Aplikasi, tray, dan terminal.** Aplikasi GTK 4 dan libadwaita, menu tray untuk perubahan cepat, dan perintah `laptux` dengan output JSON. 17 bahasa dan 9 tema warna.
- ✅ **Diuji, bukan ditebak.** Setiap perubahan diuji di 26 laptop simulasi, satu di antaranya direkam dari hardware asli. IdeaPad Gaming 3 15ACH6 sudah [diverifikasi di laptopnya langsung](docs/hardware/lenovo.md).

## Kenapa ada aplikasi ini?

Hampir setiap pabrikan laptop punya aplikasi Windows untuk pengaturan yang disimpan firmware-nya: batas pengisian baterai, mode daya, kipas, Fn Lock, lampu keyboard, dan lainnya. Tidak satu pun jalan di Linux.

| Merek | Aplikasi Windows yang digantikan Laptux |
|---|---|
| Acer | PredatorSense, NitroSense |
| ASUS | Armoury Crate, MyASUS |
| Dell | Alienware Command Center, Dell Power Manager |
| Framework | tidak ada: setup BIOS dan `framework_tool` |
| GIGABYTE | GIGABYTE Control Center |
| HONOR | PC Manager |
| HP | OMEN Gaming Hub |
| Huawei | PC Manager |
| Lenovo | Lenovo Vantage |
| MSI | MSI Center |
| Samsung | Samsung Settings |

Contohnya perawatan baterai. Kalau laptop dicolok charger seharian, mengisi baterai sampai 100% terus-menerus membuat baterai cepat aus dan bisa menggembung. Aplikasi vendor menghentikan pengisian di level yang sehat: Lenovo menyebutnya **Mode Konservasi**, MSI **Battery Master**, dan ASUS **Battery Health Charging**. Setelah itu laptop mengambil daya langsung dari adaptor, sementara baterai beristirahat dan tetap siaga kalau listrik padam.

Di Linux, kamu **tidak butuh software vendor** untuk itu. Driver bawaan kernel sudah menjangkau embedded controller dan pengaturan firmware yang sama, dan kernel yang lebih baru menyediakannya lewat interface standar. Laptux menyediakan tampilan, ikon tray, dan perintah terminal di atasnya, untuk setiap merek yang didukung.

## Fitur utama

- **Baterai:** Mode Konservasi, Pengisian Cepat, batas pengisian (ThinkPad), serta info kesehatan baterai, jumlah siklus, dan daya.
- **Isi penuh saat laptop mati:** Mode Konservasi tetap menyala selama laptop dipakai, tapi baterai terisi sampai 100% selama laptop dimatikan dengan charger terpasang. Laptux mengangkat batasnya saat shutdown dan memasangnya lagi saat laptop dinyalakan, jadi tidak perlu lagi mematikan Mode Konservasi tiap mau shutdown seperti di Windows. Mati secara bawaan, dan sebelum dinyalakan muncul peringatan yang menjelaskan cara kerja dan risikonya. Hanya shutdown yang dihitung: restart atau sleep tetap memakai batasnya. [Cara kerjanya](docs/vendors/generic.md#charge-to-full-while-off).
- **Performa:** mode daya Senyap / Seimbang / Performa (sama dengan Fn+Q), status dan mode GPU NVIDIA.
- **Perangkat:** Fn Lock, USB Selalu Aktif, lampu keyboard, touchpad, kamera, mikrofon, dan mode kipas.
- **MSI:** batas pengisian lewat driver `msi-ec`. Dengan driver msi-ec versi DKMS (di luar kernel resmi), tersedia juga shift mode (Eco, Comfort, Sport, Turbo), mode kipas, Cooler Boost, webcam, dan tukar posisi tombol Fn/Windows sebagai **fitur eksperimental**: tersembunyi sampai kamu nyalakan di Settings → Advanced (atau tambah `--experimental` di terminal), diberi badge "Experimental", dan tidak pernah dipasang ulang saat boot. Detail: [docs/vendors/msi.md](docs/vendors/msi.md).
- **Sistem:** info perangkat, cek pembaruan firmware, dan diagnostik.
- **Ikon tray:** menutup jendela tidak menutup aplikasi; keluar lewat menu **Quit** di tray.
- **17 bahasa**, dengan bahasa Inggris sebagai bawaan. Bahasa Indonesia tersedia di Settings → Language.
- **9 tema warna** dan mode terang/gelap.

## Dukungan perangkat

| Merek | Seri | Driver kernel | Yang didapat | Dukungan |
|---|---|---|---|---|
| Lenovo | IdeaPad, IdeaPad Gaming, Yoga, ThinkBook, LOQ, Legion | `ideapad_laptop`, `lenovo-wmi-gamezone` | Mode Konservasi, Pengisian Cepat, mode daya, Fn Lock, USB Selalu Aktif, lampu keyboard | **verified**: IdeaPad Gaming 3 15ACH6; model lain unverified |
| Lenovo | ThinkPad | `thinkpad_acpi` | Batas mulai/berhenti mengisi, charge behaviour, mode daya, lampu keyboard | unverified |
| MSI | laptop yang firmware EC-nya dikenal driver | `msi-ec` (kernel resmi) | Batas pengisian | unverified |
| MSI | laptop yang firmware EC-nya dikenal driver | `msi-ec` DKMS (di luar kernel resmi) | Batas pengisian dan lampu keyboard; setelah dinyalakan di Settings: shift mode, mode kipas, Cooler Boost, webcam, tukar tombol Fn/Windows | unverified; pengaturan tambahan **eksperimental** |
| Samsung | Galaxy Book2 dan yang lebih baru | `samsung-galaxybook` (Linux 6.15+) | Mode daya (Silent, Quiet, Optimized, High performance), batas pengisian, lampu keyboard, USB tetap mengisi saat mati, menyala saat lid dibuka, blokir kamera dan mikrofon | unverified |
| Huawei, HONOR | MateBook, MagicBook | `huawei-wmi` (Linux 5.5+) | Batas mulai/berhenti mengisi, Fn Lock (model baru: Linux 7.3+) | unverified |
| Framework | Laptop 12, 13, 16 | ChromeOS EC (`cros_charge-control`, `cros_ec_hwmon`; Linux 6.11+) | Batas mulai/berhenti dan charge behaviour bila EC menyediakan interface standar (kalau tidak, batas pengisian diatur di BIOS setup), lampu keyboard, suhu dan kipas dari EC | unverified |
| HP | OMEN, Victus; EliteBook, ProBook, ZBook | `hp-wmi`; `hp-bioscfg` | Mode daya per board (cool, quiet, low-power, balanced, performance), kecepatan kipas; **eksperimental**: kipas maksimal. Model bisnis: pengaturan BIOS, hanya dibaca | unverified |
| Dell | Alienware, Dell G; Latitude, Precision | `alienware-wmi` (Linux 6.16+), `dell-laptop`; `dell-wmi-sysman` | Mode daya dengan G-Mode, suhu dan kipas, boost kipas CPU dan GPU; mode dan batas pengisian bila firmware menyediakan. Model bisnis: pengaturan BIOS, hanya dibaca | unverified |
| Acer | Predator, Nitro | `acer-wmi`, `acer-wmi-battery` (Linux 7.4) | Mode daya dengan nama Acer (Eco sampai Turbo), suhu dan kipas, kipas maksimal (Linux 6.19+), mode kesehatan baterai 80%; **eksperimental**: battery limiter dan kecepatan kipas Linuwu-Sense | unverified |
| ASUS | ROG, TUF, Zenbook, Vivobook | asusd dan supergfxd lewat D-Bus bila berjalan, selain itu `asus-wmi` | Batas pengisian, mode daya, kurva kipas, dan mode GPU lewat asusd dan supergfxd; tanpa keduanya batas pengisian, mode daya, lampu keyboard, kipas, dan kurva kipas. Sisanya tetap di asusctl | unverified; Vivobook 16 V3607VU [sudah terbaca](docs/hardware/asus.md), mengubah setelan belum dicek |
| Gigabyte | AERO, AORUS | tidak ada di kernel resmi; gigabyte-laptop-wmi (di luar kernel) | Suhu dan kipas; **eksperimental**: batas pengisian dan mode kipas | unverified |
| Merek lain | | interface kernel standar | Kesehatan baterai, batas pengisian bila driver menyediakan, mode daya, lampu keyboard, suhu dan kipas | tergantung driver |

- **verified:** sudah diuji di laptop asli dan ada laporannya di [docs/hardware/](docs/hardware/README.md). Sejauh ini IdeaPad Gaming 3 15ACH6; Katana GF66 milik pemelihara menyusul sebelum rilis pertama.
- **unverified:** dibangun dari dokumentasi kernel dan kode driver, baru diuji di laptop simulasi.
- **eksperimental:** memakai driver yang bukan bagian dari kernel resmi.

Fitur lintas merek lainnya direncanakan sebagai paket kerja di [roadmap](docs/roadmap/README.md), misalnya kurva kipas: sekarang sudah ada di ASUS, berikutnya editor kurva di aplikasi dan Gigabyte, yang kurvanya dijalankan firmware, lalu di Framework, Lenovo Legion, Acer, ThinkPad, dan HP lewat service kecil yang mengembalikan kipas ke firmware setiap kali berhenti. Laptopmu belum didukung? Kirim [device support request](https://github.com/aangandhika/laptux/issues/new?template=device_support.yml).

## Instalasi singkat

```bash
git clone https://github.com/aangandhika/laptux.git
cd laptux
./install.sh
```

Paket `.deb` (Ubuntu dan turunannya), `.rpm` (Fedora), dan paket Arch dibangun lalu dites pasang-copot di CI, dan ikut di setiap rilis; caranya ada di bagian [Installation](README.md#installation). Tidak ada Flatpak, Snap, atau AppImage: Laptux butuh helper root, aturan polkit, dan unit systemd yang terpasang di sistem, sedangkan sandbox Flatpak dan Snap melarang menulis ke `/sys`, dan AppImage tidak bisa memasang file sistem itu.

Laptux belum ada di AUR: PKGBUILD-nya sudah siap, tetapi AUR sedang tidak menerima akun baru (Desember 2026). Sementara itu, pengguna Arch memasang paket `.pkg.tar.zst` dari halaman rilis dengan `sudo pacman -U ./laptux-*-any.pkg.tar.zst`, atau membangunnya dengan `makepkg -si` di `packaging/arch`. Tanpa AUR belum ada pembaruan otomatis, jadi setiap rilis baru dipasang dengan cara yang sama.

## Cara pakai lewat terminal

`laptux --help` menampilkan daftar perintah lengkap, dan `laptux PERINTAH --help` menjelaskan satu perintah. Bantuan ini ikut bahasa yang dipilih di aplikasi, atau pakai `--lang id`.

**Perintah**

| Perintah | Fungsi |
|---|---|
| `laptux` atau `laptux status [--json]` | Ringkasan baterai, kesehatan baterai, dan semua pengaturan |
| `laptux battery [--json]` | Kesehatan baterai, kapasitas, jumlah siklus, dan daya |
| `laptux info` | Model, versi BIOS dan EC, OS, kernel, CPU, RAM, dan GPU |
| `laptux list [--json]` | Semua pengaturan yang didukung laptop ini, beserta ID, nilai sekarang, dan nilai yang diterima |
| `laptux get ID` | Tampilkan satu pengaturan, misalnya `laptux get battery.charge_mode` |
| `laptux set ID NILAI` | Ubah satu pengaturan, misalnya `laptux set usb.always_on on` |
| `laptux report [--json]` | Semua yang dilihat Laptux: perangkat (tanpa nomor seri), driver, backend tiap pengaturan, sensor, dan hasil cek. Tempel ke laporan bug atau laporan hardware |
| `laptux report --capture DIR` | Simpan file sysfs yang relevan sebagai arsip, tanpa nomor seri, UUID, atau alamat MAC. Periksa isinya sebelum dilampirkan ke issue; arsip ini bisa langsung jadi fixture test untuk modelmu |
| `laptux doctor` | Cek driver, dukungan kernel, dan konflik |
| `laptux bios [--json] [CARI]` | Pengaturan BIOS yang diperlihatkan firmware ke Linux, hanya dibaca: tipe, nilai, dan nilai yang diterima. Password, nomor seri, dan asset tag tidak ditampilkan. Di ThinkPad dan Dell nilainya hanya bisa dibaca root: `sudo laptux bios` |

**Pengaturan**

Setiap pengaturan punya perintah pendek. Jalankan tanpa nilai untuk melihat nilai sekarang, misalnya `laptux conservation` menampilkan `on` atau `off`.

| Perintah | Nilai | Keterangan |
|---|---|---|
| `conservation` | `on`, `off` | Mode Konservasi: baterai ditahan di sekitar 60–80% selama dicolok. `off` kembali ke Standar. |
| `rapid` | `on`, `off` | Pengisian Cepat. Menyalakannya otomatis mematikan Mode Konservasi, karena hanya satu mode pengisian yang bisa aktif. `off` kembali ke Standar. |
| `threshold` | `STOP` atau `START-STOP`, misalnya `80` atau `75-80` | Batas pengisian untuk ThinkPad dan laptop lain yang mendukungnya. |
| `profile` (atau `mode`) | `quiet`, `balanced`, `performance` | Mode daya, sama dengan <kbd>Fn</kbd>+<kbd>Q</kbd>. Beberapa model punya nilai tambahan, misalnya `max-power` di Legion yang punya Extreme Mode. |
| `fnlock` | `on`, `off` | Sama dengan <kbd>Fn</kbd>+<kbd>Esc</kbd>. |
| `usb` | `on`, `off` | USB Selalu Aktif: tetap mengisi daya HP walau laptop tidur atau mati. |
| `kbd` | `off`, `low`, `high`, `max`, atau angka level | Lampu keyboard. Jumlah level tergantung keyboard. |
| `touchpad` | `on`, `off`, `auto` | `auto` mematikan touchpad selama mouse tersambung (GNOME). |
| `camera` | `on`, `off` | Saklar kamera di level hardware, pada model yang punya. |
| `mic` | `on`, `off` | `on` artinya mikrofon dibisukan. |
| `fan` | `silent`, `standard`, `dust`, `cooling` | Mode kipas, khusus IdeaPad lama. Model baru memakai mode daya. Gigabyte AERO dan AORUS (eksperimental): `normal`, `silent`, `gaming`. |
| `gpu` | `hybrid`, `nvidia`, `integrated` | Butuh `prime-select` atau `envycontrol`. Berlaku setelah restart. |
| *(tanpa perintah pendek)* | `auto`, `inhibit-charge`, `force-discharge` | `laptux set battery.charge_behaviour NILAI`. Sementara; kembali ke `auto` setelah reboot. |
| *(tanpa perintah pendek)* | `on`, `off` | `laptux set fan.boost on`: kipas maksimal, yaitu mode kipas Turbo Acer; Cooler Boost MSI, HP, dan Linuwu-Sense (eksperimental). |
| *(tanpa perintah pendek)* | `0` sampai `100` (persen) | `laptux set fan.cpu_boost 50` atau `fan.gpu_boost`: Dell Alienware dan seri G, menambah kecepatan kipas CPU atau GPU di atas kurva firmware; `100` berarti kecepatan penuh. |
| *(tanpa perintah pendek)* | `firmware`, atau delapan titik `SUHU:KECEPATAN` | `laptux set fan.cpu_curve 30:0,40:10,50:20,60:35,70:50,80:70,90:90,100:100`, juga `fan.gpu_curve` dan `fan.mid_curve`: ASUS ROG dan TUF, kecepatan kipas dalam persen pada tiap suhu dalam °C, dijalankan firmware. Kurva yang turun atau terlalu pelan saat panas ditolak ([detail](docs/vendors/asus.md#fan-curves)). |
| *(tanpa perintah pendek)* | `left`, `right` | `laptux set keyboard.fn_win_swap left`: posisi tombol Fn di sebelah tombol Windows, MSI (eksperimental). |
| *(tanpa perintah pendek)* | `on`, `off` | `laptux set power.on_lid_open on`: Samsung Galaxy Book menyala saat lid dibuka. |
| *(tanpa perintah pendek)* | `on`, `off` | `laptux set privacy.block_recording on`: blokir kamera dan mikrofon di Samsung Galaxy Book, sama dengan Fn+F10. |

Di laptop MSI dengan driver msi-ec DKMS, `profile` menerima shift mode (`eco`, `comfort`, `sport`, `turbo`; `quiet`, `balanced`, dan `performance` juga bisa) dan `fan` menerima `auto`, `silent`, `basic`, atau `advanced`. Semuanya eksperimental: nyalakan di Settings, atau tambahkan `--experimental` sebelum perintahnya, misalnya `laptux --experimental fan auto`.

Saklar on/off (`conservation`, `rapid`, `fnlock`, `usb`, `camera`, `mic`) juga menerima `1`/`0`, `true`/`false`, `yes`/`no`, dan `enable`/`disable`.

> [!NOTE]
> `conservation off` dan `rapid off` hanya mematikan mode masing-masing. Contohnya, `laptux rapid off` saat Mode Konservasi menyala tidak mengubah apa pun, dan cukup memberi tahu bahwa Pengisian Cepat memang sudah mati.

Yang muncul hanya pengaturan yang didukung hardware dan kernel laptop kamu. `laptux list` menunjukkan persis nilai apa saja yang diterima.

**Contoh**

```bash
laptux                          # ringkasan
laptux conservation on          # tahan baterai di ~60–80% selama dicolok
laptux rapid on                 # Pengisian Cepat (Mode Konservasi ikut mati)
laptux rapid off                # kembali ke pengisian Standar
laptux profile performance      # quiet | balanced | performance
laptux threshold 75-80          # ThinkPad dan lainnya: batas mulai/berhenti mengisi
laptux kbd high
laptux set battery.charge_behaviour inhibit-charge
laptux status --json            # output untuk skrip
```

## Ikut berkontribusi

Kontribusi sangat diterima, dan kamu tidak perlu punya laptop dari merek-merek ini karena ada mode demo. Seluruh dokumentasi kontribusi memakai bahasa Inggris agar bisa dibaca semua orang:

- [CONTRIBUTING.md](CONTRIBUTING.md): cara setup, standar commit, dan alur pull request
- [docs/TRANSLATING.md](docs/TRANSLATING.md): cara memperbaiki atau menambah terjemahan
- [SECURITY.md](SECURITY.md): cara melaporkan masalah keamanan

Lisensi: [GPL-3.0-or-later](LICENSE). Proyek ini tidak berafiliasi dengan Lenovo.
