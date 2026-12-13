#!/usr/bin/env python3
"""Run the stock fileset-reference builder and surface its inner build log on failure.

The stock script runs a RELEASE-configured XNU build in an isolated snapshot directory and only
prints "RELEASE reference exit 2 log <path>". The CI job uploads $WORK/logs only, never that
snapshot directory, so a failure there is invisible. This wrapper runs the same implementation
and, when it fails, prints the tail of the snapshot log to standard output.
"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
STOCK = HERE / 'build-fileset-release-reference.py'
if not STOCK.is_file():
    raise SystemExit(f'stock builder missing: {STOCK}')

spec = importlib.util.spec_from_file_location('fileset_reference', STOCK)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

try:
    module.main()
except SystemExit as exit_signal:
    code = exit_signal.code or 0
    if code:
        root = HERE.parent / 'build/xnu/fileset-reference'
        logs = sorted(root.glob('*/snapshot-build.log'), key=lambda p: p.stat().st_mtime)
        print(f'fileset reference failed with exit {code}; inner logs: {len(logs)}')
        for log in logs[-1:]:
            print(f'===== tail of {log} =====')
            lines = log.read_text(errors='replace').splitlines()
            for line in lines[-80:]:
                print(line)
            print('===== end of inner log =====')
    raise
