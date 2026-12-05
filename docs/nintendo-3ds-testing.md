# Nintendo 3DS: setup and testing

Savepoint runs compatible third-party libretro cores; the tests below used
Azahar 2127.1 on Linux. The core and games are not bundled. A successful
homebrew frame test does not establish compatibility with commercial games.

In Performance, choose **DS / 3DS screen layout** to display the two screens
stacked or side by side, then relaunch the game. Pointer clicks are mapped to
the displayed frame. Azahar homebrew displayed both screens in both layouts,
and one simulated lower-screen tap opened a homebrew guide. Physical mouse input,
audio, saves and longer gameplay still require testing.

On December 3, the local experimental Linux AppImage ran Azahar 2127.1 with
the modified Super Haxagon homebrew for 220 frames in each screen layout.
Both runs exited successfully and produced screenshots; the lower screen was
black in this particular title. Audio was disabled for the test. This checks
the packaged core host with real homebrew, not the graphical library flow,
physical input, audio, saves or commercial-game compatibility.

On December 4, the Linux AppImage host ran the same local compatibility copy
for 600 frames in an isolated profile and exited normally with the default
audio configuration. A separate source-host run using audio diagnostics opened
an SDL PulseAudio device at 32,728 Hz and completed 180 frames. Opening a
device does not establish that game audio was audible; the user was not
listening for the AppImage test. Mouse interaction and saves remain untested.

A later muted source-host run with SDL's dummy audio backend completed 180
frames without audio frames at the tested title screen. That observation alone
did not identify the cause or establish a general 3DS audio failure; the
follow-up test below found audio after a virtual button press.

On December 4, a follow-up source-host test used a six-frame virtual **A**
press and SDL's ALSA backend for 480 frames. A per-process ALSA configuration
routed its default PCM to ALSA's null sink, so no physical device or speakers
were used. Azahar delivered and SDL accepted 259,680 audio frames. A temporary
test hook measured 519,360 signed 16-bit sample values; 484,491 were nonzero,
with a peak absolute value of 32,442. This confirms the tested title/core
produced non-silent samples and the SDL ALSA path accepted them. ALSA emitted a
control-device lookup warning, but the audio device opened and queued the
frames. This does not verify playback through physical audio hardware or
audibility; the near-full-scale sample peak also makes a muted/null-sink test
important before any speaker test. The isolated profile used a zero-filled DSP
test marker, not console firmware. Physical input, saves and gameplay remain
unverified.

Super Haxagon 3.9.1 uses a game-specific emulator-name check that can enable
an incompatible wide mode on Azahar, clipping the title. A locally modified
homebrew copy was tested with the game detecting Azahar; this does not imply
a general fix for every game. Game binaries are not included in this project.

## December 4–5 Linux follow-up

In an isolated source-host profile, the local compatibility copy entered a
round after simulated input, wrote a score, and showed the recorded best score
after relaunch. A separate launch through the library opened the title screen.
Synthetic desktop key events in the Wayland session did not advance that
screen, so physical keyboard input remains unverified. The dummy audio device
opened, but the core supplied zero audio frames in the isolated gameplay and
240-frame packaged-host runs. Earlier non-silent ALSA null-sink results used a
different profile; the difference remains under investigation. A further
900-frame test with simulated input and an ALSA null sink also received zero
audio frames, and ALSA reported control-device lookup warnings. This does not
verify physical speakers, touch input or commercial 3DS titles.

## Encrypted games

If Azahar reports that a game is encrypted, the file's extension or download
label does not establish that it is decrypted. The project tested one Omega
Ruby image, but Azahar rejected it as encrypted; no game frame was rendered.
Savepoint logs the core message and shows it in the launch status on failure.
The December 3 AppImage host test produced the same encrypted-content message
and exited with code 1; it did not decrypt or launch the image.

To provide a usable image, follow [Azahar's game-dumping guide](https://github.com/azahar-emu/azahar/wiki/Dumping-Games)
using your own 3DS and game, and check the resulting format against that guide.
The [GodMode9 guide](https://3ds.hacks.guide/dumping-titles-and-game-cartridges)
explains cartridge and installed-title dumps. Console-specific keys and system
files are not included or redistributed. Savepoint has no validated automatic
3DS decryption or key-import flow. Keep original dumps and saves backed up;
do not share private keys in logs or commit them to Git.

After importing a compatible decrypted title into Savepoint, select the Azahar
core, launch the game and inspect Diagnostics for any core message. Test input,
audio, saving and reload separately before considering that title playable.
