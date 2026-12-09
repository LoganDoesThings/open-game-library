# Wii / Dolphin OpenGL startup test

On 2026-11-28, Savepoint's experimental desktop OpenGL host was tested on the project owner's Linux x86-64 computer (Intel i7-2600 and NVIDIA GTX 970). The test used the user's Super Smash Bros. Brawl `.rvz` and a Dolphin libretro nightly core reporting `2609.0.159+a91b1d311d`. A copy of the locally installed Dolphin system data was supplied in an isolated temporary configuration directory. This is a startup check, not a compatibility certification; core and system-data versions were not verified as matching.

The standalone host created an OpenGL 3.3 context, ran 1,800 core frames, and captured a frame showing the game's prompt to create a save file. It exited with code 0. The test did not activate the prompt or confirm controller input, save creation/reload, audible sound quality, performance, or gameplay. Existing user saves were not used. Individual games and other hardware may behave differently.

A synthetic OpenGL libretro core separately tests context initialization, framebuffer presentation, screenshot output, teardown, and a clean failure with SDL's dummy video driver. The host supports a limited desktop OpenGL subset and a separate experimental Vulkan path for Xbox 360; general Vulkan, OpenGL ES, Direct3D, context loss and many libretro interfaces remain unimplemented. Framebuffer size is bounded. A GPU-capable libretro core and any necessary system data are separate downloads and are not bundled.

## Later homebrew check

Pingus Wii stalled when its data was missing from Dolphin's virtual SD card.
With its bundled data placed in an isolated virtual SD image, it reached its
menu, completed 120 frames and exited cleanly. This original test used a
manually prepared image. Input, audio, saves and gameplay were not verified.

On December 2, after the desktop's NVIDIA driver mismatch was resolved, a
fresh isolated test initially stalled with an empty SD image. After adding
Pingus's own data under `apps/pingus/data` in the isolated image, the game
displayed its menu, ran 300 frames and exited cleanly. Audio was disabled for
the test; input, gameplay and saves were not verified. This test did not modify
the user's original SD images.

On December 4, a copy of the prepared image was used in an isolated profile
with the Linux AppImage host. Pingus completed 600 frames and exited normally
using the default audio configuration. A separate source-host run opened an
SDL PulseAudio device at 48,000 Hz and completed 180 frames. This does not
verify audible sound, physical input, save/reload or gameplay.

A later muted source-host test using SDL's dummy audio backend received and
queued 144,144 audio frames over 180 game frames. This verifies that the core
sent samples to the host and SDL accepted them, not that samples were audible
or non-silent, nor that audio output works on a user's speakers.

## Where the virtual SD image is stored

The tested Dolphin libretro build stores its image in the **per-game save
directory**, at `User/Load/WiiSD.raw`. This is separate from the shared
`system/dolphin-emu` support files. Savepoint derives each save directory from
the absolute game path, so moving the game changes the directory. Existing
images can contain valuable data: back them up before editing them, and do not
modify an image while the core is running.

On Linux, find the save directory for a selected game with the same Python used
to run Savepoint (replace the example with the exact game path):

```sh
python3 -m emulator_frontend.libretro_host --help
python3 -c 'import hashlib,os,sys; from pathlib import Path; from emulator_frontend.core import data_dir; p=Path(sys.argv[1]).absolute(); print(data_dir()/"saves"/hashlib.sha256(os.fsencode(str(p))).hexdigest()[:20]/"User"/"Load")' '/path/to/boot.dol'
```

An SD image is optional for normal Wii game launches. Some homebrew programs
expect files such as assets or configuration on a virtual card, and Dolphin may
create an image itself. An SD image is a file on your computer, not a physical
card requirement. Savepoint does not require SD import before launching a game.

To import an existing, prepared image, close the game, select its Wii library
entry, and choose **Wii SD (optional)…**. Savepoint copies the selected image in the
background and refuses to replace an existing one. After creation or import,
Savepoint shows the image location and can open its containing folder. Select
the same game and choose **Wii SD (optional)…** again to find an existing image.
A basic boot-sector check
does not establish that the image or its contents will work. The core version
may use a different layout; check its settings. Alternatively select a Wii
homebrew `boot.dol` or `boot.elf` and choose to create a new 128 MiB image from
its containing folder. Savepoint copies that folder under `apps/` in the image.
This requires `mtools` installed on the computer, rejects folders over 96 MiB
and will not replace an existing image. Other homebrew may require a different
layout or larger image. On Ubuntu, the optional utilities can be installed with
`sudo apt install mtools`. Dolphin's [virtual SD guide](https://dolphin-emu.org/docs/guides/virtual-sd-card-guide/)
describes general image preparation, but its standalone paths differ from this
libretro build's per-game save path.

## December 5 follow-up

Pingus homebrew reached its menu in 480 frames using a newly created isolated
virtual SD image; the dummy audio backend accepted 384,384 frames. A Brawl test ran 1,900 frames and reached the save-file prompt, with audio
frames accepted by the dummy backend. The simulated A presses were not
requested by the core during that interval. A separate test hook explicitly
setting a joypad device during initialization crashed the native core; that
experimental hook is not part of Savepoint. Physical input, audible sound,
and saving remain unverified.

## December 6 controller and save experiment

On the same Linux desktop, Brawl and Dolphin `2609.0.154+a254275e91` were
retested with a fresh isolated save directory and SDL's dummy audio backend.
An unmodified host run again reached the save prompt without the core making
input-state requests. A **test-only** hook selected Dolphin's GameCube-on-Wii
device on port 0 after loading and graphics setup, then simulated button
presses. The core requested input, the game created save files, and after
3,300 frames reached the character-selection screen. On a second launch using
the same isolated directory, the game progressed into its intro without
asking to create a new save. This is evidence of initial save creation and
recognition, not a full match or a check of changed game progress.

That test-only hook was later replaced by an experimental GameCube device mode
for normal Wii launches with the Dolphin core. See [controller support](controller-support.md)
for the keyboard layout and the option to use the core's default device.
At that point physical controllers, motion, full-match gameplay, and real-speaker audio were unverified; see the later follow-up below.
The longer run queued 2,640,237 audio frames to the muted dummy backend; a
sample of 200,200 values contained near-zero values only (peak magnitude 2),
so it does not establish audible game sound. A separate Wiimote-device trial
produced input requests but stayed on the save prompt. Earlier initialization
of a controller device before game loading crashed the tested native core.

## GameCube keyboard mode

The source host was subsequently tested with the built-in GameCube mode and
simulated SDL keyboard input, using the same Dolphin core and an isolated copy
of the Brawl save. Keyboard input navigated menus, moved the character-selection
cursor, selected a fighter and enabled a CPU opponent. The host queued
non-silent game audio to SDL's dummy backend. This does not verify physical
keyboard input, physical speakers, every Wii title or Wii Remote controls.

A follow-up with a fresh isolated save used the same built-in device mode and
simulated SDL keyboard state. Brawl created a save, selected Mario and a CPU
opponent, entered a stage and ran a short portion of a match. The test sent
movement, attack and jump inputs; it did not independently verify each action
or play through a full match. After 22,968 frames the host exited cleanly and
reported 18,390,372 audio frames queued to the muted dummy backend. The separate
source-host menu run measured non-silent samples. This is one local test, not
a compatibility guarantee or a physical keyboard or speaker test.

## December 7 physical keyboard and audio follow-up

On the same Linux desktop, the project owner tested Brawl in the rebuilt
AppImage with Dolphin's GameCube mode and an isolated copy of the test save.
They confirmed that the revised controls and audible game audio worked after
being asked to try Up and Down independently and held directional attacks.
The owner also reported completing a full match; other game modes remain to be
tested.
The host used the default audio selection and ran for 9,000 frames, averaging
59.5 host-loop FPS against a 59.94 target; 17 loop intervals exceeded twice
the target interval and the longest was 448.6 ms. These timing figures are
diagnostic, not a display-frame-rate benchmark or a diagnosis of stuttering.

This is one physical keyboard and speaker test of Brawl, not verification of
every move, physical controller, Wii Remote motion, full-match save/reload,
or other Wii games. The [Brawl guide](brawl-keyboard.md) explains the layout.

## December 9 unattended restart check

The local AppImage launched Brawl twice using the same isolated copy of prior
test data and simulated button presses. Both 3,900-frame runs reached the
character-selection screen. The copied `autosv0.bin` and `autosv1.bin` files
had matching checksums before, between, and after the runs. Audio used the SDL
dummy device. This does not establish that newly earned match progress was
written or reloaded; no changed game state was independently verified.
