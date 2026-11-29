<p align="center"><img src="assets/project-banner.svg" alt="Project Savepoint — a game library project" width="100%"></p>

<p align="center"><strong>Your library. Your cores. Your own app.</strong><br>A Linux-first desktop frontend with an experimental standalone libretro host.</p>

<p align="center"><a href="#getting-started">Getting started</a> &nbsp;·&nbsp; <a href="ROADMAP.md">Roadmap</a> &nbsp;·&nbsp; <a href="docs/getting-started.md">Setup guide</a></p>

> **Early prototype.** Project Savepoint is a temporary name. The standalone host has been tested on Linux with one DeSmuME core and a SoulSilver intro; it is not a finished or broadly compatible emulator.

## The idea

One simple library for games from different systems, with interchangeable libretro cores hosted by Savepoint itself. Newer PlayStation and Xbox entries are library categories with substantial emulation work still required. The project includes a small standalone host using SDL2 for a game window, audio, and basic input. Savepoint does **not** require RetroArch. Cores are third-party software and must be obtained separately; this repository does not contain cores, games, firmware, or BIOS files.

| Area | Current prototype |
| :--- | :--- |
| **Library** | Add individual games and folders, search, favorite, and run games. |
| **Cores** | Register and switch installed libretro core files for each system. The experimental host currently supports a limited software-rendered subset of the libretro API. |
| **Input** | Fixed keyboard controls and experimental mouse pointer input. The SDL controller tester exists, but gamepad input and binding changes are not connected to the standalone host yet. |
| **Save data** | The host provides per-game local directories and handles libretro save RAM when a core exposes it. DeSmuME save behavior needs actual gameplay testing; keep independent backups. |
| **Console setup** | Prepare documented system folders and import selected user-provided firmware files without overwriting existing files. |
| **Performance** | Hardware information, automatic starting settings, display scaling, and supported DeSmuME 3D controls. |

## Getting started

You need Python 3.10+ with Tk, the SDL2 runtime, a compatible libretro core and your own game files.

```bash
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
python3 -m emulator_frontend.app
```

On Ubuntu, install `python3-tk` if Tk is missing. Add a game from **Library**, then add and select an appropriate core in **Cores**. The [setup guide](docs/getting-started.md) lists current controls, save locations, diagnostics, and limitations.

## What's next

Controller input and editable bindings, reliable save handling, broader core compatibility, hardware-accelerated rendering, and real platform testing are priorities. See the [roadmap](ROADMAP.md), [performance guide](docs/performance.md), [modern-console status](docs/modern-consoles.md), [console setup](docs/console-setup.md), and [DS test notes](docs/ds-test.md). Linux packaging details are in the [build guide](packaging/README.md). See the [Rust and Python core-host experiment](benchmarks/README.md) for measured results and limitations.

## Develop

```bash
python3 -m unittest discover -s tests -v
```

Linux is the initial target; Windows and macOS are untested. Use game files and firmware you are entitled to use, and review individual cores' licenses before redistribution.
