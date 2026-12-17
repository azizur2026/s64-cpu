#!/usr/bin/env bash
# Filename: verify.sh
# Owner: Md. Azizur Rahman
# Created on: Not recorded
# Last modified: 2026-12-17
# S64 CPU Version & Revision: v0.07 — Version 0, Revision 07
# Status: Verification Script
# License: AGPL-3.0-or-later
# Contact: contact@samara.com.bd
#
set -euo pipefail
python3 --version
python3 run_evidence.py golden_vectors.json
echo "---- SHA256SUMS ----"
cat SHA256SUMS
sha256sum -c SHA256SUMS
