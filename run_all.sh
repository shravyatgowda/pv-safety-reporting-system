#!/usr/bin/env bash
set -e
python src/generate_data.py
python src/validate.py
python src/e2b_xml.py
python src/dashboard_export.py
python -m pytest -q
