# Project Savepoint roadmap

Project Savepoint is a working title. The following describes a Linux-first prototype and remaining work.

## Available in the prototype

- [x] Desktop library, individual-game and folder import, search, favorites, and background scans.
- [x] Register and switch libretro cores per system.
- [x] Catalog selected PlayStation 3–5 and Xbox through Xbox One formats with explicit compatibility status; none are validated as playable.
- [x] Experimental standalone libretro host with software frames and desktop OpenGL, SDL window, audio, fixed keyboard controls, pointer input, and isolated save directories.
- [x] Dolphin OpenGL startup test reaches Brawl’s save-file prompt; controls, saves and gameplay remain unverified.
- [x] Launch logs and a real DeSmuME/SoulSilver intro test without RetroArch.
- [x] Basic hardware detection, display controls, and validated DeSmuME thread and 3D resolution settings.
- [x] Prepare documented candidate-core system directories and import selected firmware without overwriting existing files; presence is not compatibility validation.
- [x] Synthetic core test for frame output and save RAM reload; rejects mismatched save sizes.

## Next priorities

### Newer consoles

- [ ] Implement and validate libretro hardware contexts, core options, firmware and writable storage required by experimental PS3, PS4, original Xbox, and Xbox 360 cores.
- [x] Identify experimental PS5 and Xbox One projects and document their integration and hardware limits.
- [ ] Complete the Windows laptop Xbox One bridge preflight: finish the pending Visual Studio 2022 Build Tools install, build the pinned bridge, and verify its capability and malformed-input checks. Do not treat preflight as gameplay validation.
- [ ] Prototype a native PS5 backend on compatible hardware and investigate a viable Linux Xbox One backend; both entries remain library-only.
- [ ] Validate real games, controller support, licensing, and Linux performance separately for each system.

### A reliable standalone core host

- [ ] Test full gameplay, audio quality, real save-and-reload, input and long sessions with DeSmuME and other cores.
- [ ] Implement additional libretro environment callbacks, core options, diagnostics, performance timing, audio buffering and safe teardown.
- [ ] Expand desktop OpenGL compatibility and implement Vulkan and other hardware contexts for cores that need them.
- [ ] Design save backups, recovery, atomicity, and import from existing emulators without overwriting originals.
- [ ] Validate core compatibility, firmware requirements, isolation, and graceful failure; review core licensing before bundling or distribution.

### Input, library, and accessibility

- [x] Connect SDL controllers to libretro input and add global editable keyboard and controller button bindings.
- [ ] Add player assignments, per-game profiles, configurable analog axes, and hot-plug handling.
- [ ] Test Xbox and Switch controllers and GameCube adapters on actual hardware.
- [ ] Improve scans with progress, incremental updates, and missing-file handling.
- [ ] Add artwork, per-game settings, and keyboard accessibility throughout the app.

### More devices

- [ ] Test Windows and macOS on real devices and in CI; the standalone host is currently Linux-tested only.
- [ ] Create installers and platform packages; evaluate signing and updates.
- [ ] Expand GPU detection and add measured, per-game performance profiling and recommendations.

## Known limits

Cores and games are not bundled in the repository. A core being selectable does not mean it works. Controller input and global bindings are experimental; physical Xbox, Switch and GameCube devices, player assignment, analog remapping and hot-plugging remain unvalidated. The host does not support Vulkan generally or the full libretro API yet; desktop OpenGL support is experimental. DS testing reached the intro but did not verify real gameplay, controls or save persistence. The local computer recommendation is not a benchmark and makes no settings changes.
