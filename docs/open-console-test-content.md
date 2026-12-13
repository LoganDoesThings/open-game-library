# Open console boot and homebrew experiments

Tested 2026-11-28 in temporary directories on Linux with Savepoint's libretro host. These projects publish their own files; Savepoint does not bundle them. Their licenses and requirements differ, and their compatibility claims have not been independently established by this project.

## Original Xbox

- [Fancy Mouse Boot ROM](https://github.com/SnowyMouse/fancy-mouse-boot-rom), release 0.9.0, is a GPL replacement MCPX boot ROM. Its README lists different revisions and compatibility restrictions.
- [OXOS](https://github.com/kooscode/oxos), release 0.5.12, is an open-source replacement BIOS and kernel. OXOS documents using its BIOS in standalone xemu **without** an MCPX file. Its documented standalone setup is not automatically compatible with the libretro core.
- [xemu-dashboard](https://github.com/xemu-project/xemu-dashboard/releases/tag/v20260516-0955) provides a free dashboard image and a blank virtual disk for testing.
- [Cromwell](https://github.com/XboxDev/cromwell) is an open BIOS for Linux booting; it is not a drop-in retail game BIOS.

Using the xemu libretro nightly core `f3d554c`, Savepoint selected OpenGL and ran 600 host frames with Fancy Mouse rev1, OXOS, and the dashboard ISO, but the screenshot was a solid dark screen. This is **not** a verified Xbox boot or game. With OXOS and no MCPX file, the core rejected the content before launching: its current libretro wrapper checks for `mcpx_1.0.bin`, whereas OXOS documents leaving the boot ROM empty. With Fancy Mouse rev0 and Cromwell, the core aborted on an unaligned NVNET MMIO assertion. These outcomes establish only the tested configurations; they do not establish that any of these projects are generally broken. The blank disk was a separate download in a temporary directory, never the user's existing disk.

On 2026-11-29, a separate Linux test used community-supplied MCPX and modified
BIOS images with the xemu project's dashboard disc and fresh preformatted disk.
The MCPX image matched xemu's published MD5 fingerprint. Savepoint's libretro
host initialized OpenGL and a frame captured during an extended run showed the
xemu dashboard with an Xbox DVD detected. Some other captures were solid color,
so presentation and capture stability remain to be investigated. This is a
dashboard boot, not a game or gameplay validation. The core identified itself
as xemu `0.8.136-53 478b4f4`, libretro `7cea3a5`; the tested core SHA-256 was
`da3d827b8262ef7a11ba54654485c7f279aa64cb56b45e16cbf4c87de9ac163f`.
All boot files and the writable disk were kept outside the project in an
isolated test profile; none are distributed with Savepoint.

In the same isolated profile, an Internet Archive Halo: Combat Evolved USA
Rev 1 XISO matched the archive metadata's SHA-1
`dbf613567abf003fa0775ffa9679c044b92c0e5e`. This checks the transfer against
that metadata, not the image's provenance. Using the same core, boot files,
and GPU, a 4,500-frame run reached the profile and difficulty menus. A second
8,400-frame run recognized the created profile and reached the campaign opening
cinematic. The harness simulated Start presses, captured frames at intervals,
and used SDL's dummy audio driver; both runs exited with code zero. Actual
controller and keyboard interaction, audio output, player movement, long-term
stability, and in-game save/reload were not tested. At the time of this test,
the host did not provide gamepad input or analog stick mapping. The later
experimental input bridge remains unvalidated with physical devices, so this
result does not establish that Halo or Xbox games are playable in Savepoint.
The game and boot files remain outside the repository and are not distributed
with the project.

## PlayStation 3

The author of [Basic Water](https://github.com/utkuhalis/ps3-homebrew/releases/tag/v2.0.0) publishes a PS3 homebrew SELF. Its `basicwater.fake.self` SHA-256 was `2dd4b7b5eb94da0bba607fb675c21a0cf6e3ad8dd25ff8a036c1ca84b3f06768`. An isolated RPCS3 libretro test used this file and a copy of the Sony PS3 update that was already on the user's computer. The first capture showed a module-compilation screen. After compilation, the application log reported entering its main loop and completing a frame. A subsequent run completed 1,200 host frames, and its final screenshot showed the Basic Water flight-simulator screen. Audio output, controls, saves, longer stability, and commercial games were not tested. The RPCS3 log also reported memory-lock failures. This is a homebrew rendering/startup test, not evidence that commercial PS3 games work.

## Xbox 360

The [Xenia Edge core](https://docs.libretro.com/library/xenia_edge/) says no BIOS or firmware is required. Savepoint currently cannot provide its Vulkan hardware interface, so a bootable sample alone cannot validate Xbox 360 gameplay.

## December 5 Xbox 360 homebrew follow-up

On the Linux project desktop, the experimental Vulkan bridge ran the locally
held Anarch360 homebrew for 360 frames and reached its menu. The dummy audio
backend accepted 272,512 frames. A second 720-frame run delivered simulated
A and Start callback values but remained on the menu. This confirms neither
audible sound nor gameplay, physical controls, saving, or compatibility with
other Xbox 360 titles.

## December 12 creator-published 3DS homebrew checks

On the project owner's Linux desktop, creator releases of [PocketFarm v1.3.1](https://github.com/jonatasfernandespimenta/PocketFarm3DS/releases/tag/v1.3.1) and [flow3ds v1.1.0](https://github.com/xpxcd-14/flow3ds/releases/tag/v1.1.0) were downloaded separately from the project and checked against their GitHub release SHA-256 digests. Azahar 2127.1 ran each for 600 frames using isolated profiles, simulated input, and SDL's dummy audio device. PocketFarm reached character creation; flow3ds reached its level menu. Both runs reported zero audio frames. These are startup checks, not proof of gameplay, save/reload, audible sound, or absence of malicious behavior. Test files and screenshots are local and are not included in Savepoint.

A separate creator-published [Pong DS v1.1.0](https://pongds.aldatsa.eus/)
was downloaded from the developer's GitLab repository; its SHA-256 matched the
repository's file metadata. DeSmuME ran it for 600 frames in an isolated
profile and the language-selection screen appeared. The dummy-audio run
reported silent samples. Gameplay, touch, saves, audible audio and behavior on
other systems remain unverified. The game is separate from Savepoint and was
not committed to this repository.
