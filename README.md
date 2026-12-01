<p align="center"><img src="assets/project-banner.svg" alt="Project Savepoint — a game library project" width="100%"></p>

<p align="center"><strong>Your library. Your cores. Your own app.</strong><br>A Linux-first desktop frontend with an experimental standalone libretro host.</p>

<p align="center"><a href="#getting-started">Getting started</a> &nbsp;·&nbsp; <a href="docs/linux-distributions.md">Linux distributions</a> &nbsp;·&nbsp; <a href="docs/macos.md">macOS preview</a> &nbsp;·&nbsp; <a href="ROADMAP.md">Roadmap</a> &nbsp;·&nbsp; <a href="PROJECT-FILES.md">Project file guide</a></p>

> **Early prototype.** Linux source installs are documented for Debian/Ubuntu, Fedora, and Arch families; distro CI smoke tests pass on selected images, not every listed distribution. Limited core frame tests are not full gameplay. Windows has an experimental package and macOS has a Homebrew source preview; neither is a supported general release.

## The idea

One simple library for games from different systems, with interchangeable libretro cores hosted by Savepoint itself. Newer PlayStation and Xbox entries are library categories with substantial emulation work still required. The project includes a small standalone host using SDL2 for a game window, audio, and basic input, with experimental desktop OpenGL support for compatible cores. Savepoint does **not** require RetroArch. Cores are third-party software and must be obtained separately; this repository does not contain cores, games, firmware, or BIOS files.

## How everything connects

![Project Savepoint architecture flowchart: user files and devices go through the desktop UI to a separate libretro host, SDL2, a compatible core, and local app data](assets/savepoint-architecture.svg)

The same flowchart appears on the [documentation site](https://logandoesthings.github.io/open-game-library/#architecture). The [console support list](docs/console-support.md) explains which systems are currently just library categories and which have only had limited startup tests.

For the latest dual-screen, 3DS homebrew and encrypted-game findings, see the [Nintendo 3DS testing guide](docs/nintendo-3ds-testing.md).

| Area | Current prototype |
| :--- | :--- |
| **Library** | Add individual games and folders, search, favorite, and run games. |
| **Cores** | Register and switch installed libretro core files for each system. The experimental host supports software frames and a limited desktop OpenGL path; other core APIs and Vulkan remain unfinished. |
| **Input** | SDL joystick input for up to four players, configurable libretro button and keyboard mappings, and experimental mouse pointer input. Physical controllers and platform-specific mappings still need testing. |
| **Save data** | The host provides per-game local directories and handles libretro save RAM when a core exposes it. DeSmuME save behavior needs actual gameplay testing; keep independent backups. |
| **Console setup** | Prepare documented system folders and import selected user-provided firmware files, including optional DS and Game Boy BIOS files, without overwriting existing files. |
| **Modern-console inspection** | Inspect XVD headers and optionally use RPS5E’s PS5 SELF header parser; neither feature runs games. |
| **Performance** | Hardware information, automatic starting settings, display scaling, and supported DeSmuME 3D controls. |

## Console support

See the [console support list](docs/console-support.md) for each system and its current test status.

## Documentation site

Visit the [Savepoint documentation site](https://logandoesthings.github.io/open-game-library/) for setup, current platform status, features, and the roadmap. Its source is maintained in [`docs/`](docs/index.html).

## Getting started

You need Python 3.10+ with Tk, the SDL2 runtime, a compatible libretro core and your own game files.

```bash
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
python3 -m emulator_frontend.app
```

On Ubuntu, install `python3-tk` if Tk is missing. Add a game from **Library**, then add and select an appropriate core in **Cores**. The [setup guide](docs/getting-started.md) lists current controls, save locations, diagnostics, and limitations.

For package-manager commands and the current Linux distro test matrix, see
[Linux installation and distro compatibility](docs/linux-distributions.md).
The [macOS Homebrew source preview](docs/macos.md) is not a tested desktop
release. See [controller connection and compatibility notes](docs/controller-support.md)
for Xbox, DualShock 4, Switch, GameCube, and Wii controller details.

## What's next

Physical controller testing, player assignments and per-game profiles, reliable save handling, broader core compatibility, hardware-accelerated rendering, and real platform testing are priorities. See the [roadmap](ROADMAP.md), [performance guide](docs/performance.md), [modern-console status](docs/modern-consoles.md), [Xbox engine path](docs/xbox-engine-path.md), [file inspection](docs/modern-console-inspection.md), [XValkyrie preflight](docs/xvalkyrie-bridge.md), [console setup](docs/console-setup.md), [DS test notes](docs/ds-test.md), and [Wii test notes](docs/wii-test.md). Linux packaging details are in the [build guide](packaging/README.md). See the [Rust and Python core-host experiment](benchmarks/README.md) for measured results and limitations.

## License

Savepoint’s own code and documentation are available under the [MIT License](LICENSE). The optional RPS5E inspector is separately licensed under GPL-2.0-only; bundled dependencies and third-party cores have their own licenses. See [third-party notices](THIRD-PARTY-NOTICES.md).

## Security

See [SECURITY.md](SECURITY.md) for supported versions, safe reporting guidance,
and how to submit vulnerability reports privately through GitHub.

## Develop

```bash
python3 -m unittest discover -s tests -v
```

Linux is the primary target. See [Windows validation](docs/windows-validation.md) for the experimental Windows test scope and [macOS setup](docs/macos.md) for the Homebrew source preview and its validation limits. Use game files and firmware you are entitled to use, and review individual cores' licenses before redistribution.
