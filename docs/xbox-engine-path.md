# Xbox 360 and Xbox One: path to integration

Last reviewed 2026-11-29. These are engineering targets, not playable features in Savepoint.

## Xbox 360

An experimental Vulkan core bridge (automatically enabled by the app for Xbox 360,
or via `SAVEPOINT_EXPERIMENTAL_VULKAN=1` for the host directly)
has since negotiated a shared device with Xenia and produced a screenshot of
the Xbox Live Arcade startup sequence from the Super Meat Boy trial on Linux.
That was a bounded, network-isolated test using dummy audio and an isolated
profile. Gameplay, input, sound, long runs, and ordinary app launch remain
unverified. The bridge has limited synchronization and image-format support;
it must not be treated as general Vulkan
or Xbox 360 compatibility.

An automated bounded test exercised the app's launch method for the Super Meat
Boy trial with the bridge enabled by the app itself. The isolated Linux worker
ran 400 host frames and captured the ESRB opening screen. The test used dummy
video and audio, so a visible game window, interactive controls, and sound have
not been verified through that launch path.

A subsequent isolated 1,000-host-frame run of the same trial rendered Super
Meat Boy's autosave warning and the Team Meat opening screen. Screenshots and
logs are retained in the local Media-drive test folder, not in the repository.
SDL used dummy video and audio, and no controls or save behavior were tested.
The test logs reported slow frame capture and a GPU ringbuffer error at teardown;
startup images are not evidence of playable performance or stable gameplay.

The experimental [Xenia Edge libretro core](https://docs.libretro.com/library/xenia_edge/) supports Linux and uses Vulkan 1.1 or D3D12; it does not require console BIOS. Savepoint has a limited Vulkan bridge, tested on Linux through the Super Meat Boy trial's opening screens. D3D12 and broad Vulkan compatibility are not implemented.

The **This computer → Check Vulkan devices** action runs a separate process that creates a basic Vulkan instance and lists devices, API versions, combined graphics/compute queues and whether the swapchain extension is advertised. The swapchain check is informational; actual presentation requires checking a particular surface. The separate **Test Vulkan graphics queue** action creates a logical device, clears a small Vulkan image, copies it to a host-visible buffer, waits for completion, reads it back and checks the pixels, then releases its resources. On the development computer it completed on the GTX 970. Neither check tests Xenia's full feature requirements, presentation, a real game, or Savepoint's Vulkan host, and devices may include software or duplicates. On 2026-11-29 the GTX 970 reported Vulkan 1.4.312, a combined graphics/compute queue and the swapchain extension; this does not establish Xenia compatibility.

The **Test Vulkan window support** action creates a hidden SDL Vulkan
window and surface in an isolated process, checks whether a combined
graphics/compute queue supports presentation to that surface, and destroys
the resources. On the development computer the GTX 970 reported support for
queue family 0. The test does not create a swapchain or submit or present a
frame, and does not implement the libretro Vulkan interface. A dummy SDL video
driver was also tested and returned a controlled failure. **Test Vulkan
frame presentation** goes one step further: in a separate process it creates
a logical device and swapchain, acquires an image, fills it from a synthetic
source image, and submits it to the presentation queue using semaphores. On 2026-11-29 the GTX 970
accepted a 64×64 frame without reporting a presentation error. The window is
hidden and the test does not verify visible pixels. It does not yet handle
core-owned images, long-running frame synchronization, swapchain recreation,
or the libretro negotiation/render interfaces required by Xenia.

A later extension clears a separate synthetic Vulkan source image, blits it
to the swapchain image, and, when the surface permits transfer-source usage,
checks a small pixel readback before presentation. On the development GTX 970,
that readback matched the expected red pixels. This is a single same-queue
test image, not a frame supplied by an emulator core; source-image ownership,
cross-queue synchronization and actual libretro callbacks remain unimplemented.
An optional visible test window can be run from source with
`python3 -m emulator_frontend.vulkan_surface --present --visible`.
On the development desktop, the user confirmed seeing the red test window;
the automated swapchain readback also matched the expected pixels. This does
not validate game rendering or the libretro interface.

An isolated test on 2026-11-29 loaded the Linux nightly Xenia Edge core
`074d3f0` / libretro `6acda17` (SHA-256
`8cf8ac05bf76b710e7edd3bf9ac3b2b2bccf96132c1bf4a6e159822f97123526`)
with a deliberately invalid synthetic XEX. The core requested Vulkan hardware
context type 6, which Savepoint rejected before content could be evaluated.
The test did not run an Xbox 360 title. Its isolated logs and test files are
outside the repository.

Another isolated test on 2026-11-29 used a community-hosted [Super Meat Boy
Xbox 360 trial](https://digiex.net/threads/super-meat-boy-xbox-360-arcade-trial-download.7045/).
The ZIP passed its CRC check and contained one extensionless `LIVE` package;
the ZIP SHA-256 was `154bd9332214f372415902d3e6a13a95bef5a205cb16690091adc840aa2a85`,
and the extracted package SHA-256 was
`ce2d74ac05fb4b123fd725214f71f5be4c73e9d38a604a4a2086126ded2ac848`.
These checks do not prove authenticity, distribution rights or safety. A
network-isolated Linux process, with only the selected core and game mounted
read-only and temporary writable storage, again failed at the unsupported Vulkan
context request. The game did not boot; the core's ability to read this package
format also remains unverified.

Savepoint can now identify extensionless `LIVE`, `PIRS` and `CON ` package
candidates when scanning Xbox 360 folders. To add one manually, select **All
files** in the file chooser. The four-byte signature only identifies a possible
package; it does not validate the file or establish that the selected core can
load it. Xenia Edge's advertised extensions and package handling vary by build.

To make the core usable without RetroArch or a separate emulator application, implement and test the [libretro Vulkan hardware-render and negotiation interfaces](https://github.com/libretro/RetroArch/blob/master/libretro-common/include/libretro_vulkan.h) in Savepoint. The work includes instance/device and queue negotiation, supported extensions and features, synchronization and frame ownership, SDL window/surface presentation, resize, teardown, error handling, and GPU capability reporting. Follow with a small open-source Vulkan libretro test core, then a legally obtainable Xbox 360 homebrew test and real-game tests on supported hardware. Confirm audio, input and save behavior independently before calling it playable. A Vulkan device probe or test-image readback does not implement any of those interfaces.

## Xbox One

[XValkyrie](https://github.com/sammwyy/xvalkyrie) is an experimental Windows x86-64 compatibility layer; its authors state that Linux is unsupported and retail XVC packages cannot be decrypted. [WinDurango](https://github.com/WinDurango/WinDurango) is another experimental Windows/UWP translation-layer project. Their compatibility reports are upstream claims, not Savepoint test results. Neither project is a ready-to-load libretro core.

A possible Windows path is an isolated native-backend adapter using a supported reusable interface from a selected project, followed by graphics/input/audio/storage integration, licensing review, and tests with legitimately obtained, supported unpacked content. Savepoint has an optional [XValkyrie preflight bridge and a gated Windows execution prototype](xvalkyrie-bridge.md). The normal app does not enable it, and the Windows bridge build and preflight passed in CI, but guest execution is untested. A working Savepoint execution integration has not been established. A Linux implementation requires a separately supported compatibility approach and substantial additional work; a Windows-only library does not automatically become a Linux backend. Keep the Xbox One category library-only until an engine and end-to-end tests exist. No engines, firmware, keys or games are bundled.
