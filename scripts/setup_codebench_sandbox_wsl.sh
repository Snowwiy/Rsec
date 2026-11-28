#!/usr/bin/env bash
# Prepare the official Ubuntu Bubblewrap binary without installing system packages.
set -euo pipefail
root="${RSEC_CODEBENCH_RUNTIME:-$HOME/.local/share/rsec/codebench-sandbox}"
mkdir -p "$root/packages"
cd "$root/packages"
apt-get -o Acquire::Retries=2 download bubblewrap
for package in ./bubblewrap_*.deb; do dpkg-deb -x "$package" "$root"; done
"$root/usr/bin/bwrap" --version
