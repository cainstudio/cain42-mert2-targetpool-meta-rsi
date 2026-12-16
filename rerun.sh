#!/usr/bin/env bash
set -euo pipefail
echo "=== CAIN-42 MERT-2 Clean-Room Verification & Reproduction ==="
sha256sum -c FROZEN.sha256
sha256sum -c MANIFEST.sha256
python3 -I -B verifier/verify_mert2_offline.py
python3 -I -B verifier/tamper_test.py
echo ""
echo "To re-execute the full 20-seed, 4-domain confirmatory run (~12 minutes):"
echo "  PYTHONHASHSEED=0 python3 -B experiments/run_mert2_confirmatory.py"
echo "  python3 -B experiments/analyze_mert2.py"
echo "  python3 -B adversarial/run_mert2_adversarial_suite.py"
