#!/usr/bin/env bash
set -euo pipefail
arch=$(uname -m)
image=archlinux:base-devel
if [[ $arch == aarch64 ]]; then
  image=alarm:verified
  key=68B3537F39A313B3E574D06777193F152BDBE6A6
  url=https://fl.us.mirror.archlinuxarm.org/os/ArchLinuxARM-aarch64-latest.tar.gz
  cd "$RUNNER_TEMP"
  curl -fsSL --retry 3 "https://keyserver.ubuntu.com/pks/lookup?op=get&search=0x$key" | gpg --dearmor > alarm.gpg
  curl -fsSL --retry 3 "$url.sig" -o root.sig
  curl -fsSL --retry 3 "$url" -o root.tar.gz
  gpgv --keyring "$PWD/alarm.gpg" --status-fd 1 root.sig root.tar.gz | grep -F "[GNUPG:] VALIDSIG $key "
  docker import root.tar.gz "$image"
  cd "$GITHUB_WORKSPACE"
fi
mkdir -p results
box=$(docker create -v "$PWD/results:/results" "$image" bash /ci/test.sh)
mkdir -p "$RUNNER_TEMP/src"
cp test.sh PKGBUILD.in check.py smoke.sh "$RUNNER_TEMP/src/"
docker cp "$RUNNER_TEMP/src" "$box:/ci"
docker start -a "$box"
test "$(docker inspect -f '{{.State.ExitCode}}' "$box")" = 0
