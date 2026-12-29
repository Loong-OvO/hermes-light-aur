#!/usr/bin/env bash
set -euo pipefail
if [[ $(uname -m) == aarch64 ]]; then
  printf '%s\n' 'Server = https://fl.us.mirror.archlinuxarm.org/$arch/$repo' > /etc/pacman.d/mirrorlist
  # Docker on ARM lacks Landlock. Keep alpm user and package signature checks.
  sed -i '/^\[options\]/a DisableSandboxFilesystem' /etc/pacman.conf
  pacman-key --init
  pacman-key --populate archlinuxarm
  pacman -Sy --noconfirm archlinuxarm-keyring
fi
pacman -Syu --needed --noconfirm base-devel python-yaml git 7zip desktop-file-utils
useradd -m builder
chown -R builder:builder /ci
cd /ci
runuser -u builder -- python check.py --api
pacman -U --noconfirm test.pkg.tar.zst
pacman -Qk hermes-light-canary-bin
exe='/opt/hermes-light-canary/Hermes Light Canary'
test -x /usr/bin/hermes-light-canary
ls /usr/share/icons/hicolor/*/apps/com.nousresearch.hermes-light-canary.png
ldd "$exe" > /tmp/libs
if grep 'not found' /tmp/libs; then exit 1; fi
pacman -S --needed --noconfirm xorg-server-xvfb xorg-xauth xorg-xwininfo ttf-dejavu python-pillow
useradd -m demo
runuser -u demo -- env HOME=/home/demo dbus-run-session -- xvfb-run -a -s '-screen 0 1440x960x24' bash /ci/smoke.sh
cp out/{PKGBUILD,.SRCINFO,report.json} /home/demo/window.webp /results/
pacman -Q hermes-light-canary-bin glibc gtk3 xorg-server-xvfb > /results/versions.txt
