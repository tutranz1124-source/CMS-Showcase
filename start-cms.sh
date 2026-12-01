#!/bin/sh
set -eu
cd "$(dirname "$0")"
exec python3 scripts/launch_local.py "$@"
