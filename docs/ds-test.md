# Nintendo DS test: DeSmuME and Pokémon SoulSilver

## Environment and method

A Linux x86-64 test on the project owner's computer used RetroArch 1.22.2 and the Ubuntu-packaged DeSmuME libretro core (0.9.11-based). Both were extracted to a temporary test directory rather than installed system-wide. The test launched the owner's existing `.nds` file through Savepoint's core-selection flow. RetroArch configuration, system files, saves, and states were redirected to a temporary test directory; save RAM loading and writing were disabled and auto-patching was disabled.

## Results

- An initial 1,800-frame run exited with code 0. A captured frame showed the game's animated intro. Audio was deliberately disabled for this run; the resulting audio-driver messages are not evidence of a normal audio failure.
- A separate 600-frame run with audio enabled initialized RetroArch's PulseAudio driver and exited with code 0. This verifies driver initialization, not that the output was audible or free of glitches.
- After adding a single-file import action and launch logging, a further 600-frame run imported the game and registered the core through Savepoint, launched it through the normal app path, initialized audio, and exited with code 0. The log captured the core and host output.

These are startup and intro checks, not a full playthrough or a compatibility, controller, save, performance, or long-term stability certification. No actual game inputs were tested. No real game saves were loaded or written. The exact extracted core was older; behavior can differ between versions.

The test's raw logs and intro screenshot were saved locally to the user's Media drive, not committed to the repository. The game file and core are not included in this project.

## Standalone host follow-up

A later test launched the same SoulSilver file directly through Savepoint's experimental libretro host and the same DeSmuME core, without launching RetroArch. The host ran 1,200 frames and captured an intro frame in an isolated configuration and save directory. The window and audio device initialized, but input, audible sound quality, full gameplay, and real save/reload were not verified. The test is not evidence that other cores or games work. The standalone host and save integration remain experimental.

## December 5 follow-up

With the local DeSmuME core and its separately supplied TinyXML dependency,
SoulSilver ran for 1,200 frames in a fresh profile. Simulated Start and A
inputs advanced to the game's information menu; the dummy audio device
accepted 882,000 frames. An isolated core save file was created, but an
in-game save and reload were not verified. Physical controls and sound
output were not tested. A separate creator-published DS input diagnostic
showed a blank image with this particular core; its cause is not established.

## December 9 unattended follow-up

The local AppImage ran SoulSilver for 3,900 frames using simulated Start and A
presses, an isolated profile, SDL's dummy audio backend, and the separately
supplied TinyXML dependency. The captured screen showed the game's information
screen. The core created a `.dsv` file, but no in-game save was made or
reloaded. This is not evidence of normal gameplay, physical controls, touch, or
audible output. Test artifacts remain local.

## December 11 owner save-and-reload test

On the project owner's Linux desktop, the owner reported saving in Pokémon
SoulSilver, closing and reopening the game, and loading the save back to the
expected point. The local Savepoint AppImage used the DeSmuME core. This is
owner-reported evidence for that game and setup, not a full playthrough or
verification of other titles, physical touch, audio, or long-term stability.
