#!/usr/bin/env bash
# Download the public dataset used by this prototype.
#   MetroPT-3 (UCI ML Repository id 791, CC BY 4.0) — 209 MB zip, 1.5 M rows.
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p rawdata
if [ ! -f "rawdata/MetroPT3(AirCompressor).csv" ]; then
  echo "downloading MetroPT-3 from UCI ..."
  curl -sSL -o rawdata/metropt3.zip \
    "https://archive.ics.uci.edu/static/public/791/metropt+3+dataset.zip"
  unzip -o -q rawdata/metropt3.zip -d rawdata
fi
echo "data ready: rawdata/MetroPT3(AirCompressor).csv"
