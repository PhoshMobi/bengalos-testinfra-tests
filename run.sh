#!/bin/bash
#
# SPDX-License-Identifier: GPL-3.0-or-later
#
# Copyright (C) 2026 Phosh.mobi e.V.
#
# Test the image in work/, without and with all the sysexts in
# that directory.

set -e
# Fail when nothing matches a glob pattern
shopt -s nullglob

# e2fsprogs is needed for the disk with the sysexts, systemd for systemd-ssh-proxy
DEPS=(e2fsprogs openssh-client ovmf python3-venv qemu-system-x86 systemd)
RET=0

function help() {
cat <<EOF
Usage: $0 [--install-deps]

Run all tests. The image and sysexts to test must be in work/, the results
are in results/.

  --install-deps:  Install the needed Debian packages first
EOF
}

function run_tests() {
  local results="results/$1"
  shift

  mkdir -p "${results}"
  venv/bin/pytest --verbose --junitxml="${results}/report.xml" --image="${IMAGES[0]}" "$@" || RET=1
  for file in vm-screenshot.png vm-serial.log; do
    [ ! -e "${file}" ] || mv "${file}" "${results}"
  done
}

while [ -n "$1" ]; do
  case "$1" in
    --help|-h)
        help
        exit 0
        ;;
    --install-deps)
        INSTALL_DEPS=1
        ;;
    *)
        help
        exit 1
        ;;
  esac
  shift
done

IMAGES=(work/*.qcow2)
SYSEXTS=(work/*-sysext_*.raw)

if [ "${#IMAGES[@]}" -ne 1 ]; then
  echo "Need exactly one image in work/, found ${#IMAGES[@]}"
  exit 1
fi

if [ "${#SYSEXTS[@]}" -eq 0 ]; then
  echo "No sysexts in work/"
  exit 1
fi

if [ -n "${INSTALL_DEPS}" ]; then
  apt-get -y update
  apt-get -y install "${DEPS[@]}"
fi

python3 -m venv venv
venv/bin/pip install -r requirements.txt

echo "🧪 Testing ${IMAGES[0]}"
run_tests image
echo "🧪 Testing ${IMAGES[0]} with ${SYSEXTS[*]}"
run_tests sysexts "${SYSEXTS[@]/#/--sysext=}"

exit "${RET}"
