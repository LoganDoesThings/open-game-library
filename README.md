<p align="center">
  <img src="assets/project-banner.svg" alt="Project Savepoint — a game library project, built for Linux first with cross-platform goals" width="100%">
</p>

<p align="center">
  <strong>A calm, personal home for your game collection.</strong><br>
  A desktop frontend for organizing games and launching the emulators you choose.
</p>

<p align="center">
  <a href="#getting-started">Getting started</a> &nbsp;·&nbsp;
  <a href="#what-works-today">Features</a> &nbsp;·&nbsp;
  <a href="ROADMAP.md">Roadmap</a> &nbsp;·&nbsp;
  <a href="docs/getting-started.md">Setup guide</a>
</p>

> **Early prototype** · Project Savepoint is a temporary working title. The app currently calls itself **Open Game Library**. Linux is the first development target; Windows and macOS remain untested.

---

## The idea

Bring games from different systems into one simple library, with accessible controls and an experience that feels at home on Linux. The longer-term goal is a polished, cross-platform frontend that makes emulator setup, controllers, and performance easier to manage.

The goal is to run interchangeable libretro cores within one app. Today the prototype uses one separately installed RetroArch as its core host; direct core hosting inside Savepoint is not implemented. It can also launch separately installed emulators through advanced commands. It does not currently include an emulator, cores, games, firmware, BIOS files, or decryption tools. Compatibility depends on the emulator, its configuration, and the individual game.

## What works today

| Area | Current prototype |
| :--- | :--- |
| **Library** | Add individual games or search folders, scan in the background, refresh remembered folders, mark favorites, and launch a selected game. |
| **Systems** | Recognizes selected file extensions for Game Boy / Color, Game Boy Advance, Nintendo DS, Nintendo 3DS, GameCube, and Wii. File recognition is not a compatibility guarantee. |
| **Emulators** | Register multiple libretro cores per system and switch between them using RetroArch as the current host. Advanced launch commands can be set per system or game. |
| **Input** | Test SDL2-recognized controllers, keyboard, and mouse; open an emulator to configure its controls. |
| **Computer** | Show basic operating-system, CPU, and memory information with a conservative starting recommendation. |

## Getting started

You need Python 3.10+ with Tk, an emulator installed separately, and your own game files. SDL2 is optional for controller testing.

```bash
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
python3 -m emulator_frontend.app
```

On Ubuntu, install `python3-tk` if Tk is missing. In the app, choose a system and add a game folder, then use **Cores** to add and select a compatible installed core. Use **Advanced setup** for other launch commands. The [setup guide](docs/getting-started.md) walks through emulator commands, controller testing, and library behavior.

## Where it's going

- **A smoother first run** — guided emulator and core discovery, clearer diagnostics, and easier setup.
- **Better input** — real per-emulator binding integration and controller testing on physical Xbox, Switch, and GameCube hardware.
- **A richer library** — artwork, incremental scans, missing-file handling, and per-game settings.
- **Performance that makes sense** — GPU-aware recommendations and measured, transparent adjustments.
- **More platforms** — real-device testing and packaged releases for Linux, Windows, and macOS.

See the [full roadmap](ROADMAP.md) for the current priorities and outstanding work, and the [RetroArch comparison](docs/retroarch-comparison.md) for the design research. See the [Nintendo DS test notes](docs/ds-test.md) for a real startup check.

## Develop

```bash
python3 -m unittest discover -s tests -v
```

Configuration is stored in the user's configuration directory; game files stay in their original locations. This project is in active development and has not been validated for game compatibility across its listed systems. Use game files and firmware you are entitled to use, and check third-party emulator and core licenses before redistribution.
