#!/usr/bin/env bash
set -euo pipefail

repo_root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$repo_root"
export PIP_BREAK_SYSTEM_PACKAGES="${PIP_BREAK_SYSTEM_PACKAGES:-1}"

if ! command -v buildozer >/dev/null 2>&1; then
    echo "Install the Android build tools with Python 3.11:" >&2
    echo "python3.11 -m pip install --user --break-system-packages buildozer==1.5.0 Cython==0.29.36" >&2
    exit 1
fi

buildozer android debug
apk_path="$(find bin -maxdepth 1 -type f -name '*.apk' -print -quit)"
if [[ -z "$apk_path" ]]; then
    echo "Build finished without producing an APK in bin/." >&2
    exit 1
fi
printf 'APK ready: %s\n' "$repo_root/$apk_path"
