# Xbox 360 and Xbox One: path to integration

Last reviewed 2026-11-29. These are engineering targets, not playable features in Savepoint.

## Xbox 360

The experimental [Xenia Edge libretro core](https://docs.libretro.com/library/xenia_edge/) supports Linux and uses Vulkan 1.1 or D3D12; it does not require console BIOS. Savepoint's isolated libretro host currently implements software and experimental OpenGL rendering, but rejects the core's Vulkan context request. A previous test loaded Xenia Edge and observed that request, but no game was run.

The **This computer → Check Vulkan devices** action runs a separate process that creates a basic Vulkan instance and lists physical devices and their reported API versions. This establishes loader and device discovery only. The separate **Test Vulkan graphics queue** action creates a logical device, clears a small Vulkan image, copies it to a host-visible buffer, waits for completion, reads it back and checks the pixels, then releases its resources. On the development computer it completed on the GTX 970. It does not test required device features, extensions, presentation, a real game, or Savepoint's Vulkan host, and it may show software devices or duplicate entries. On the development computer the loader listed a GTX 970 reporting Vulkan 1.4.312 and a software renderer; this alone does not establish Xenia compatibility.

To make the core usable without RetroArch or a separate emulator application, implement and test the [libretro Vulkan hardware-render and negotiation interfaces](https://github.com/libretro/RetroArch/blob/master/libretro-common/include/libretro_vulkan.h) in Savepoint. The work includes instance/device and queue negotiation, supported extensions and features, synchronization and frame ownership, SDL window/surface presentation, resize, teardown, error handling, and GPU capability reporting. Follow with a small open-source Vulkan libretro test core, then a legally obtainable Xbox 360 homebrew test and real-game tests on supported hardware. Confirm audio, input and save behavior independently before calling it playable. A Vulkan device probe or test-image readback does not implement any of those interfaces.

## Xbox One

[XValkyrie](https://github.com/sammwyy/xvalkyrie) is an experimental Windows x86-64 compatibility layer; its authors state that Linux is unsupported and retail XVC packages cannot be decrypted. [WinDurango](https://github.com/WinDurango/WinDurango) is another experimental Windows/UWP translation-layer project. Their compatibility reports are upstream claims, not Savepoint test results. Neither project is a ready-to-load libretro core.

A possible Windows path is an isolated native-backend adapter using a supported reusable interface from a selected project, followed by graphics/input/audio/storage integration, licensing review, and tests with legitimately obtained, supported unpacked content. Those APIs and a working Savepoint integration have not been established. A Linux implementation requires a separately supported compatibility approach and substantial additional work; a Windows-only library does not automatically become a Linux backend. Keep the Xbox One category library-only until an engine and end-to-end tests exist. No engines, firmware, keys or games are bundled.
