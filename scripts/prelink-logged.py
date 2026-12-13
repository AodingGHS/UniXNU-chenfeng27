#!/usr/bin/env python3
"""Run the stock XnuPrelink tool and report every missing/stubbed site it recorded.

`unixnu prelink` builds its command from [kernel.prelink].tool, so pointing that at this wrapper
runs the same implementation with the same arguments. The stock tool writes a record next to
--output; the regression check stops at the first gap, but the record lists all of them, and this
wrapper prints that list so a board can write its policy in one pass.

After the record, it also prints the Mach-O layout of the produced kernel (header, load commands,
span, entry) so the loader contract can be checked from the text log alone, without uploading the
binary.
"""
import hashlib
import importlib.util
import json
import re
import struct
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

MH_MAGIC_64 = 0xFEEDFACF
CPU_ARM64E = 0x0100000C
LC_SEGMENT_64 = 0x19
LC_UNIXTHREAD = 0x5
LC_FILESET_ENTRY = 0x80000035
WINDOW_SIZE = 256 << 20
SIZE_2MB = 2 << 20


def _segments_and_entry(data, at):
    """Parse one Mach-O image (root fileset or a member) at `at`: segments, entry, header dict."""
    magic, cpu, sub, ftype, ncmds, sizeofcmds = struct.unpack_from('<6I', data, at)
    end = at + 32 + sizeofcmds
    segments, entry = [], None
    offset = at + 32
    for _ in range(ncmds):
        if end - offset < 8:
            break
        cmd, length = struct.unpack_from('<II', data, offset)
        if length < 8 or length > end - offset:
            break
        buf = data[offset:offset + length]
        if cmd == LC_SEGMENT_64 and len(buf) >= 72:
            vmaddr, vmsize, fileoff, filesize = struct.unpack_from('<4Q', buf, 24)
            _maxprot, initprot, nsects, _flags = struct.unpack_from('<4I', buf, 56)
            if vmsize != 0:
                segments.append({'name': buf[8:24].split(b'\0', 1)[0].decode('latin1'),
                                 'address': vmaddr, 'size': vmsize, 'fileoffset': fileoff,
                                 'filesize': filesize, 'protection': initprot})
        elif cmd == LC_UNIXTHREAD and len(buf) == 288:
            if struct.unpack_from('<II', buf, 8) == (6, 68):
                entry = struct.unpack_from('<Q', buf, 272)[0]
        offset += length
    header = {'magic': magic, 'cpu': cpu, 'subtype': sub, 'filetype': ftype,
              'ncmds': ncmds, 'sizeofcmds': sizeofcmds}
    return header, segments, entry


def _verdict(header, segments, entry):
    base = min((s['address'] for s in segments), default=0)
    end_va = max((s['address'] + s['size'] for s in segments), default=0)
    entry_exec = any(s['address'] <= entry < s['address'] + s['filesize'] and (s['protection'] & 4)
                     for s in segments) if entry is not None else False
    overlap = any(a['address'] < b['address'] + b['size'] and b['address'] < a['address'] + a['size']
                  for i, a in enumerate(segments) for b in segments[:i])
    checks = {
        'magic': header['magic'] == MH_MAGIC_64, 'cpu': header['cpu'] == CPU_ARM64E,
        'subtype': (header['subtype'] & 0xFFFFFF) in (0, 2),
        'filetype': header['filetype'] in (2, 12),
        'has_entry': entry is not None, 'has_segments': bool(segments),
        'entry_executable': entry_exec, 'entry_aligned': entry is not None and (entry & 3) == 0,
        'base_page_aligned': (base & 0xFFF) == 0, 'no_segment_overlap': not overlap,
        'segment_bounds': all(s['size'] <= WINDOW_SIZE and s['filesize'] <= s['size']
                              for s in segments),
        'span_within_window': (end_va - base) <= (WINDOW_SIZE - SIZE_2MB),
    }
    return dict(checks=checks, accepted=all(checks.values()), base=base, end=end_va,
                span=end_va - base, entry=entry)


def dump_layout(path):
    if path is None or not path.is_file():
        return
    data = path.read_bytes()
    if len(data) < 32:
        print('===== macho layout: too short =====')
        return
    header, segments, entry = _segments_and_entry(data, 0)
    banner = None
    match = re.search(rb'Darwin Kernel Version [0-9.]+[^\0]{0,200}', data)
    if match:
        banner = match.group().decode('latin1', 'replace')
    layout = {'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data), 'banner': banner,
              'header': header, 'segments': segments, **_verdict(header, segments, entry)}
    # For a fileset, also report the com.apple.kernel member, whose entry ParseKernel must accept.
    if header['filetype'] == 12:
        offset = 32
        for _ in range(header['ncmds']):
            cmd, length = struct.unpack_from('<II', data, offset)
            if cmd == LC_FILESET_ENTRY and length >= 28:
                name_at, = struct.unpack_from('<I', data, offset + 24)
                ident = data[offset + name_at:data.index(b'\0', offset + name_at)].decode()
                if ident == 'com.apple.kernel':
                    mh, mseg, mentry = _segments_and_entry(data, struct.unpack_from('<Q', data, offset + 16)[0])
                    layout['member'] = {'header': mh, 'segments': mseg,
                                        'entry': mentry, **_verdict(mh, mseg, mentry)}
                    layout['member']['entries_match'] = (mentry == entry)
                    break
            offset += length
    print(f'===== macho layout: {path.name} =====')
    print(json.dumps(layout))
    print('===== end of macho layout =====')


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
    dump_layout(output)
