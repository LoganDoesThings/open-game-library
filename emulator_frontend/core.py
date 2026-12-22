"""Library, machine information and safe emulator launch helpers."""
from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
from pathlib import Path

SYSTEMS = {
    "Game Boy / Color": (".gb", ".gbc"),
    "Game Boy Advance": (".gba",),
    "Nintendo DS": (".nds",),
    "Nintendo 3DS": (".3ds", ".3dsx", ".cia"),
    "Nintendo Switch": (".nsp", ".xci", ".nca"),
    "GameCube": (".gcm", ".rvz", ".gcz", ".iso", ".dol", ".elf", ".tgc"),
    "Wii": (".wbfs", ".rvz", ".gcz", ".iso", ".dol", ".elf", ".tgc", ".ciso", ".wad", ".m3u"),
    "PlayStation 3": (".sfb", ".sfo", ".iso", ".pkg", ".self", ".elf"),
    "PlayStation 4": (".pkg",),
    "PlayStation 5": (".pkg", ".elf", ".self"),
    "Xbox": (".iso", ".xiso"),
    "Xbox 360": (".iso", ".xex", ".zar", ".xcp", ".m3u"),
    "Xbox One": (".xvc", ".xvd", ".exe"),
}

CONSOLE_NOTES = {
    "Nintendo Switch": "Library only: no Switch engine or firmware integration is available.",
    "PlayStation 3": "A PS3 homebrew title reached its main screen with RPCS3. Commercial games, controls and saves remain unvalidated.",
    "PlayStation 4": "Experimental core exists; compatibility and required graphics support are not yet validated in Savepoint.",
    "PlayStation 5": "Library only: no supported PS5 core is integrated in Savepoint.",
    "Xbox": "Halo: Combat Evolved reached its campaign opening in a Linux test. Gameplay and controls remain unvalidated. Console boot files are required.",
    "Xbox 360": "Experimental Vulkan bridge: Super Meat Boy reached its opening screens on Linux. Gameplay, input, audio and saves remain unvalidated.",
    "Xbox One": "Library only: no supported Xbox One core is integrated in Savepoint.",
}
LIBRARY_ONLY = {"PlayStation 5", "Xbox One", "Nintendo Switch"}


def is_game_file(path: Path, system: str) -> bool:
    """Match only selected content formats; a match does not prove compatibility."""
    if system not in SYSTEMS:
        return False
    if system == 'Xbox One' and path.name.casefold() in {'appxmanifest.xml', 'microsoftgame.config'}:
        return True
    if system in {"PlayStation 3", "PlayStation 4", "PlayStation 5"} and path.name.casefold() == 'eboot.bin':
        return True
    if system == 'Xbox 360' and not path.suffix:
        # XBLA / Games on Demand packages often have no extension. A magic
        # match identifies a candidate only; it doesn't validate the content.
        try:
            if path.is_file():
                with path.open('rb') as file:
                    return file.read(4) in (b'LIVE', b'PIRS', b'CON ')
        except OSError:
            return False
    return path.suffix.lower() in SYSTEMS[system]


def game_name(path: Path, system: str) -> str:
    """Make common folder-based PS3 and PS4 entry points distinguishable."""
    if system == 'Xbox One' and path.name.casefold() in {'appxmanifest.xml', 'microsoftgame.config'}:
        return path.parent.name or path.stem
    if system.startswith('PlayStation') and path.name.casefold() in {'ps3_disc.sfb', 'param.sfo', 'eboot.bin'}:
        parent = path.parent
        if parent.name.casefold() == 'usrdir':
            parent = parent.parent
        if parent.name.casefold() == 'ps3_game':
            parent = parent.parent
        return parent.name or path.stem
    return path.stem


def include_scanned_file(path: Path, system: str) -> bool:
    if not is_game_file(path, system):
        return False
    # Prefer a disc's marker, or an installed game's metadata, over EBOOT.BIN.
    if system == 'PlayStation 3':
        if path.name.casefold() == 'param.sfo' and path.parent.name.casefold() == 'ps3_game' and (path.parent.parent / 'PS3_DISC.SFB').is_file():
            return False
        if path.name.casefold() == 'eboot.bin' and path.parent.name.casefold() == 'usrdir':
            game_dir = path.parent.parent
            if (game_dir / 'PARAM.SFO').is_file() or (game_dir.parent / 'PS3_DISC.SFB').is_file():
                return False
    return True


def data_dir() -> Path:
    if sys.platform == "win32":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library/Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "open-game-library"


def game_save_directory(root: Path, game: str) -> Path:
    """Return the host's per-game folder, rejecting links outside the saves root."""
    if not game:
        raise ValueError("The selected game has no file path.")
    base = (Path(root) / "saves").resolve()
    identity = hashlib.sha256(os.fsencode(str(Path(game).absolute()))).hexdigest()[:20]
    folder = base / identity
    if not folder.resolve().is_relative_to(base):
        raise ValueError("The game's save folder points outside the saves directory.")
    return folder


def machine_info() -> dict:
    memory = None
    try:
        if sys.platform == "linux":
            for line in Path('/proc/meminfo').read_text().splitlines():
                if line.startswith('MemTotal:'):
                    memory = int(line.split()[1]) * 1024
                    break
        elif sys.platform == "darwin":
            memory = int(subprocess.check_output(["sysctl", "-n", "hw.memsize"], text=True).strip())
        elif sys.platform == "win32":
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [(x, ctypes.c_ulonglong) for x in ("ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile", "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual")]
            status = MEMORYSTATUSEX()
            status.dwLength = ctypes.sizeof(status)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                memory = status.ullTotalPhys
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    processor = platform.processor()
    if not processor and sys.platform == "linux":
        try:
            processor = next((line.split(":", 1)[1].strip() for line in Path('/proc/cpuinfo').read_text().splitlines() if line.startswith('model name')), '')
        except OSError:
            pass
    gpu = None
    graphics_warning = None
    try:
        result = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"], capture_output=True, text=True, timeout=2, check=False)
        if result.returncode == 0:
            gpu = result.stdout.splitlines()[0].strip() if result.stdout.strip() else None
        elif sys.platform == 'linux' and 'driver/library version mismatch' in (result.stderr + result.stdout).lower():
            graphics_warning = 'NVIDIA driver and library versions do not match. Restart after driver updates or check your driver installation before graphics testing.'
    except (OSError, subprocess.SubprocessError):
        pass
    if not gpu and sys.platform == 'linux':
        try:
            result = subprocess.run(['lspci', '-nn'], capture_output=True, text=True, timeout=2, check=True)
            gpu = next((line.split(': ', 1)[-1] for line in result.stdout.splitlines()
                        if any(label in line.lower() for label in ('vga compatible controller', '3d controller', 'display controller'))), None)
        except (OSError, subprocess.SubprocessError):
            pass
    return {"os": platform.platform(), "architecture": platform.machine(),
            "processor": processor or "Unknown", "threads": os.cpu_count(), "memory_bytes": memory, "gpu": gpu,
            "graphics_warning": graphics_warning}


PERFORMANCE_DEFAULTS = {"renderer": "auto", "filter": "nearest", "scale": "2", "dual_screen_layout": "stacked", "ds_threads": "auto", "ds_resolution": "native", "three_ds_resolution": "native", "three_ds_custom_textures": "disabled", "ds_external_bios": "disabled", "wii_controller": "GameCube", "dolphin_resolution": "native"}
PERFORMANCE_VALUES = {"renderer": ("auto", "accelerated", "software"), "filter": ("nearest", "linear"), "scale": ("1", "2", "3", "4"), "dual_screen_layout": ("stacked", "side by side"), "ds_threads": ("auto", "default", "1", "2", "3", "4"), "ds_resolution": ("native", "2x", "3x", "4x"), "three_ds_resolution": ("native", "2x", "3x", "4x"), "three_ds_custom_textures": ("disabled", "enabled"), "ds_external_bios": ("disabled", "enabled"), "wii_controller": ("GameCube", "core default"), "dolphin_resolution": ("native", "2x", "3x")}


def performance_settings(saved: dict | None, info: dict | None = None) -> dict:
    """Validate user settings; automatic CPU selection is a conservative heuristic."""
    saved = saved if isinstance(saved, dict) else {}
    result = {key: saved.get(key) if saved.get(key) in choices else PERFORMANCE_DEFAULTS[key]
              for key, choices in PERFORMANCE_VALUES.items()}
    if result["ds_threads"] == "auto":
        threads = (info or {}).get("threads") or 0
        result["ds_threads"] = "2" if threads >= 4 else "default"
    return result


def recommendation(info: dict) -> str:
    # An intentionally conservative starting point, not a benchmark.
    ram = info.get("memory_bytes")
    threads = info.get("threads")
    if not ram or not threads:
        return "Unknown hardware: start at native resolution and adjust per game."
    if ram < 8 * 1024**3 or threads < 4:
        return "Conservative: start at native resolution; close background apps."
    return "Balanced: start at native resolution, then raise settings if games run smoothly."


def load_config(path: Path | None = None) -> dict:
    path = path or data_dir() / "config.json"
    if not path.exists():
        return {"games": [], "commands": {}, "folders": [], "control_commands": {}, "core_profiles": {}, "active_cores": {}, "performance": {}, "input_bindings": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("games", []), list) or not isinstance(data.get("commands", {}), dict) or not isinstance(data.get("folders", []), list) or not isinstance(data.get("control_commands", {}), dict) or not isinstance(data.get("core_profiles", {}), dict) or not isinstance(data.get("active_cores", {}), dict) or not isinstance(data.get("performance", {}), dict) or not isinstance(data.get("input_bindings", {}), dict):
            raise ValueError("Invalid configuration structure")
        return {"games": data.get("games", []), "commands": data.get("commands", {}), "folders": data.get("folders", []), "control_commands": data.get("control_commands", {}), "core_profiles": data.get("core_profiles", {}), "active_cores": data.get("active_cores", {}), "performance": data.get("performance", {}), "input_bindings": data.get("input_bindings", {})}
    except (OSError, ValueError) as exc:
        raise ValueError(f"Could not read configuration {path}: {exc}") from exc


def save_config(config: dict, path: Path | None = None) -> None:
    from .atomic_file import atomic_write
    path = path or data_dir() / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    atomic_write(path, json.dumps(config, indent=2, ensure_ascii=False).encode('utf-8'))


class ScanCancelled(Exception):
    """The user cancelled a library scan."""


def scan_folder(folder: str, system: str, cancel=None) -> list[dict]:
    if system not in SYSTEMS:
        raise ValueError("Choose a supported system")
    root = Path(folder)
    if not root.is_dir():
        raise ValueError("Choose an existing folder")
    # Don't follow directory symlinks, so scanning can't loop through a link.
    games = []
    def on_error(error):
        raise error

    for directory, _, files in os.walk(root, followlinks=False, onerror=on_error):
        if cancel is not None and cancel.is_set():
            raise ScanCancelled()
        for filename in files:
            if cancel is not None and cancel.is_set():
                raise ScanCancelled()
            path = Path(directory) / filename
            if include_scanned_file(path, system):
                games.append({"name": game_name(path, system), "system": system, "path": str(path.absolute())})
    return sorted(games, key=lambda game: (game["name"].casefold(), game["path"]))
