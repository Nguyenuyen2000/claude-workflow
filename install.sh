#!/usr/bin/env bash
# Cài workflow từ bản clone này. Mọi tham số được chuyển cho: cwf install
set -euo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

for program in git python3; do
  if ! command -v "$program" >/dev/null; then
    echo "Máy chưa có lệnh $program; cài rồi chạy lại." >&2
    exit 1
  fi
done
if ! python3 -c 'import sys; sys.exit(sys.version_info < (3, 9))'; then
  echo "Cần Python 3.9 trở lên, máy đang có $(python3 --version)." >&2
  exit 1
fi

exec python3 "$here/bin/cwf" install "$@"
