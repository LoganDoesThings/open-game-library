# Project Savepoint roadmap

Project Savepoint is a working title. The following describes a Linux-first prototype and remaining work.

## Available in the prototype

- [x] Desktop library, individual-game and folder import, search, favorites, and background scans.
- [x] Register and switch libretro cores per system.
- [x] Catalog selected PlayStation 3–5 and Xbox through Xbox One formats with explicit compatibility status. Limited PS3, original Xbox and Xbox 360 startup tests reached screens; full gameplay is not validated.
- [x] Experimental standalone libretro host with software frames and desktop OpenGL, SDL window, audio, fixed keyboard controls, pointer input, and isolated save directories.
- [x] The owner completed a Brawl match with GameCube-style keyboard input and audible audio; earlier isolated tests created and recognized an initial save. Other modes and full game save/reload remain unverified.
- [x] Launch logs and a real DeSmuME/SoulSilver intro test without RetroArch.
- [x] Basic hardware detection, display controls, and validated DeSmuME thread and 3D resolution settings.
- [x] Prepare documented candidate-core system directories and import selected firmware without overwriting existing files; presence is not compatibility validation.
- [x] Synthetic core test for frame output and save RAM reload; rejects mismatched save sizes.
- [x] Stacked and side-by-side DS/3DS display, window fitting, and pointer mapping for supported cores.
- [x] Azahar 3DS homebrew reached screens and exited cleanly; one synthetic lower-screen touch was verified. Commercial gameplay remains unverified.

## Next priorities

1. On Linux, test physical 3DS touch, commercial 3DS games, Wii game save/reload
   and additional Brawl modes. Expand optional Wii homebrew virtual SD support.
   A compatible decrypted title is needed for the pending Omega Ruby test.
2. Complete redistribution review for the rebuilt Windows/Linux draft packages,
   then test real games and devices on Windows and macOS as available.
3. Continue Xbox One bridge preflight and a trusted compatible Windows title
   trial; Xbox One normal Play remains disabled until validated.
4. Resume physical controller testing and per-game input profiles after the
   game-launch foundations are stable.

### Linux work on the project desktop

- [ ] Verify physical 3DS dual-screen pointer interaction and Wii game saves and
  reload in normal launches. Brawl keyboard input and audible audio were tested
  by the owner; additional modes and physical controllers remain unverified.
- [x] Provide a non-destructive Wii virtual SD setup flow that preserves existing
  images and shows where they are stored; some homebrew requires a different layout.
- [ ] Test AppImage and ZIP startup on actual desktop sessions across Linux
  distributions; check graphics, file access and saves before claiming support.
- [ ] Improve core startup diagnostics and validate additional libretro host
  callbacks against real cores as issues are reproduced.
- [ ] Test PS4 on a Linux machine with AVX2 and a compatible Vulkan driver.
  The current desktop's i7-2600 lacks AVX2 required by the tested upstream
  x86-64 shadPS4 build; this is a hardware constraint for that build.

### Newer consoles

- [ ] Implement and validate libretro hardware contexts, core options, firmware and writable storage required by experimental PS3, PS4, original Xbox, and Xbox 360 cores.
- [x] Identify experimental PS5 and Xbox One projects and document their integration and hardware limits.
- [ ] Complete the Windows laptop Xbox One bridge preflight and test a trusted compatible unpacked title. The pinned bridge and synthetic checks passed in Windows CI; laptop gameplay remains unverified.
- [ ] Prototype a native PS5 backend on compatible hardware and investigate a viable Linux Xbox One backend; both entries remain library-only.
- [ ] Validate real games, controller support, licensing, and Linux performance separately for each system.

### A reliable standalone core host

- [ ] Test full gameplay, audio quality, real save-and-reload, input and long sessions with DeSmuME and other cores.
- [ ] Implement additional libretro environment callbacks, core options, diagnostics, performance timing, audio buffering and safe teardown.
- [ ] Expand desktop OpenGL compatibility and implement Vulkan and other hardware contexts for cores that need them.
- [x] Open an existing per-game save folder without creating or changing save data.
- [x] Copy and verify per-game saves; recover to a new folder without overwriting live saves.
- [ ] Evaluate guided save import and recovery into live folders with safeguards, including import from other emulators.
- [ ] Evaluate core-supported save states separately from in-game saves; verify failure and compatibility behavior before exposing them.
- [ ] Validate core compatibility, firmware requirements, isolation, and graceful failure; review core licensing before bundling or distribution.

### Input, library, and accessibility

- [x] Connect SDL controllers to libretro input and add global editable keyboard and controller button bindings.
- [ ] Add player assignments, per-game profiles, configurable analog axes, and hot-plug handling.
- [ ] Test Xbox and Switch controllers and GameCube adapters on actual hardware.
- [ ] Improve scans with progress, incremental updates, and missing-file handling.
- [ ] Add artwork, per-game settings, and keyboard accessibility throughout the app.
- [ ] Add a controller-navigable library after physical controller input is validated.

### More devices

- [ ] Test real cores and gameplay on Windows and macOS; Windows package startup and synthetic execution and selected macOS source CI already passed.
- [ ] Create installers and platform packages; evaluate signing and updates.
- [ ] Expand GPU detection and add measured, per-game performance profiling and recommendations.

## Known limits

Cores and games are not bundled in the repository. A core being selectable does not mean it works. Controller input and global bindings are experimental; physical Xbox, Switch and GameCube devices, player assignment, analog remapping and hot-plugging remain unvalidated. The host does not support Vulkan generally or the full libretro API yet; desktop OpenGL support is experimental. DS testing reached the information menu with simulated input but did not verify gameplay, physical controls or save persistence. The local computer recommendation is not a benchmark and makes no settings changes.
