#!/usr/bin/env bash
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || bash install.sh
exec .venv/bin/python -m jarvis "$@"
