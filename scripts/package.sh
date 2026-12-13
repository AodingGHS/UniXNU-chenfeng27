#!/usr/bin/env bash
# Packaging entry point of this device repository (see docs/porting/packaging).
# The shared driver lives in the UniXNU checkout next to this repository.
set -euo pipefail
unixnu="${UNIXNU_DIR:-../UniXNU}/unixnu"
exec "$unixnu" package -D "$(cd "$(dirname "$0")/.." && pwd)" "$@"
