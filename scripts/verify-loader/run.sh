#!/usr/bin/env bash
# In-place loader verification for the produced kernel.macho (no binary leaves CI).
#
#   scripts/verify-loader/run.sh <kernel.macho> <out.log>
#
# Prints size + sha256, extracts the DarwinBoot parser, compiles it with the Apple toolchain, runs
# ParseKernel/ParseKernelHeader/PlaceImage against the real kernel, and verifies the layout falls
# inside the MR3 type-7 window with no overlap of the MR2 reserved regions. Full output -> <out.log>.
set -euo pipefail

KERNEL="${1:?kernel.macho path}"
OUTLOG="${2:?output log path}"
DIR="$(cd "$(dirname "$0")" && pwd)"
WORK="$(mktemp -d)"
trap 'rm -rf "$WORK"' EXIT

# Hard-coded from the offline MR3 replay: one 9 GiB type-7 descriptor, RT=0.
DESCRIPTOR_START=$((0x8c0000000))
DESCRIPTOR_END=$((0xb00000000))
WINDOW=$((0x200000000))       # 8 GiB sub-window, reservation-free per measure_mr3()
FIRST_RESERVATION=$((0xaeef00000))

log() { echo "$@" | tee -a "$OUTLOG"; }

log "===== loader verify: $(basename "$KERNEL") ====="
log "size: $(wc -c < "$KERNEL") bytes"
if command -v shasum >/dev/null 2>&1; then
  log "sha256: $(shasum -a 256 "$KERNEL" | awk '{print $1}')"
else
  log "sha256: $(python3 -c 'import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' "$KERNEL")"
fi

# ---- 1) extract the four parser sections from DarwinBoot.c into Extracted.inc (mirror check_loader_header.py) ----
python3 - "$DIR/DarwinBoot.c" "$WORK/Extracted.inc" <<'PY'
import sys
src = open(sys.argv[1]).read()
def cut(first, last):
    begin = src.index(first)
    return '#line %d "DarwinBoot.c"\n' % (src.count("\n", 0, begin) + 1) + src[begin:src.index(last, begin)]
code = (cut("#define WINDOW_SIZE", "STATIC EFI_HANDLE")
        + cut("STATIC UINT32 U32", "STATIC\nEFI_STATUS\nReadBootVideo")
        + cut("STATIC\nEFI_STATUS\nParseKernelHeader", "STATIC\nBOOLEAN\nAdtNode")
        + cut("STATIC\nVOID\nPlaceImage", "// The table for free memory outside"))
open(sys.argv[2], "w").write(code)
PY

# ---- 2) compile the harness with the Apple toolchain ----
if [ -n "${CXX:-}" ]; then
  read -r -a CXX_ARGS <<< "$CXX"
else
  CXX_ARGS=(xcrun clang++)
fi
log "compiling with: ${CXX_ARGS[*]}"
"${CXX_ARGS[@]}" -std=c++17 -O2 -Wall -Wextra -Werror -I "$WORK" "$DIR/loader_header_host.cpp" -o "$WORK/read-header"

# ---- 3) run ParseKernel + PlaceImage against the real kernel (tree_size = 0 for kernel-only) ----
log "running PlaceImage full-path check..."
set +e
"$WORK/read-header" "$KERNEL" "$DESCRIPTOR_START" 0 > "$WORK/harness.out" 2>&1
RC=$?
set -e
cat "$WORK/harness.out" | tee -a "$OUTLOG"

# ---- 4) verify the layout conditions ----
python3 - "$WORK/harness.out" "$DESCRIPTOR_START" "$DESCRIPTOR_END" "$WINDOW" "$FIRST_RESERVATION" <<'PY'
import sys
out = open(sys.argv[1]).read().strip()
start = int(sys.argv[2]); end = int(sys.argv[3]); window = int(sys.argv[4]); first_res = int(sys.argv[5])
fields = out.split()
if fields[0] == "rejected":
    print(f"VERIFY FAIL: parser rejected at line {fields[1]} stage {fields[2]}")
    sys.exit(1)
assert len(fields) == 8, f"unexpected harness output: {out}"
va, vend, entry, count, pa, args, tree, used = map(int, fields)
BLOCK = 2 << 20
offset = va % BLOCK
checks = []
checks.append(("pa == start + offset", pa == start + offset, (pa, start + offset)))
checks.append(("pa + window <= descriptor_end", pa + window <= end, (pa + window, end)))
checks.append(("va <= entry < end", va <= entry < vend, (va, entry, vend)))
checks.append(("pa + span <= args", pa + vend - va <= args, (pa + vend - va, args)))
checks.append(("tree == args + 4096", tree == args + 4096, (tree, args + 4096)))
checks.append(("tree <= pa+used <= pa+window-2MB", tree <= pa + used <= pa + window - (2 << 20),
               (tree, pa + used, pa + window - (2 << 20))))
checks.append(("window reservation-free", first_res >= pa + window, (first_res, pa + window)))
ok = True
for name, passed, vals in checks:
    print(f"  [{'OK' if passed else 'FAIL'}] {name}: {vals}")
    ok = ok and passed
print("VERIFY", "PASS" if ok else "FAIL")
sys.exit(0 if ok else 1)
PY
RC=$?

log "===== loader verify result: $([ $RC -eq 0 ] && echo PASS || echo FAIL) ====="
exit $RC
