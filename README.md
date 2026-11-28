# Open Game Library

An early desktop game-library frontend for Linux, Windows and macOS. It organizes your own game files and launches them with separately installed emulators or RetroArch/libretro cores. This project does **not** include an emulator, cores, game files, firmware, BIOS files, or decryption tools. Console support depends on the emulator and game; adding an extension here does not guarantee it will work.

## Run

Install Python 3.10 or newer with Tk support. On Ubuntu, if Tk is missing, install `python3-tk`. From this folder run:

```sh
python3 -m emulator_frontend.app
```

1. In **Library**, select a console under **System for new folder**. Choose **Add folder** and select a folder containing games for that console. Scanning is recursive and does not follow directory symlinks. GameCube and Wii share extensions, so select the correct console and folder for each.
   Scans run in the background and can be cancelled. Successfully scanned folders are remembered; **Refresh folders** scans them again and adds new games. Refresh does not remove missing games, and a game manually removed from the library can be added again by a refresh. Use **Manage remembered folders** to stop scanning a folder. If any folder is unavailable, refresh reports an error and leaves the library unchanged.
2. Install an emulator separately. In **Emulators**, **Find emulator** looks for mGBA on PATH for Game Boy systems and Dolphin on PATH for GameCube and Wii; it does not install software. **Browse** can select another executable, whose command may need additional arguments. Review and save a command for each console you use. `{game}` must appear exactly once as a separate argument. For example:
   - Standalone: `dolphin-emu -e {game}` (check the options supported by your installed version).
   - RetroArch on Linux: `retroarch -L "/path/to/dolphin_libretro.so" {game}`. Choose a core appropriate to that system. Windows cores commonly use `.dll` and macOS cores `.dylib`; paths and availability vary.
3. Select a game and press **Play selected**. Configuration and the list of file paths are saved in your user configuration directory (`~/.config/open-game-library` on Linux by default). Game files stay where they are.

### Controllers and input

Open **Controllers** and choose a system. The controller tester uses the SDL2 runtime, if installed, to show devices and button, axis, and hat activity. Connect a controller and select **Refresh devices**. It can test controllers that SDL2 and your operating system recognize, including compatible Xbox and Switch controllers and GameCube controllers connected through supported adapters. Detection does not guarantee that an emulator supports a device or adapter; some GameCube USB adapters use a special mode that is not exposed as an SDL joystick. Bluetooth, drivers, permissions, and adapter mode may require separate setup. On Linux, install your distribution's SDL2 runtime if the tester reports it missing. SDL2 is optional for launching games.

The keyboard and mouse field shows input received while that field has focus. To change gameplay bindings, player assignments, motion controls, or keyboard/mouse settings, enter and save a command to open the selected system's emulator, select **Open emulator**, and use that emulator's input settings. For example, if Dolphin is on PATH, the settings command can be `dolphin-emu`; then open its controller settings. The command is remembered separately for each system. Emulator commands may differ by installation. These settings are managed by the emulator: this frontend does not yet apply universal binding profiles, translate inputs, or verify that a game supports a particular input device.

At startup the app reads basic OS, CPU thread count and memory information and suggests a conservative starting profile. It does not change emulator settings or benchmark the GPU; tune settings in the emulator for each game. It does not scan your whole disk automatically. The user explicitly chooses each library folder.

Only use games and firmware you are entitled to use. Some emulators and games require separately obtained firmware or additional configuration. Check each emulator's documentation and license before redistribution.

## Project status

This is an initial prototype, not a finished RetroArch replacement. It has no bundled cores, universal binding profiles, save-state manager, artwork, automatic performance tuning, installers, or tested console compatibility. Linux is the initial development target; Windows and macOS are supported by design but have not yet been tested. Finding and displaying a very large library can still take time.

## Development

```sh
python3 -m unittest discover -s tests -v
```

See [ROADMAP.md](ROADMAP.md) for the next steps.
