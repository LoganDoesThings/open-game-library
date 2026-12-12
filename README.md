<p align="center">
  <img src="assets/project-banner.svg" alt="Project Savepoint — one library, many systems" width="100%">
</p>

<p align="center"><strong>One library. Your choice of cores. Your games.</strong><br>
A Linux-first desktop library and experimental standalone libretro host.</p>

<p align="center">
  <a href="https://github.com/LoganDoesThings/open-game-library/actions/workflows/linux-distro-smoke.yml"><img src="https://github.com/LoganDoesThings/open-game-library/actions/workflows/linux-distro-smoke.yml/badge.svg" alt="Linux source tests"></a>
  <a href="https://github.com/LoganDoesThings/open-game-library/actions/workflows/windows-source-smoke.yml"><img src="https://github.com/LoganDoesThings/open-game-library/actions/workflows/windows-source-smoke.yml/badge.svg" alt="Windows source tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/project%20code-MIT-8f1d2c" alt="Project code license: MIT"></a>
</p>

<p align="center">
  <a href="https://logandoesthings.github.io/open-game-library/">Documentation site</a> ·
  <a href="https://github.com/LoganDoesThings/open-game-library/wiki">Wiki</a> ·
  <a href="#getting-started">Get started</a> ·
  <a href="docs/console-support.md">Console status</a> ·
  <a href="ROADMAP.md">Roadmap</a> ·
  <a href="https://github.com/LoganDoesThings/open-game-library/releases">Releases</a>
</p>

> **Early development:** Savepoint can launch selected third-party cores, but a successful startup is not a promise of playable games. Input, audio, saves and stability still need testing for each core and title. Switch, PS5 and Xbox One are library-only; normal game launch is disabled for them.

## What is Savepoint?

Savepoint is a work-in-progress desktop app for organizing games and switching between compatible cores for each system. Its own host connects those cores to a window, audio, input and local save directories using SDL2. It does not need RetroArch or open a separate emulator application for its libretro path.

Cores, games, firmware and BIOS files are **not included**. Use compatible files you have the right to use, and check each core's requirements and license separately. A separate host process is not a security sandbox.

| In the app | Current capabilities |
| --- | --- |
| **Library** | Import games or folders, search, favorite and scan for additions. |
| **Cores** | Register and switch compatible libretro cores per system. Software rendering and desktop OpenGL are experimental; Xbox 360 has a limited experimental Vulkan path. |
| **Displays & input** | Configurable keyboard and SDL controller bindings, a GameCube-style keyboard layout for Wii games, stacked or side-by-side DS/3DS screens, and experimental mouse touch. The Wii keyboard and 3DS homebrew keyboard have been tested; physical controllers need testing. |
| **Saves & diagnostics** | Separate per-game data folders, exposed save RAM, and launch logs. Isolated Wii and 3DS tests have restored data; behavior varies by game and core. |
| **Console setup** | Prepare system folders and import selected firmware. Optional Wii homebrew SD setup can create or import an image without replacing an existing one. |
| **Performance** | Hardware information, display settings and selected DeSmuME options; automatic settings are starting points, not benchmarks. |

## Where it stands

| Platform or system | Evidence so far |
| --- | --- |
| **Linux** | Primary development target. A local experimental AppImage ran Wii and 3DS tests; the owner confirmed keyboard input and audible game audio. Other distributions need testing. |
| **Windows** | An experimental x64 ZIP has passed build, checksum and packaged-host startup checks. Real games and devices need testing. |
| **macOS** | Homebrew source preview and selected source CI checks. No tested desktop release. |
| **DS / 3DS** | The owner reported saving and reloading SoulSilver successfully. 3DS homebrew was played with a keyboard and audible audio; an isolated score was saved and restored with simulated input. Commercial 3DS games remain unverified. |
| **GameCube / Wii** | GameCube homebrew frame tests passed. The owner completed a Brawl match using the keyboard and confirmed audible audio; additional game modes and save/reload need testing. |
| **Xbox 360 / PS3** | Limited Linux startup or homebrew tests; gameplay, audio, input and saves remain unverified. Xbox 360 uses an experimental Vulkan bridge. |
| **Xbox One / PS5 / Switch** | Library entries and, for some formats, inspection only. Normal game launching is disabled. |

The full [console support list](docs/console-support.md) describes each category and its limits. The [3DS guide](docs/nintendo-3ds-testing.md) covers dual screens, the homebrew display workaround and encrypted content.

## Getting started

For a source install, you need Python 3.10 or newer with Tk, the SDL2 runtime, a compatible libretro core and your game files. On Ubuntu, install `python3-tk` if Tk is missing.

```bash
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
python3 -m emulator_frontend.app
```

1. In **Library**, select a system and add a game or folder.
2. In **Cores**, select the same system, add a compatible core and choose **Use selected**.
3. Return to **Library**, select the game and choose **Play selected**. Check **Diagnostics** if it fails to start.

See the [getting started guide](docs/getting-started.md) for controls, saves and troubleshooting, or the [Linux distribution guide](docs/linux-distributions.md) for installation details. The public [GitHub Releases](https://github.com/LoganDoesThings/open-game-library/releases) page currently has the older alpha.1 prerelease; alpha.4 remains a draft pending redistribution review. A newer tested Linux build is local only. A Windows ZIP contains an EXE **and supporting files** and must be extracted in full. See [package validation](docs/package-validation.md) for the differences.

<details>
<summary><strong>How the pieces connect</strong></summary>

![Architecture: Savepoint's library launches a separate core host that connects a compatible core to SDL and local data](assets/savepoint-architecture.svg)

</details>

## What's next

- Expand 3DS commercial-game and save testing, test additional Wii modes and save/reload, and continue DS testing.
- Validate packages on real devices and complete third-party redistribution review.
- Continue Xbox One Windows bridge research and a trusted compatible title test.
- Test physical controllers and add player assignments and per-game input profiles.

See the [compatibility evidence matrix](docs/compatibility-matrix.md) and [roadmap](ROADMAP.md) for the full list.

## Documentation

| Guide | What it covers |
| --- | --- |
| [Getting started](docs/getting-started.md) | Library, cores, controls, saves and logs |
| [Console setup](docs/console-setup.md) · [Console status](docs/console-support.md) | System files, tested paths and limits |
| [3DS testing](docs/nintendo-3ds-testing.md) · [Wii notes](docs/wii-test.md) | Dual screens, encrypted games and Wii tests |
| [Controllers](docs/controller-support.md) · [Brawl keyboard guide](docs/brawl-keyboard.md) · [Performance](docs/performance.md) | Input setup, game controls and available settings |
| [Windows](docs/windows-validation.md) · [macOS](docs/macos.md) · [Linux](docs/linux-distributions.md) | Platform-specific setup and validation |
| [Xbox engineering](docs/xbox-engine-path.md) · [Xbox One bridge](docs/xvalkyrie-bridge.md) | Experimental modern-console work |
| [Package validation](docs/package-validation.md) · [Build packages](packaging/README.md) | Artifact checks, limits and build instructions |
| [Project files](PROJECT-FILES.md) | Repository map and local data locations |

## Contributing & licensing

Run the test suite with `python3 -m unittest discover -s tests -v`. Changes to
`main` go through pull requests with required Windows and Linux source checks;
passing CI does not establish game compatibility. Savepoint's own code and
documentation use the [MIT License](LICENSE); optional integrations and bundled
dependencies have separate terms described in [third-party notices](THIRD-PARTY-NOTICES.md).
See [CONTRIBUTING.md](CONTRIBUTING.md) for reporting and development guidance, and [SECURITY.md](SECURITY.md) for private vulnerability reporting.
