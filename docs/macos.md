# macOS source preview

macOS support is a development preview, not a supported or packaged release.
No macOS desktop, emulator-core, controller, audio, or gameplay validation has
been completed. CI checks the Python tests, Tk import, and Homebrew SDL2 library
on macOS 15/26 Apple Silicon and macOS 26 Intel runners. Its first run passed
on macOS 15 and macOS 26 Apple Silicon, but exposed a Homebrew Python link
conflict on the Intel runner. Even a green source test would not certify the
GUI or any emulator core.

## Install prerequisites with Homebrew

Install Homebrew and Python 3.10+ with Tk if needed, clone the repository, and
install SDL2:

```sh
git clone https://github.com/LoganDoesThings/open-game-library.git
cd open-game-library
brew bundle --file=packaging/macos/Brewfile
```

The Brewfile installs SDL2. Use a Python distribution that includes Tk; the
Python.org macOS installer is one option. The launcher prefers `python3.13`
when available, otherwise `python3`, and checks that Tk is importable.
Launch from the checkout:

```sh
./packaging/macos/Start-Savepoint.command
```

Or start it directly with your Python executable:

```sh
python3 -m emulator_frontend.app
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
  session, Homebrew SDL2, and Python 3.10+ with Tk.
- Apple Silicon and Intel Macs need separate core binaries; neither has had a
  real core/game run validated here.
- Rendering, controller mapping, audio output, save persistence, packaging,
  permissions, and upgrades need testing on actual macOS hardware.

Do not treat the macOS source preview as general platform support until those
checks have been completed.
