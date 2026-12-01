# macOS source preview

macOS support is a development preview, not a supported or packaged release.
No macOS desktop, emulator-core, controller, audio, or gameplay validation has
been completed. The workflow being added for macOS checks the Python tests and
whether Homebrew's Tk and SDL2 libraries load on macOS 15/26 Apple Silicon and
macOS 26 Intel runners; its first run is pending, and even a green result would
not certify the GUI or any emulator core.

## Install prerequisites with Homebrew

Install Homebrew if needed, clone the repository, and install the declared
dependencies:

```sh
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
brew bundle --file=packaging/macos/Brewfile
```

The Brewfile installs `python-tk@3.13` and `sdl2`. Launch from the checkout:

```sh
./packaging/macos/Start-Savepoint.command
```

Or start it directly:

```sh
"$(brew --prefix python@3.13)/bin/python3.13" -m emulator_frontend.app
```

The launcher sets the Homebrew SDL2 library path for the app and its core
worker. The first run may require macOS permission to open Terminal or access
selected game files. Cores are separate native libraries and must be obtained
for macOS and the correct CPU architecture; Linux `.so` cores cannot be used.
The experimental Vulkan path is not a macOS compatibility promise.

Savepoint stores macOS user data under
`~/Library/Application Support/open-game-library`. Games and console firmware
are not included. Use files and system data you are entitled to use.

## Current gaps

- There is no signed/notarized `.app`, Homebrew formula/tap, or macOS release.
- The Homebrew setup is source-based and currently requires a working Terminal
  session and Homebrew-managed Python/Tk/SDL2.
- Apple Silicon and Intel Macs need separate core binaries; neither has had a
  real core/game run validated here.
- Rendering, controller mapping, audio output, save persistence, packaging,
  permissions, and upgrades need testing on actual macOS hardware.

Do not treat the macOS source preview as general platform support until those
checks have been completed.
