# Hermes Light AUR

Unofficial Arch Linux packaging for the remote-only [Hermes Light desktop](https://github.com/NousResearch/hermes-agent). Not affiliated with Nous Research.

[![Arch verification](https://github.com/Loong-OvO/hermes-light-aur/actions/workflows/arch.yml/badge.svg)](https://github.com/Loong-OvO/hermes-light-aur/actions/workflows/arch.yml)

- [hermes-light-canary-bin](https://aur.archlinux.org/packages/hermes-light-canary-bin) — repackaged Linux Canary binaries. Updates are managed by pacman, not Electron.
- [hermes-light-git](https://aur.archlinux.org/packages/hermes-light-git) — build from upstream main (`paru -Syu --devel`). No automatic AUR version bumps.

Review the recipe before installing either variant. The desktop does not include an Agent.

## Canary status

<!-- status -->
**1.1.2.r20261229064713-1** · verified candidate, not published · [tested 2026-12-29 11:16 UTC](https://github.com/Loong-OvO/hermes-light-aur/actions/runs/52508471329)

[Latest passing report](reports/latest.md) · [JSON](reports/latest.json) · [ARM screenshot](reports/aarch64.webp)

![Last passing x86_64 smoke test](reports/x86_64.webp)
<!-- status -->

Checks every six hours; full tests for new candidates, changes on AUR, manual runs and weekly regressions. The badge reflects the latest workflow, not necessarily a new build. A verified candidate is not an AUR release.

## Verification

Native x86_64 and aarch64 runners check the Canary feeds, Git tag, hashes, license, ELF, install stamp, package files and pacman installation. A disposable user starts the installed desktop under Xvfb with GPU and Chromium sandbox disabled **for CI only**. A nonblank screenshot is a smoke check, not a login, Wayland or live gateway test. No personal profile or server is used. Publication is off unless `AUR_PUBLISH=enabled` on the repository. A separate job reconstructs both files before the optional push. After a non-forced push it checks the remote revision. If a push is interrupted, inspect the AUR tip before retrying. Only the Canary variant can be published.

## License

Automation: MIT. Package recipes: 0BSD as marked. Upstream software remains under its own license.
