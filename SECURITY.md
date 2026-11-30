# Security Policy

Lenovo Control includes a small helper that runs as **root** to change hardware settings, so we take security reports seriously.

## Supported versions

| Version | Supported |
|---|:---:|
| Latest release | ✔︎ |
| `main` branch | ✔︎ |
| Older releases | ✘ (please upgrade) |

## Reporting a vulnerability

**Please do not open a public issue.** Instead:

1. Use GitHub's private vulnerability reporting: go to [**Security → Report a vulnerability**](https://github.com/aangandhika/lenovo-control/security/advisories/new).
2. Include:
   - the affected version or commit;
   - your distribution;
   - steps to reproduce;
   - the impact you expect.

   A proof of concept helps, but is not required.

What to expect:

| Step | Target time |
|---|---|
| Acknowledgement of your report | within 7 days |
| Assessment and a plan | within 14 days |
| Fix released for confirmed issues | as soon as possible, typically within 30 days |

You will be credited in the advisory and the changelog, unless you prefer otherwise. Please give us a reasonable amount of time to release a fix before you disclose the issue publicly.

## Scope

In scope:

- `lenovo-control-helper` and its validation of commands and values
- The polkit policy (`io.github.lenovocontrol.helper`) and the optional password-less rule
- The restore service and the system-sleep hook
- The installer (`install.sh`), the Makefile install targets and the distribution packages
- Anything that lets an unprivileged user write arbitrary files, run arbitrary code as root, or change settings without authorization

Out of scope:

- Bugs in the Linux kernel, firmware, polkit, power-profiles-daemon, UPower or fwupd themselves. Please report those upstream.
- Issues that require an attacker who is already root.

## Design notes

These are the security properties we aim for. A report that breaks any of them is a vulnerability.

- The helper accepts only `set <known-setting> <value>`, `restore` and `set-restore on|off`.
- The helper never takes file paths from the caller, and checks setting ids and values against strict patterns.
- Each value is validated against the choices that the hardware advertises before anything is written.
- The helper runs with `python3 -I`, which ignores environment variables, user site-packages and the current directory, and imports code only from the installed, root-owned library directory.
- Settings that belong to the user's session (D-Bus as the user, gsettings, PipeWire) are refused by the helper, so they never run as root.
- The optional polkit rule applies only to members of `sudo`, `wheel` or `admin` who are logged in locally and whose session is active.
