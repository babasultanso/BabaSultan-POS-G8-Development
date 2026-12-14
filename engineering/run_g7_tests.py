"""Reproducible G7/G7.1/G7.2 local regression runner. No production data is created."""
from __future__ import annotations

import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENGINEERING = ROOT / 'engineering'
TEST_ENV = os.environ.copy()
TEST_ENV['PYTHONDONTWRITEBYTECODE'] = '1'


def verify_hashes() -> None:
    manifest = ROOT / 'SHA256SUMS.txt'
    checked = 0
    for line in manifest.read_text(encoding='utf-8').splitlines():
        if not line.strip():
            continue
        expected, rel = line.split(None, 1)
        rel = rel.lstrip('* ')
        target = ROOT / rel
        if not target.is_file():
            raise RuntimeError(f'SHA256 file missing: {rel}')
        actual = hashlib.sha256(target.read_bytes()).hexdigest()
        if actual.lower() != expected.lower():
            raise RuntimeError(f'SHA256 mismatch: {rel}')
        checked += 1
    print(f'PASS SHA256 manifest: {checked} files', flush=True)


def run(label: str, command: list[str], cwd: Path) -> None:
    print(f'\n=== {label} ===', flush=True)
    result = subprocess.run(command, cwd=cwd, check=False, env=TEST_ENV)
    if result.returncode:
        raise SystemExit(result.returncode)


def main() -> int:
    verify_hashes()
    run('Package structure and protection',
        [sys.executable, 'engineering/verify_package.py', '.'], ROOT)
    run('G7 Python integration (ResourceWarning treated as error)',
        [sys.executable, '-W', 'error::ResourceWarning', 'test_g7.py'], ENGINEERING / 'g7')
    run('Local HTTP boundary',
        [sys.executable, 'engineering/g7/test_http.py'], ROOT)
    run('G8.20 transaction recovery',
        [sys.executable, '-W', 'error::ResourceWarning', 'engineering/g8/test_transaction_reliability.py'], ROOT)

    node = shutil.which('node')
    if not node:
        raise SystemExit('Node.js is required for the included JavaScript regression suite.')
    node_tests = [
        'g7/test_pos_sync.cjs',
        'g7/test_pos_ui.cjs',
        'g8/test_transaction_ui.cjs',
        'test_tc_v4_local.cjs',
        'test_clock_logic.cjs',
        'test_g66_package_copy.cjs',
        'test_g66_protection_guard.cjs',
        'test_logic.cjs',
        'test_monthly_g63.cjs',
        'test_monthly_g64.cjs',
        'test_source_generation.cjs',
    ]
    for test in node_tests:
        run(f'Node regression: {test}', [node, test], ENGINEERING)

    run('G8 local print-event audit', [sys.executable, 'engineering/g8/test_print_audit.py'], ROOT)

    print('\nALL LOCAL G7.2/G8 REGRESSION CHECKS PASSED', flush=True)
    print('Browser, Excel Online, human FEFO approval, financial posting, and production acceptance remain external gates.', flush=True)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
