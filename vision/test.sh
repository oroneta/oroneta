#!/bin/sh
# Creates .venv the first time (about 400 MB) and runs every test.
set -e
cd "$(dirname "$0")"
[ -x .venv/bin/python ] || "${PYTHON:-python3}" -m venv .venv
.venv/bin/python -c "import cv2, onnxruntime, pytest" 2>/dev/null || .venv/bin/pip install -q -r requirements-dev.txt
exec .venv/bin/python -m pytest -q -p no:cacheprovider tests "$@"
