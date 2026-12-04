# MSI test hardware

Real-hardware notes for MSI laptops, as SPEC.md §9 requires before a model may be marked `verified`. Never add serial numbers, UUIDs or MAC addresses here.

## Katana GF66 12UE (the maintainer's laptop)

**Status: unverified.** Not tested on Linux yet. The test on AnduinOS 2.0 (Ubuntu 26.04 base, Linux 7.0) is still to do.

| Field | Value | Source |
|---|---|---|
| DMI `sys_vendor` | `Micro-Star International Co., Ltd.` | Windows, `Get-CimInstance Win32_ComputerSystemProduct`, 2026-12-03 |
| Model | `Katana GF66 12UE`, version `REV:1.0`, family `GF`, SKU `1583.1` | same |
| Board | `MS-1583`, `REV:1.0` | same |
| BIOS | `E1583IMS.112` (American Megatrends, 2025-09-08) | Windows, `Get-CimInstance Win32_BIOS` |
| EC firmware | most likely `1583EMS1.111`, to be confirmed on Linux | public EC dumps of MS-1583 laptops on BIOS E1583IMS.112 ([msi-ec #404](https://github.com/MControlSuite/msi-ec/issues/404#issuecomment-3425821611), [#541](https://github.com/MControlSuite/msi-ec/issues/541)) |

### What to expect

- **msi-ec of the official kernel will most likely not load.** For this board it knows only `1583EMS1.109`, and it needs an exact match. Without the driver there is no charge limit either; Laptux then shows "The msi-ec driver is not loaded".
- **msi-ec DKMS** matches `1583EMS1.1` (configuration G2_1) and should offer: charge limit, webcam, Fn/Windows key swap, Cooler Boost, shift modes `eco`, `comfort` and `turbo`, fan modes `auto`, `silent` and `advanced`, keyboard backlight levels 0–3, and CPU/GPU temperature and fan speed. The `msi-dkms` fixture models exactly this.
- Laptux does not install the DKMS driver; see [docs/vendors/msi.md](../vendors/msi.md#installing-the-dkms-driver).

### Test on AnduinOS

**With the test kit:** `python3 tools/hardware_test.py --lang id` covers the CLI checks below and asks the rest; `--after-reboot` and `--suspend` cover the restore checks. It runs from a live session too (without installing), except the reboot checks. Its `summary.md` has the table fields above, `checks.md` the results, and the capture is in the same folder.

The kit tells the three cases apart: msi-ec not loaded, msi-ec of the official kernel (charge limit only), and msi-ec DKMS (every setting). Run it once without the DKMS driver and once with it. In a live session the DKMS driver only loads with Secure Boot off, because the MOK enrolment needs a reboot. Before turning Secure Boot off on a laptop that also runs Windows, have the BitLocker recovery key at hand: Windows may ask for it.

Without the kit, follow [docs/testing/manual-checklist.md](../testing/manual-checklist.md), sections 1–3, 5 and 6. In short, record the results here, then mark the model verified only if everything below works.

1. Without msi-ec DKMS: `uname -r`, `lsmod | grep msi`, `sudo dmesg | grep -i msi`. Note whether the driver loads and which firmware version it prints.
2. Install msi-ec DKMS, reboot, then `cat /sys/devices/platform/msi-ec/fw_version` and `ls /sys/devices/platform/msi-ec/`.
3. `laptux report --capture ~/` and check the archive (`tar -tzvf`). It becomes the real fixture `tests/fixtures/sysfs/msi/katana-gf66-12ue/` with `synthetic = false`.
4. Charge limit: set 60, 80 and 100 in the app; check `charge_control_end_threshold` and that charging stops (the start threshold follows at stop − 10).
5. Turn on Experimental features, then try every setting: each shift mode, each fan mode (watch the temperatures in `silent`), Cooler Boost on and off, webcam off and on (check with a camera app), Fn/Windows keys left and right.
6. Reboot and resume from suspend: the charge limit must come back; note whether the EC keeps the experimental settings by itself.
7. If MControlCenter is installed, check the warning in Diagnostics.

### Results

None yet.
