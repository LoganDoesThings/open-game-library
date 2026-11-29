"""Safe, user-controlled setup of files for potential console cores.

Paths reflect documented experimental libretro cores, not verified support.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import tempfile


@dataclass(frozen=True)
class Slot:
    system: str
    name: str
    relative_path: str
    kind: str
    explanation: str


SLOTS = (
    Slot('PlayStation 3', 'PS3 system update', 'PS3UPDAT.PUP', 'pup',
         'Official PS3 update PUP for the experimental RPCS3 core.'),
    Slot('Xbox', 'MCPX boot ROM', 'xemu/mcpx_1.0.bin', 'mcpx',
         '512-byte boot ROM from your own Xbox.'),
    Slot('Xbox', 'Flash BIOS', 'xemu/Complex_4627v1.03.bin', 'bios',
         'Compatible 256 KiB or 1 MiB flash image; size alone does not verify compatibility.'),
    Slot('Xbox', 'Xbox hard disk image', 'xemu/xbox_hdd.qcow2', 'qcow2',
         'Writable QCOW2 disk copy; game saves may be stored inside it.'),
    Slot('Xbox', 'Xbox EEPROM (optional)', 'xemu/xbox_eeprom.bin', 'eeprom',
         'Optional 256-byte EEPROM image from your own console.'),
)

# Only paths documented by the corresponding potential cores are created.
DIRECTORIES = {
    'PlayStation 3': ('rpcs3',),
    'PlayStation 4': ('shadPS4/sys_modules', 'shadPS4/fonts/font', 'shadPS4/fonts/font2'),
    'PlayStation 5': (),
    'Xbox': ('xemu',),
    'Xbox 360': ('Xenia-Edge',),
    'Xbox One': (),
    'GameCube': ('dolphin-emu',),
    'Wii': ('dolphin-emu',),
}

NOTES = {
    'PlayStation 3': 'RPCS3 core: official PS3 update required. Firmware presence does not establish compatibility.',
    'PlayStation 4': 'shadPS4 core: system modules and fonts may be required by particular games. Place your own files in the shown folders.',
    'PlayStation 5': 'Research only: no integrated PS5 engine or verified firmware layout yet.',
    'Xbox': 'xemu core: boot ROM, compatible flash image, and writable virtual hard disk are required.',
    'Xbox 360': 'Xenia Edge documents no firmware requirement; it manages content, saves and cache under Xenia-Edge.',
    'Xbox One': 'Research only: no integrated Xbox One engine or verified firmware layout yet.',
    'GameCube': 'Dolphin expects its own Sys directory inside dolphin-emu. This app does not download or populate it.',
    'Wii': 'Dolphin expects its own Sys directory inside dolphin-emu. This app does not download or populate it.',
}


def system_root(root: Path) -> Path:
    return Path(root) / 'system'


def safe_destination(root: Path, relative_path: str) -> Path:
    root = system_root(root).resolve()
    target = root / relative_path
    if not target.resolve().is_relative_to(root):
        raise ValueError('Destination is outside the system directory.')
    return target


def prepare_directories(root: Path, system: str) -> list[Path]:
    if system not in DIRECTORIES:
        raise ValueError('No setup layout is defined for this system.')
    base = system_root(root)
    base.mkdir(parents=True, exist_ok=True)
    paths = [base]
    for relative in DIRECTORIES[system]:
        target = safe_destination(root, relative)
        target.mkdir(parents=True, exist_ok=True)
        paths.append(target)
    return paths


def slots_for(system: str) -> list[Slot]:
    return [slot for slot in SLOTS if slot.system == system]


def validate_source(source: Path, slot: Slot) -> None:
    if not source.is_file():
        raise ValueError('Choose an existing file.')
    size = source.stat().st_size
    if slot.kind == 'mcpx' and size != 512:
        raise ValueError('MCPX boot ROM must be 512 bytes.')
    if slot.kind == 'bios' and size not in (256 * 1024, 1024 * 1024):
        raise ValueError('Flash BIOS must be 256 KiB or 1 MiB.')
    if slot.kind == 'eeprom' and size != 256:
        raise ValueError('Xbox EEPROM must be 256 bytes.')
    if slot.kind == 'pup':
        with source.open('rb') as file:
            if file.read(5) != b'SCEUF':
                raise ValueError('File does not have the expected PlayStation update header.')
    if slot.kind == 'qcow2':
        with source.open('rb') as file:
            if file.read(4) != b'QFI\xfb':
                raise ValueError('File does not have a QCOW2 disk header.')


def import_file(root: Path, slot: Slot, source: Path) -> Path:
    """Copy into a new file atomically; never overwrite existing firmware or disks."""
    if slot not in SLOTS:
        raise ValueError('Unknown setup slot.')
    source = Path(source)
    validate_source(source, slot)
    prepare_directories(root, slot.system)
    destination = safe_destination(root, slot.relative_path)
    if destination.exists() or destination.is_symlink():
        raise FileExistsError(f'{destination.name} already exists; it was not replaced.')
    temporary = None
    try:
        with source.open('rb') as src, tempfile.NamedTemporaryFile(prefix='.savepoint-import-', dir=destination.parent, delete=False) as dst:
            temporary = Path(dst.name)
            shutil.copyfileobj(src, dst, length=1024 * 1024)
            dst.flush()
            os.fsync(dst.fileno())
        validate_source(temporary, slot)
        # Hard-linking within one directory publishes atomically without replacing.
        os.link(temporary, destination)
        return destination
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
