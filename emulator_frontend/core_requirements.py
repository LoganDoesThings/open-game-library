"""Conservative checks for known requirements of selected core builds."""
import platform
import sys
from pathlib import Path


def linux_avx2_available():
    """Return None when CPU feature information is unavailable."""
    try:
        lines = Path('/proc/cpuinfo').read_text().splitlines()
    except OSError:
        return None
    flags = [line.partition(':')[2].split() for line in lines
             if line.partition(':')[0].strip() == 'flags']
    return all('avx2' in group for group in flags) if flags else None


def check_core_requirements(core_path):
    # This requirement applies to the upstream x86-64 build, not ARM builds
    # or unrelated cores. Unknown platforms/features are left to the core.
    if (Path(core_path).name.lower() == 'shadps4_libretro.so'
            and sys.platform == 'linux'
            and platform.machine().lower() in ('x86_64', 'amd64')
            and linux_avx2_available() is False):
        raise RuntimeError('The shadPS4 x86-64 core requires AVX2, which this CPU does not report. Use a computer with AVX2 and a compatible Vulkan GPU.')
