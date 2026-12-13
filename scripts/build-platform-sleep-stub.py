#!/usr/bin/env python3
"""Define arm64_platform_sleep_hook inside the archive that references it.

The reused SM8550 ArmCpu driver assigns into this pointer, so the symbol has to exist at link
time. On the sheng board the definition comes from a device XNU patch that does not apply to
this arm64e tree. The RELEASE reference build links its own archive list and does not pick up
CONFIG_XNU_EXTRA_LD_ARCHIVES, but it does link build/armcpu/libArmCpu.a, so put the definition
there. A real SM8635 port must supply its own platform sleep glue instead.
"""
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'build/platform-sleep-stub'
OUT.mkdir(parents=True, exist_ok=True)

source = OUT / 'PlatformSleepStub.c'
source.write_text(
    '// Diagnostic stand-in for the board platform sleep hook.\n'
    'typedef int boolean_t;\n'
    'void (*arm64_platform_sleep_hook)(boolean_t) = 0;\n')
object_file = OUT / 'PlatformSleepStub.o'
subprocess.check_call(['xcrun', '--sdk', 'iphoneos', 'clang', '-arch', 'arm64e', '-mkernel',
                       '-miphoneos-version-min=27.0', '-Os', '-c', str(source),
                       '-o', str(object_file)], timeout=120)

armcpu = ROOT / 'build/armcpu/libArmCpu.a'
if armcpu.is_file():
    subprocess.check_call(['xcrun', 'ar', 'rcs', str(armcpu), str(object_file)], timeout=120)
    print(f'appended the platform sleep stub to {armcpu}')
else:
    raise SystemExit(
        f'{armcpu} is missing; the platform sleep stub has nowhere to be linked and the build '
        f'would fail later at link time. Build the ArmCpu archive first, or supply a real '
        f'SM8635 platform sleep glue instead of this diagnostic stand-in.')
