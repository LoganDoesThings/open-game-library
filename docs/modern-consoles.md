# PlayStation and Xbox systems

Savepoint can organize selected files for PlayStation 3, PlayStation 4, PlayStation 5, Xbox, Xbox 360, and Xbox One. **These are library categories, not verified emulation support.** Savepoint's standalone libretro host is experimental and still lacks important hardware-rendering and core APIs. One PS3 homebrew title has reached its main screen; no commercial games from these six systems have been tested in Savepoint. File-extension recognition does not establish that a game or core will run, and `.iso` and `.pkg` files are used by multiple systems; choose the intended system yourself.

| System | What is known | Savepoint status |
| --- | --- | --- |
| PlayStation 3 | An [RPCS3 libretro core](https://docs.libretro.com/library/rpcs3/) exists. It needs PS3 firmware and has substantial CPU/GPU requirements. | Category and selected file recognition; A PS3 homebrew title reached its main screen; commercial games, controls and saves remain unvalidated. |
| PlayStation 4 | An [experimental shadPS4 libretro core](https://github.com/WizzardSK/shadps4-libretro) exists; its project reports early testing and Vulkan requirements. | Category and selected file recognition; core is not tested here and host support is incomplete. |
| PlayStation 5 | Experimental PS5 projects exist, including [RPS5E](https://github.com/keklick1337/rps5e); no compatible PS5 core is integrated or validated here. | Library only; launching is disabled. |
| Original Xbox | An experimental [xemu libretro core](https://docs.libretro.com/library/xemu/) exists. It needs console files and a writable virtual hard disk; its documented game format is XISO. | Category and selected file recognition; Core loaded and OpenGL selected; a placeholder was rejected. No game or console boot files validated. |
| Xbox 360 | An experimental [Xenia Edge libretro core](https://docs.libretro.com/library/xenia_edge/) exists and requests Vulkan or Direct3D 12. | Category and selected file recognition; Core loaded and requested Vulkan; this host cannot provide it. No game validated. |
| Xbox One | Research projects such as [XValkyrie](https://github.com/sammwyy/xvalkyrie) are experimental and platform-specific. | Library only; no compatible core is integrated, and launching is disabled. |

Cores and firmware are not bundled or automatically downloaded by the app. The [Console setup page](console-setup.md) can prepare documented directories and copy selected user-provided files. The standalone host does **not** launch RetroArch or separate emulator apps. Adding a file or selecting a core does not automatically install a game, decrypt content, provide console firmware, set up game-specific storage, or ensure license compatibility. Obtain and use content and required system files you are entitled to use. Keep separate backups of writable console disks and saves before experimenting.

For PS3, the scanner recognizes `PS3_DISC.SFB`, `PARAM.SFO`, and selected image/package formats; it recognizes `EBOOT.BIN` as a specific entry point rather than treating every `.bin` as a game. It prefers the disc marker when a typical disc folder also contains metadata and an executable. PS4 and PS5 `EBOOT.BIN` entry points are also recognized. Xbox One `.xvc` entries are placeholders for organization; they are not decrypted or playable by Savepoint. These heuristics do not identify game updates and DLC or cover every format and folder layout.

A 512 MiB limit applies when a core asks the frontend to load an entire content file into RAM. Cores that support full-path loading are handed a path instead. The app exposes an `assets` directory to cores as a foundation for future content handling; this does not implement console installation or save management.

See [PS5 and Xbox One integration research](ps5-xbox-one-research.md) for candidate projects, hardware requirements and the proposed path to native integration.

See [the modern-console smoke test](modern-console-smoke-test.md) for the precise test conditions and outcomes.

See [Xbox 360 and Xbox One: path to integration](xbox-engine-path.md) for the Vulkan readiness check and remaining engine work.
