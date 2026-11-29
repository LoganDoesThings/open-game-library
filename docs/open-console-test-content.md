# Open console boot and homebrew experiments

Tested 2026-11-28 in temporary directories on Linux with Savepoint's libretro host. These projects publish their own files; Savepoint does not bundle them. Their licenses and requirements differ, and their compatibility claims have not been independently established by this project.

## Original Xbox

- [Fancy Mouse Boot ROM](https://github.com/SnowyMouse/fancy-mouse-boot-rom), release 0.9.0, is a GPL replacement MCPX boot ROM. Its README lists different revisions and compatibility restrictions.
- [OXOS](https://github.com/kooscode/oxos), release 0.5.12, is an open-source replacement BIOS and kernel. OXOS documents using its BIOS in standalone xemu **without** an MCPX file. Its documented standalone setup is not automatically compatible with the libretro core.
- [xemu-dashboard](https://github.com/xemu-project/xemu-dashboard/releases/tag/v20260516-0955) provides a free dashboard image and a blank virtual disk for testing.
- [Cromwell](https://github.com/XboxDev/cromwell) is an open BIOS for Linux booting; it is not a drop-in retail game BIOS.

Using the xemu libretro nightly core `f3d554c`, Savepoint selected OpenGL and ran 600 host frames with Fancy Mouse rev1, OXOS, and the dashboard ISO, but the screenshot was a solid dark screen. This is **not** a verified Xbox boot or game. With OXOS and no MCPX file, the core rejected the content before launching: its current libretro wrapper checks for `mcpx_1.0.bin`, whereas OXOS documents leaving the boot ROM empty. With Fancy Mouse rev0 and Cromwell, the core aborted on an unaligned NVNET MMIO assertion. These outcomes establish only the tested configurations; they do not establish that any of these projects are generally broken. The blank disk was a separate download in a temporary directory, never the user's existing disk.

## PlayStation 3

The author of [Basic Water](https://github.com/utkuhalis/ps3-homebrew/releases/tag/v2.0.0) publishes a PS3 homebrew SELF. Its `basicwater.fake.self` SHA-256 was `2dd4b7b5eb94da0bba607fb675c21a0cf6e3ad8dd25ff8a036c1ca84b3f06768`. An isolated RPCS3 libretro test used this file and a copy of the Sony PS3 update that was already on the user's computer. The first capture showed a module-compilation screen. After compilation, the application log reported entering its main loop and completing a frame. A subsequent run completed 1,200 host frames, and its final screenshot showed the Basic Water flight-simulator screen. Audio output, controls, saves, longer stability, and commercial games were not tested. The RPCS3 log also reported memory-lock failures. This is a homebrew rendering/startup test, not evidence that commercial PS3 games work.

## Xbox 360

The [Xenia Edge core](https://docs.libretro.com/library/xenia_edge/) says no BIOS or firmware is required. Savepoint currently cannot provide its Vulkan hardware interface, so a bootable sample alone cannot validate Xbox 360 gameplay.
