"""Library, machine information and safe emulator launch helpers."""
from __future__ import annotations

import json
import os
import platform
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

SYSTEMS = {
    "Game Boy / Color": (".gb", ".gbc"),
    "Game Boy Advance": (".gba",),
    "Nintendo DS": (".nds",),
    "Nintendo 3DS": (".3ds", ".3dsx", ".cia"),
    "GameCube": (".gcm", ".rvz", ".gcz", ".iso"),
    "Wii": (".wbfs", ".rvz", ".gcz", ".iso"),
}


def data_dir() -> Path:
    if sys.platform == "win32":
        root = Path(os.environ.get("APPDATA", Path.home() / "AppData/Roaming"))
    elif sys.platform == "darwin":
        root = Path.home() / "Library/Application Support"
    else:
        root = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
    return root / "open-game-library"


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
    return {"os": platform.platform(), "architecture": platform.machine(),
            "processor": platform.processor() or "Unknown", "threads": os.cpu_count(), "memory_bytes": memory}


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
        return {"games": [], "commands": {}, "folders": [], "control_commands": {}, "core_profiles": {}, "active_cores": {}}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or not isinstance(data.get("games", []), list) or not isinstance(data.get("commands", {}), dict) or not isinstance(data.get("folders", []), list) or not isinstance(data.get("control_commands", {}), dict) or not isinstance(data.get("core_profiles", {}), dict) or not isinstance(data.get("active_cores", {}), dict):
            raise ValueError("Invalid configuration structure")
        return {"games": data.get("games", []), "commands": data.get("commands", {}), "folders": data.get("folders", []), "control_commands": data.get("control_commands", {}), "core_profiles": data.get("core_profiles", {}), "active_cores": data.get("active_cores", {})}
    except (OSError, ValueError) as exc:
        raise ValueError(f"Could not read configuration {path}: {exc}") from exc


def save_config(config: dict, path: Path | None = None) -> None:
    path = path or data_dir() / "config.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(config, indent=2, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)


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
            if path.suffix.lower() in SYSTEMS[system]:
                games.append({"name": path.stem, "system": system, "path": str(path.absolute())})
    return sorted(games, key=lambda game: (game["name"].casefold(), game["path"]))


def discover_emulator(system: str) -> str | None:
    """Find known standalone programs on PATH; never download or execute them."""
    candidates = {
        "Game Boy / Color": [("mgba-qt", [])],
        "Game Boy Advance": [("mgba-qt", [])],
        "GameCube": [("dolphin-emu", ["-e"])],
        "Wii": [("dolphin-emu", ["-e"])],
    }
    for executable, arguments in candidates.get(system, []):
        path = shutil.which(executable)
        if path:
            quote = (lambda value: '"' + value.replace('"', '') + '"') if sys.platform == "win32" else shlex.quote
            return " ".join([quote(path), *arguments, "{game}"])
    return None


def parse_command(template: str) -> list[str]:
    """Parse and validate an executable command without invoking a shell."""
    args = shlex.split(template, posix=sys.platform != "win32")
    if sys.platform == "win32":
        # shlex retains wrapping quotes in Windows mode.
        args = [a[1:-1] if len(a) >= 2 and a[0] == a[-1] and a[0] in "\"'" else a for a in args]
    if not args:
        raise ValueError("Choose an emulator executable.")
    executable = args[0]
    if not (Path(executable).is_file() or shutil.which(executable)):
        raise ValueError(f"Emulator executable not found: {executable}")
    return args


def retroarch_command(executable: str, core: str) -> str:
    """Construct a command for a user-selected RetroArch executable and core."""
    if not Path(executable).is_file():
        raise ValueError("RetroArch executable not found.")
    if not Path(core).is_file():
        raise ValueError("Core file not found.")
    arguments = [executable, "-L", core, "{game}"]
    if sys.platform == "win32":
        return subprocess.list2cmdline(arguments)
    return shlex.join(arguments)


def command_for_game(game: dict, commands: dict, profiles=None, active=None) -> str:
    """Use game override, selected core, then system command, in that order."""
    override = game.get("command", "").strip()
    if override:
        return override
    system = game["system"]
    selected = (active or {}).get(system)
    if selected:
        match = next((profile for profile in (profiles or {}).get(system, []) if profile["core"] == selected), None)
        if match is None:
            raise ValueError("Selected core is no longer registered. Choose a core in the Cores page.")
        return retroarch_command(match["executable"], match["core"])
    return commands.get(system, "")


def build_command(template: str, game_path: str) -> list[str]:
    """Expand a command without invoking a shell. {game} must be its own argument."""
    args = parse_command(template)
    if args.count("{game}") != 1:
        raise ValueError('Command must contain {game} exactly once as a separate argument.')
    if not Path(game_path).is_file():
        raise ValueError("Game file no longer exists.")
    return [game_path if arg == "{game}" else arg for arg in args]
