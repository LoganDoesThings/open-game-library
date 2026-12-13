# Getting started

Savepoint runs libretro cores in its own experimental host; RetroArch is not needed. For source installs, install Python 3.10 or newer with Tk, and the SDL2 runtime. Compatible core libraries and game files must be obtained separately. Some cores have additional native dependencies or require firmware. For Linux distribution-specific commands, see [Linux installation](linux-distributions.md); macOS source setup is documented as a preview in [macOS setup](macos.md).

```sh
python3 -m emulator_frontend.app
```

Select a library card to see its system and selected core. Use **Cards / list** to change the view; in compact windows this action is under **More**.

1. In **Library**, choose the game system and select **Add game** or **Add folder**. Folder scanning uses file extensions and cannot identify an unknown console from its contents. GameCube and Wii share extensions, so select the correct system.
2. In **Cores**, choose the same system, select **Add core**, and pick its installed libretro core library. Select it and choose **Use selected**. You may add and switch between multiple cores for a system. The app does not verify compatibility or install firmware.
3. Return to **Library**, choose the game and select **Play selected**. The host runs in a separate Savepoint process; it does not start another emulator application. This process separation is not a security sandbox.

PlayStation 3–5 and Xbox through Xbox One are available as library categories, but are not validated as playable. Some are explicitly library-only. See [modern-console status](modern-consoles.md).

For published downloads, see [GitHub Releases](https://github.com/LoganDoesThings/open-game-library/releases). The public alpha.1 is older than the alpha.4 draft and the more recently tested local Linux build; neither newer build is published. Redistribution review is pending. The Windows ZIP must be extracted in full before running `Savepoint/Savepoint.exe`; it is not a standalone executable. See the [package validation notes](package-validation.md) for the exact checks and limitations.

## Console setup

Use **Console setup** to prepare documented system folders and import selected firmware files. Cores and most firmware are separate and console support remains experimental. See [console setup](console-setup.md) for the paths and requirements.

## Controls and limits

The standalone host maps keyboard and SDL controller/joystick input to libretro controls. Open **Controllers** to test connected devices, remap keyboard keys, and configure generic joystick mappings. SDL-recognized standard gamepads use a normalized button layout; virtual-device tests cover this translation, but physical Xbox, DualShock 4, Switch, GameCube, and Wii controllers have not been tested end to end. Bluetooth pairing is handled by the operating system. See [controller support and connection notes](controller-support.md), including the optional Wii Remote HIDAPI path. Hot-plugging, rumble, motion controls, and per-game player assignments are not implemented. Experimental mouse pointer input is also available. The host supports software-rendered frames, experimental desktop OpenGL, and a limited experimental Vulkan bridge for Xbox 360 launches. Many core options, devices, and libretro features are not implemented. Compatibility is not guaranteed.

For Wii games that support a GameCube controller, the Dolphin core can use a
GameCube-style keyboard layout. See the [key map](controller-support.md#wii-games-with-a-gamecube-style-keyboard)
and the **Wii Dolphin controller mode** setting in **Performance**. Wii Remote
support remains experimental, and motion controls are not implemented.

For compatible Azahar `.3dsx` homebrew, an optional audio placeholder can be prepared from **Diagnostics**; see [3DS testing](nintendo-3ds-testing.md). It is not firmware.

For DeSmuME and Azahar, **Performance → DS / 3DS screen layout** selects stacked
or side-by-side screens on the next launch. The game window preserves the
combined screen proportions as it is resized. Click and drag on the lower
screen (the right screen in side-by-side mode) to send pointer input to the
core; black borders do not register touches. Touch behavior and rendering can
vary between cores and games, and other cores may ignore this layout setting.
Keyboard directions also act as the left analog stick when no analog input is
active, which provides a basic Circle Pad control for 3DS games.

## Trying Xbox 360

Choose **Xbox 360** in the library, add your game and register a compatible Xenia Edge libretro core under **Cores**. For an extensionless Xbox Live Arcade package, choose **All files** in the file chooser. Select the registered core using **Use selected**, then select the game and **Play selected**. The experimental Vulkan bridge is automatically enabled for Xbox 360 launches. It was startup-tested on Linux with one Super Meat Boy trial; Windows, gameplay, audio, controllers, saves, and other games remain unvalidated. A separate worker is not a security sandbox. Use an isolated copy of game data and keep independent backups of saves.

## Performance

Open **Performance** to choose the display renderer, filter, window scale, and supported DeSmuME 3D settings. Auto is a conservative starting point; settings apply to the next launch. See the [performance guide](performance.md) for behavior, limits, and local test results.

## Saves and diagnostics

Choose a game in Library, then use **Diagnostics → Open selected game save folder** to open an existing save folder. The app does not create one just to open it. Close games in every Savepoint window and emulator before copying: file copies are not an atomic snapshot of a running game.

**Diagnostics → Back up selected game saves…** makes a uniquely named folder at a location you choose outside Savepoint’s live saves directory, copies the save data, and records and checks file hashes. **Recover save backup to new folder…** verifies those hashes while copying into a new folder. It never installs data over your live saves: inspect the recovered `data` folder and retain an independent backup before manually moving anything. Failed or interrupted operations leave an `INCOMPLETE.txt` marker and must not be used. Symbolic links and special files are not supported. Backups copy the entire per-game folder, which may include large virtual SD or disk images; ensure the destination has enough space. Checksums detect file changes but do not authenticate who created a backup. The copies are not encrypted; choose a private location, and keep a separate backup on another device. Closing Savepoint during a copy can leave an incomplete folder.

The host creates a per-game save directory under the app configuration directory (`~/.config/open-game-library/saves` on Linux by default). Core-specific files and libretro save RAM stay there; saves from other emulator applications are not automatically imported. The host writes exposed save RAM on normal exit and refuses to overwrite a save with an unexpected size. Real-game save and restore, crashes, and every core's save behavior have not been validated, so retain independent backups of saves.

See [troubleshooting](troubleshooting.md) for common issues and information to collect.

Each launch produces a log under `logs` in the same configuration directory. Use **Diagnostics → View latest launch log** to see the latest log from the current session. Logs may contain file paths and computer details; review before sharing.

For the tested mGBA GBA core, Savepoint supports the observed case where a
32 KiB save is loaded into an initial 128 KiB buffer. If the core does not
later report the original 32 KiB size, Savepoint refuses to replace that save.
Other unexpected size mismatches remain blocked. Back up saves independently;
this check is not a guarantee of compatibility with every core or game.

## Library behavior

Scans run in the background and can be cancelled. Successfully scanned folders are remembered; **Refresh** adds new games but does not remove missing ones. A removed game can reappear on refresh. **More → Manage folders** stops future scanning of a folder. The **More** menu also keeps secondary actions accessible in compact windows. If a remembered folder is unavailable, refresh reports an error and leaves the library unchanged. A game file is never deleted when removed from the library.
