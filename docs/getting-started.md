# Getting started

## Getting started

Install Python 3.10 or newer with Tk support. On Ubuntu, if Tk is missing, install `python3-tk`. From this folder run:

```sh
python3 -m emulator_frontend.app
```

1. In **Library**, select a console under **System for new folder**. Choose **Add game** for a single file, or **Add folder** to scan a folder containing games for that console. Scanning is recursive and does not follow directory symlinks. GameCube and Wii share extensions, so select the correct console and folder for each.
   Scans run in the background and can be cancelled. Successfully scanned folders are remembered; **Refresh** scans them again and adds new games. Refresh does not remove missing games, and a game manually removed from the library can be added again by a refresh. Use **Manage remembered folders** to stop scanning a folder. If any folder is unavailable, refresh reports an error and leaves the library unchanged.
2. Install an emulator separately. In **Advanced setup**, **Find emulator** looks for mGBA on PATH for Game Boy systems and Dolphin on PATH for GameCube and Wii; it does not install software. **Browse** can select another executable, whose command may need additional arguments. Review and save a command for each console you use. `{game}` must appear exactly once as a separate argument. For example:
   - Standalone: `dolphin-emu -e {game}` (check the options supported by your installed version).
   - RetroArch on Linux: `retroarch -L "/path/to/dolphin_libretro.so" {game}`. Choose a core appropriate to that system. Windows cores commonly use `.dll` and macOS cores `.dylib`; paths and availability vary.
3. To switch between installed libretro cores, open **Cores**, choose a system, and select **Add core**. Choose the RetroArch executable if prompted, then a core file. Add as many as you need for that system; select one and choose **Use selected**. Select **Use system default instead** to fall back to the system command in Advanced setup. Cores currently run in a separate RetroArch process; Savepoint does not yet host them directly. Core compatibility and required firmware are not checked. Flatpak and Steam installations may need a manually entered command in Advanced setup.
4. Select a game and press **Play selected**. Use **Game options** to mark a favorite or save a game-specific launch command; a blank command uses the selected core or system default. A game-specific command takes precedence over the selected core. The **Favorites** filter narrows the library. Configuration and the list of file paths are saved in your user configuration directory (`~/.config/open-game-library` on Linux by default). Game files stay where they are.

### Controllers and input

Open **Controllers** and choose a system. The controller tester uses the SDL2 runtime, if installed, to show devices and button, axis, and hat activity. Connect a controller and select **Refresh devices**. It can test controllers that SDL2 and your operating system recognize, including compatible Xbox and Switch controllers and GameCube controllers connected through supported adapters. Detection does not guarantee that an emulator supports a device or adapter; some GameCube USB adapters use a special mode that is not exposed as an SDL joystick. Bluetooth, drivers, permissions, and adapter mode may require separate setup. On Linux, install your distribution's SDL2 runtime if the tester reports it missing. SDL2 is optional for launching games.

The keyboard and mouse field shows input received while that field has focus. To change gameplay bindings, player assignments, motion controls, or keyboard/mouse settings, enter and save a command to open the selected system's emulator, select **Open emulator**, and use that emulator's input settings. For example, if Dolphin is on PATH, the settings command can be `dolphin-emu`; then open its controller settings. The command is remembered separately for each system. Emulator commands may differ by installation. These settings are managed by the emulator: this frontend does not yet apply universal binding profiles, translate inputs, or verify that a game supports a particular input device.

At startup the app reads basic OS, CPU thread count and memory information and suggests a conservative starting profile. It does not change emulator settings or benchmark the GPU; tune settings in the emulator for each game. It does not scan your whole disk automatically. The user explicitly chooses each library folder.

Only use games and firmware you are entitled to use. Some emulators and games require separately obtained firmware or additional configuration. Check each emulator's documentation and license before redistribution.


## Launch diagnostics

Each launch writes a log in the app configuration directory under `logs`. The **Diagnostics → View latest launch log** menu opens the latest log from the current app session. When using a selected RetroArch core, verbose host output is enabled. Logs can contain game paths and system information, so review them before sharing. A zero exit code alone does not establish that a game is playable.
