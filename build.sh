#!/bin/sh
# Rebuild every page from data/*.json
set -e
cd "$(dirname "$0")"
python3 src/build.py
python3 src/build_ph.py
