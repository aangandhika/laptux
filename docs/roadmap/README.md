# Roadmap

After v1 (Lenovo and MSI), more brands and cross-cutting features come as **work packages**: small, self-contained pieces that a maintainer or contributor can finish in one to a few sessions. Each package has its own file in [`packages/`](packages/), and that file is the only place where its status lives. This page is an index and explains the workflow. It has no status column on purpose, so parallel branches never conflict here.

## Packages

| ID | Package | Size | Depends on |
|---|---|:---:|---|
| [PK-V01](packages/PK-V01.md) | Samsung Galaxy Book | S | — |
| [PK-V02](packages/PK-V02.md) | HP OMEN and Victus | M | — |
| [PK-V03](packages/PK-V03.md) | Dell Alienware and G series | M | — |
| [PK-V04](packages/PK-V04.md) | Acer Predator and Nitro | M | — |
| [PK-V05](packages/PK-V05.md) | ASUS | M | — |
| [PK-V06](packages/PK-V06.md) | HP and Dell business lines | M | PK-X01 |
| [PK-V07](packages/PK-V07.md) | Huawei and Honor | S | — |
| [PK-V08](packages/PK-V08.md) | Framework | S | — |
| [PK-V09](packages/PK-V09.md) | Gigabyte and AORUS (research spike) | S | — |
| [PK-V10](packages/PK-V10.md) | Gigabyte AERO and AORUS | M | — |
| [PK-X01](packages/PK-X01.md) | Firmware attributes (BIOS settings) viewer | M | — |
| [PK-X02](packages/PK-X02.md) | Conflicts with other tools | S | — |
| [PK-X03](packages/PK-X03.md) | Software fan curves | L | — |
| [PK-X04](packages/PK-X04.md) | Fan curve model and ASUS firmware curves | M | — |
| [PK-X05](packages/PK-X05.md) | Fan curve editor in the GUI | M | PK-X04 |
| [PK-X06](packages/PK-X06.md) | Gigabyte fan curves | S | PK-X04 |
| [PK-X07](packages/PK-X07.md) | Fan curve service | L | PK-X04, PK-X05 |
| [PK-X08](packages/PK-X08.md) | Fan curves on Framework | S | PK-X07 |
| [PK-X09](packages/PK-X09.md) | Fan curves on Lenovo Legion | S | PK-X07 |
| [PK-X10](packages/PK-X10.md) | Fan curves on Acer Predator and Nitro | S | PK-X07 |
| [PK-X11](packages/PK-X11.md) | Fan curves on ThinkPad | S | PK-X07 |
| [PK-X12](packages/PK-X12.md) | Fan curves on HP OMEN and Victus | S | PK-X07 |
| [PK-X13](packages/PK-X13.md) | Charge to full while off | S | — |

Sizes: **S** is about one session, **M** two or three, **L** more than three. `python3 tools/packages.py` prints this list with the current status of each package and suggests the next one.

## Workflow

1. Pick a package that fits the time or quota you have left: `todo`, every dependency `done`, smallest first. `/lanjut-paket` in Claude Code (or `tools/packages.py`) lists them.
2. One package is one branch, `pk/<id-in-lower-case>-<slug>`, for example `pk/pk-v01-galaxybook`, and one pull request. Vendor packages can run in parallel in separate worktrees: plugins never import each other (SPEC.md §8).
3. Work through the package's steps. Every step ends with passing tests and a small commit (Conventional Commits), and its box is ticked in the package file. Push, and open a draft pull request.
4. When the package is done and every CI check passed on the head commit, mark the pull request ready and merge it (`gh pr merge --rebase --delete-branch --match-head-commit <sha>`).
5. Stopping halfway is fine: record what is done, what is half done and the exact next step in the package's **Session log**, commit and push (`/simpan-progres` does this). The next session, whenever it happens, continues from there.

## Package files

`packages/<ID>.md` starts with this front matter:

```yaml
---
id: PK-V01
title: Samsung Galaxy Book
size: S              # S, M or L
status: todo         # todo, in-progress, blocked or done
depends_on: []       # package IDs, for example [PK-X01]
---
```

Then these sections, in this order: **Scope**, **Sources** (kernel documentation and driver code for the target kernel), **Steps** (a checklist; each step ends with passing tests and a commit), **Done when**, **Session log**. `tests/test_roadmap.py` checks the format.

## Vendors without hardware

Most packages are written without the laptop at hand. Then:

- The source of truth is the kernel documentation (`docs.kernel.org/admin-guide/laptops/…`, `Documentation/wmi/devices/…`) and the driver code of the target kernel, read at the time of the work, never from memory.
- Fixtures are synthetic (`synthetic = true`), and the vendor is `unverified` until a real-hardware report lands in `docs/hardware/`.
- Attributes that exist only in an out-of-tree driver are `experimental` (SPEC.md §9).
- The README's support table states the level: verified, unverified or experimental.

A new vendor starts from `laptux/vendors/_template/` and `docs/vendors/_template.md`; CONTRIBUTING.md has a step-by-step guide ("Adding a vendor").

## Not planned yet

Research results that are not code live in [docs/research/](../research/) (for example `gigabyte.md` from PK-V09 and `fan-curves.md` from PK-X03).

Other mainline drivers that could become packages later: `lg-laptop`, `uniwill-laptop` (TUXEDO and other Uniwill-based laptops), `bitland-mifs-wmi`, `sony-laptop`, `toshiba_acpi`. Open a feature request if your laptop uses one of them.
