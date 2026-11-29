> Historical note: this comparison describes an earlier prototype that used RetroArch as a host. Savepoint now has its own experimental standalone libretro host; see the current [README](../README.md) and [roadmap](../ROADMAP.md).

# RetroArch comparison and design notes

This comparison is based on the official Libretro documentation. Savepoint currently launches other programs as subprocesses; it is not a libretro frontend and does not itself implement the libretro API. RetroArch is a libretro frontend: cores supply functionality through the libretro API while RetroArch handles the frontend services. See the [core development overview](https://docs.libretro.com/development/cores/developing-cores/) and [RetroArch command-line guide](https://docs.libretro.com/guides/cli-intro/).

| Capability | RetroArch | Savepoint prototype |
| --- | --- | --- |
| Emulation | Loads libretro cores directly and supplies frontend services. | Launches RetroArch with a user-selected core; users can switch between registered cores for each system. Direct core hosting is planned but not implemented. |
| Library | Database-based and manual scanning, playlists, optional thumbnails. | User-selected folder scans based on extensions, search and favorites. No title database or thumbnail service. |
| Launch settings | Supports core, folder, and content-specific overrides. | System-wide command with an optional per-game launch-command override; it does not edit emulator settings. |
| Input | Controller autoconfiguration, remaps, and hotkeys. | SDL2 input tester; mappings are still configured in the emulator. |
| In-game tools | Quick Menu offers save states, remaps, shaders and other features when supported. | Relies on the launched emulator; no in-app pause menu or save-state management. |
| Platforms | Distributed for many platforms. | Linux-first prototype; Windows and macOS remain untested. |

Sources: [importing content](https://docs.libretro.com/guides/import-content/), [playlists and thumbnails](https://docs.libretro.com/guides/roms-playlists-thumbnails/), [configuration overrides](https://docs.libretro.com/guides/overrides/), [controller autoconfiguration](https://docs.libretro.com/guides/controller-autoconfiguration/), and [Quick Menu](https://docs.libretro.com/guides/quick-menu/).

## Design decisions

- Use RetroArch's documented `-L` command-line interface to launch an installed core with a selected game. A guided setup chooses the executable and core files; the user must choose a compatible core and install any required firmware. Flatpak and Steam launch forms require manually entered commands for now.
- Provide game-specific launch commands with system-level fallback. These are Savepoint commands, not RetroArch `.cfg` overrides; RetroArch still manages its own per-core and per-game configuration.
- Provide favorites as a simple library filter. This is not an import or implementation of RetroArch playlists.
- Continue manual, system-selected scans. The scanner uses extensions, not RetroArch's database, checksums, serials, or automatic console detection. Shared disc-image extensions must be assigned to the correct system by the user.
- Prefer evaluating proven libretro integration over reimplementing emulators. Directly hosting cores would require video/audio synchronization, input, hardware rendering, core lifecycle, platform packaging, and a licensing review; it is future work, not present functionality.
