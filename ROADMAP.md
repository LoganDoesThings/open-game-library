# Project Savepoint roadmap

Project Savepoint is a working title. This roadmap tracks the prototype's direction, not a promise that every feature already works.

## Foundation — available in the prototype

- [x] Linux-first Python desktop interface with library, emulator, controller, and computer sections.
- [x] Add, search, and launch recognized game files through user-configured emulator commands.
- [x] Remember game folders and scan or refresh them in a cancellable background task.
- [x] Register and switch libretro cores per system using RetroArch as the temporary core host.
- [x] Discover mGBA and Dolphin on PATH and prepare commands for user-selected RetroArch cores.
- [x] Mark favorites and set per-game launch-command overrides.
- [x] Test SDL2 joystick input and keyboard / mouse input; open emulator control settings.
- [x] Display basic system details and a conservative recommendation.
- [x] Record local launch logs and verify a DeSmuME/SoulSilver intro on Linux; full gameplay remains untested.

## Next priorities

### Build the unified core host

- [ ] Implement the libretro frontend lifecycle and environment callbacks in Savepoint.
- [ ] Integrate video, audio, input, timing, and safe core shutdown; then support hardware-rendered cores.
- [ ] Test individual cores, firmware handling, saves, isolation, and compatibility before making direct hosting the default.
- [ ] Review licensing and packaging for each redistributable core.

### Make playing a game easier

- [ ] Test the full Linux setup with real emulators and representative games.
- [ ] Expand emulator and core discovery, compatibility checks, Flatpak support, configuration, and launch diagnostics.
- [ ] Improve scanning with progress, incremental updates, and missing-file handling.
- [ ] Add game details, artwork, and per-game emulator settings beyond launch commands.

### Make input feel seamless

- [ ] Integrate actual controller and keyboard bindings with supported emulators.
- [ ] Add player assignments and per-game profiles.
- [ ] Test Xbox and Switch controllers and GameCube adapters on real hardware, including connection and adapter modes.
- [ ] Check keyboard navigation and accessibility throughout the interface.

### Improve performance and reliability

- [ ] Add GPU-aware information and measured, transparent recommendations before attempting automatic tuning.
- [ ] Design save and backup management without overwriting existing emulator saves.
- [ ] Add broader integration tests and clear diagnostics.
- [ ] Review third-party licenses, redistribution permissions, firmware requirements, and core security before bundling dependencies.

### Bring the app to more devices

- [ ] Test Windows and macOS on real devices and in CI.
- [ ] Create platform packages and installers; investigate signing and updates.
- [ ] Validate Linux desktop compatibility and packaging across distributions.

## Known limits

No emulators or cores are bundled today. Controllers and games may behave differently between emulators; input profiles are not yet applied by the frontend. The system recommendation is not a benchmark and does not change settings. Windows and macOS have not been tested.
