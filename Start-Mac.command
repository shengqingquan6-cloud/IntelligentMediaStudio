#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")"
mkdir -p .studio
if [[ ! -x .studio/uv ]]; then
  case "$(uname -m)" in
    arm64) arch=aarch64; hash=9f29a3f22aff771cb5695eb5e3f77e359177e6d09ea0278b0aa3928ec6b63fb1 ;;
    x86_64) arch=x86_64; hash=07fdb9ee2c47f75a690aa112499a47795d16f4d4c6003e1fb039d129a7f75f45 ;;
    *) echo 'Unsupported CPU'; exit 1 ;;
  esac
  tmp=$(mktemp -d .studio/get.XXXXXXXX)
  pkg="uv-$arch-apple-darwin"
  curl --retry 3 -fL "https://github.com/astral-sh/uv/releases/download/0.14.0/$pkg.tar.gz" -o "$tmp/uv.tar.gz"
  echo "$hash  $tmp/uv.tar.gz" | shasum -a 256 -c -
  tar -xzf "$tmp/uv.tar.gz" -C "$tmp" "$pkg/uv"
  mv "$tmp/$pkg/uv" .studio/uv
  unlink "$tmp/uv.tar.gz"
fi
export UV_PYTHON_INSTALL_DIR="$PWD/.studio/python" UV_CACHE_DIR="$PWD/.studio/cache" UV_SYSTEM_CERTS=true
exec .studio/uv run --no-project --python 3.12 --with pillow==12.3.0 --with imageio-ffmpeg==0.6.0 python -X utf8 studio.py "$@"
