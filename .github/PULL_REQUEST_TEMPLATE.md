<!--
Thanks for contributing! Please read CONTRIBUTING.md first.
The PR title becomes the squash-commit message, so use Conventional Commits:
  feat(battery): …   fix(tray): …   docs: …   i18n(ja): …
-->

## Summary

<!-- What does this change and why? -->

Fixes #

## Type of change

- [ ] Bug fix
- [ ] New feature or hardware backend
- [ ] Translation
- [ ] Documentation
- [ ] Refactoring, CI or packaging

## How was this tested?

<!-- Commands you ran, demo profiles used, and real hardware if any (model, distro, kernel). -->

- [ ] `make check` (unit tests + translations: Indonesian complete, others reported)
- [ ] `make lint` and `make typecheck`
- [ ] GUI checked with `./bin/lenovo-control --demo` (and `--lang ar` for layout changes)
- [ ] Tested on real hardware: <!-- model, distro, kernel version -->

## Screenshots

<!-- Required for UI changes. Light and dark mode if relevant. -->

## Checklist

- [ ] My PR is focused on one topic
- [ ] New code has tests; new hardware is added to a demo profile
- [ ] User-facing strings use `_()` / `N_()` and `make pot` was run
- [ ] Docs are updated (README, `docs/`, `CHANGELOG.md` under *Unreleased*)
- [ ] Privileged code never accepts paths and validates values with `Feature.parse()`
