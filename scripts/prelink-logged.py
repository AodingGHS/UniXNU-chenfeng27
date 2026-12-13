#!/usr/bin/env python3
"""Run the stock XnuPrelink tool and report every missing/stubbed site it recorded.

`unixnu prelink` builds its command from [kernel.prelink].tool, so pointing that at this wrapper
runs the same implementation with the same arguments. The stock tool writes a record next to
--output; the regression check stops at the first gap, but the record lists all of them, and this
wrapper prints that list so a board can write its policy in one pass.
"""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
TREE = HERE.parent
STOCK = TREE / 'kits/XnuPrelink/emit_prelink.py'
if not STOCK.is_file():
    raise SystemExit(f'stock prelink tool missing: {STOCK}')

output = None
for index, argument in enumerate(sys.argv[1:]):
    if argument == '--output' and index + 2 <= len(sys.argv) - 1:
        output = Path(sys.argv[index + 2])
    elif argument.startswith('--output='):
        output = Path(argument.split('=', 1)[1])

# The stock tool imports its sibling package `native_prelink`, so its directory has to be importable.
sys.path.insert(0, str(STOCK.parent))
spec = importlib.util.spec_from_file_location('emit_prelink', STOCK)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

try:
    module.main()
finally:
    if output is not None:
        record = output.with_suffix('.json')
        if record.is_file():
            data = json.loads(record.read_text())
            slide = int(data.get('collection_slide', '0'), 16)
            print(f'===== prelink record: {record} =====')
            for kind in ('missing', 'stubbed'):
                for owner, targets in sorted(data.get(kind, {}).items()):
                    for target, count in sorted(targets.items()):
                        original = hex((int(target, 16) - slide) & ((1 << 64) - 1))
                        print(f'{kind}\t{owner}\t{original}\t{count}')
            branches = data.get('native_original_branches') or []
            print(f'===== native_original_branches: {len(branches)} =====')
            for entry in branches:
                print('branch\t' + str(entry.get('symbol')))
            print('===== end of prelink record =====')
        else:
            print(f'prelink record not written: {record}')
