# Performance settings

The **Performance** page contains display and selected core settings. Changes apply to the next game launch. Automatic mode is a conservative starting point, not a benchmark or guarantee. Savepoint does not overclock, change system-wide power settings, install drivers, or modify other applications.

- **Display renderer:** `auto` tries SDL's accelerated renderer, then software; `accelerated` requires acceleration and reports failure if unavailable; `software` chooses the SDL software renderer. This setting applies to presentation of software frames; cores requesting hardware OpenGL use a separate experimental context.
- **Image filter:** `nearest` preserves hard pixel edges; `linear` smooths the scaled image. Neither raises the emulated game's internal resolution.
- **Initial window scale:** opens the window at 1x–4x the core-reported image size (bounded to 4096 pixels per dimension). It changes the window, not the core's graphics detail.
- **DS / 3DS screen layout:** selects stacked or side-by-side screens for supported cores.
- **DeSmuME 3D renderer threads:** `auto` selects two when the OS reports at least four logical CPUs, otherwise uses the core default. You can select the core default or 1–4 threads explicitly. More workers may use more CPU and are not necessarily faster for every game.
- **Azahar 3DS internal resolution:** choose native, 2x, 3x, or 4x for compatible 3DS cores. Native uses 400×240 for the top screen; 2x renders it at 800×480. This improves 3D edges, not the detail of every texture or 2D element. Higher settings cost GPU resources and can make a game less smooth. Start at 2x and return to native if performance drops.
- **Azahar 3DS custom textures:** disabled by default. To try a compatible texture pack, select the 3DS game in Library and choose **More → Open 3DS texture folder**. Place the pack's folder named for that game's 16-digit title ID inside the opened folder, with its texture images inside that title-ID folder. Then select `enabled` here, save settings, and restart the game. Pack instructions should identify the correct title ID for the game and region. To turn the pack off, select `disabled` and restart. Packs are external content, vary in quality and compatibility, and can affect loading times and performance. Each game has its own data folder; moving or renaming a game can change its folder. Back up saves separately before moving game files.
- **DeSmuME 3D internal resolution:** native, 2x, 3x, or 4x. Higher values can improve 3D detail but use more resources; some DS elements may not benefit. Set back to native if performance suffers.
- **DeSmuME external BIOS / firmware:** requests the core's external files when enabled; supply compatible files separately.
- **Wii Dolphin controller mode:** selects the experimental GameCube device for Wii launches or leaves the core's default. See the [keyboard layout and limitations](controller-support.md#wii-games-with-a-gamecube-style-keyboard).
- **Dolphin internal resolution:** `native`, `2x`, or `3x` requests a higher internal rendering resolution when the Dolphin core advertises it. Higher settings can improve sharpness but cost GPU resources and can reduce speed; return to native if the game stutters. The core reports the selected option in the launch log.

At the end of a game session, the launch log reports average host loop rate,
the number of frames taking more than twice the target interval, and the
longest loop interval. This is a diagnostic for that session, not a full
benchmark or a measurement of physical display refresh.

The host applies the DeSmuME settings only if the selected core advertises the option and requested value. Unsupported settings fall back to the core's advertised default and are reported in the launch log. Dolphin can request the experimental desktop OpenGL path, but these settings do not implement Vulkan, save-state management, or other unsupported core features. **This computer** shows CPU and memory information; GPU detection is best effort (NVIDIA's management tool or Linux PCI data), and detection does not prove that a particular API or core works.

## Local test

On the project owner's Intel i7-2600 / NVIDIA GTX 970 Linux computer, an unthrottled headless SoulSilver intro test used the same DeSmuME core, 300 warmup frames and 3,600 measured frames. Two runs each produced the following mean processing rates: one worker 484.67, two workers 496.20, and four workers 504.57 frames per second. The final framebuffer hashes matched. Four workers consumed more process CPU time in this test. The differences are small, the sample is limited, and this is not a displayed frame-rate or whole-game test. Two workers were chosen as a conservative default for machines reporting at least four logical CPUs; users can change it. Results are in [the JSON record](../benchmarks/results/desmume-threads-linux-x86_64.json).

Separately, isolated 900-frame runs of SoulSilver initialized SDL's accelerated renderer and completed with both the automatic settings (native resolution, two workers) and a manual test (2x internal resolution, four workers, linear filter). Logs reported the expected core settings and frame dimensions. These tests did not validate gameplay, controller input, save/reload, or audio quality. Desktop OpenGL support and the limited Xbox 360 Vulkan bridge are experimental; general Vulkan and other hardware interfaces remain incomplete.
