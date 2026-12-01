# Linux installation and distro compatibility

Savepoint is a Python/Tk desktop application with an SDL2-based experimental
libretro host. There are no Python package dependencies. The source install
uses your distribution's Python, Tk, and SDL2 packages; the application does
not install emulator cores, games, BIOS files, or firmware.

## Install from source

Use the package manager for your distribution, then run Savepoint with the
same Python interpreter that has Tk installed.

### Debian, Ubuntu, Pop!_OS, Linux Mint, elementary OS, and Zorin OS

```sh
sudo apt update
sudo apt install python3 python3-tk libsdl2-2.0-0 git
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
python3 -m emulator_frontend.app
```

### Fedora

```sh
sudo dnf install python3 python3-tkinter SDL2 git
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
python3 -m emulator_frontend.app
```

### Arch Linux and Arch-based distributions

```sh
sudo pacman -Syu --needed python tk sdl2 git
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
python -m emulator_frontend.app
```

openSUSE, SteamOS, and other distributions may run the source version when
their Python, Tk, SDL2, and graphics-driver packages are compatible. Their
package names and platform behavior have not yet been verified here. On SteamOS,
use Desktop Mode and do not disable its read-only protections just to install
Savepoint.

## Portable Linux builds

The project also builds an x86-64 AppImage and ZIP. These currently inherit
native library requirements from their build environment; building one file
does not make it compatible with every Linux distribution. Check the release
notes and checksums, and use the source install above if the portable artifact
does not launch.

The automated distro smoke-test workflow checks source tests and Tk/SDL2
loading on Debian 12/13, Ubuntu 22.04/24.04, Fedora 45, and Arch Linux. Its
GitHub-hosted matrix passed on all six images. Local container checks have
also passed on Debian 12, Ubuntu 22.04, Fedora 45, and Arch Linux; this does
not certify their desktop sessions, graphics, or game support. Green CI is
package/runtime coverage, not a GUI, emulator-core, or game compatibility
certification.

The following 15 distributions/releases are the initial install targets, not
a claim that all have been tested or ranked by market share.

## Compatibility status

| Distribution / family | Install route | Verification status |
| --- | --- | --- |
| Debian 12 | APT source install | CI and local container smoke tests passed; desktop not tested |
| Debian 13 | APT source install | CI smoke test passed; desktop not tested |
| Ubuntu 22.04 | APT source install | CI and local container smoke tests passed; desktop not tested |
| Ubuntu 24.04 | APT source install | CI smoke test passed; desktop not tested |
| Pop!_OS 22.04 | APT source install | Ubuntu-family path only; not separately tested |
| Pop!_OS 24.04 | APT source install | Ubuntu-family path only; not separately tested |
| Linux Mint 21.x | APT source install | Ubuntu-family path only; not separately tested |
| Linux Mint 22.x | APT source install | Ubuntu-family path only; not separately tested |
| Fedora 45 | DNF source install | CI and local container smoke tests passed; desktop not tested |
| Arch Linux | pacman source install | CI and local container smoke tests passed; desktop not tested |
| Manjaro | pacman source install | Arch-family path only; not separately tested |
| EndeavourOS | pacman source install | Arch-family path only; not separately tested |
| openSUSE Tumbleweed | Distro package names need confirmation; source setup not documented yet | Not yet tested |
| SteamOS 3 | Prefer Desktop Mode; do not disable read-only protections to install dependencies | Not yet tested |
| Bazzite | Immutable Fedora-based system; native dependency/install path needs validation | Not yet tested |

No separate `.deb`, `.rpm`, Arch package, or Flatpak is published today.
Flatpak is deferred until core/game file access, controller devices, graphics,
and writable save paths can be designed and tested without granting excessive
sandbox permissions. The Linux AppImage/ZIP are extra options, but their ABI
baseline is tied to their build environment and they are not yet a universal
binary promise.

Passing CI means the application tests run and the required UI/audio libraries
can be loaded in that image. It does not show that Savepoint starts a graphical
window in every desktop session, that a particular core works, or that any
game is playable. See [console support](console-support.md) for per-system
evidence.

## Contributing distro results

Include the distribution and release, architecture, desktop/session (X11 or
Wayland), package format, Python/Tk/SDL2 versions, GPU/driver, and exact
results. Keep these separate: application startup, a core's first frames,
interactive gameplay, input, audible sound, and save/reload are different
levels of testing.
