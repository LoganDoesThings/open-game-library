# Nintendo 3DS: setup and testing

Savepoint runs compatible third-party libretro cores; the tests below used
Azahar 2127.1 on Linux. The core and games are not bundled. A successful
homebrew frame test does not establish compatibility with commercial games.

In Performance, choose **DS / 3DS screen layout** to display the two screens
stacked or side by side, then relaunch the game. Pointer clicks are mapped to
the displayed frame. Azahar homebrew displayed both screens in both layouts,
and simulated lower-screen taps opened a homebrew guide in both layouts. A
homebrew title saved and restored a score and produced non-silent samples through
a muted audio backend. Physical mouse input, speakers, commercial games and
longer gameplay still require testing.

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

## Optional homebrew audio placeholder

Some `.3dsx` homebrew checks for `3ds/dspfirm.cdc` on its virtual SD before
initializing audio. A controlled Linux test with Azahar 2127.1 and the local
Super Haxagon compatibility copy delivered zero audio frames without that file.
An otherwise equivalent test with a 32 KiB zero-filled placeholder delivered
489,280 audio frames; 705,148 of 978,560 measured sample values were nonzero.
Both used SDL's muted dummy backend and simulated input. This shows the file
mattered in this setup; it does not verify speakers or every title.

For this optional Azahar **high-level audio emulation** case, close the game,
select its Nintendo 3DS `.3dsx` library entry, and choose **Diagnostics →
Prepare selected 3DS homebrew audio…**. Confirm the dialog to create a
zero-filled placeholder in that game's Azahar virtual SD. Existing files are
never overwritten. Relaunch to test; moving the game to a new absolute path
uses a different per-game data directory.

The placeholder is **not console firmware** and is not a substitute for a
genuine firmware dump when a core or low-level audio emulation requires one.
It is not needed by every title and does not decrypt games. If an Azahar
`.3dsx` session ends without audio frames and has no marker, its launch log
shows a hint; a silent scene can also produce zero audio, so the hint does not
identify every cause. The [devkitPro audio examples](https://github.com/devkitPro/3ds-examples/tree/master/audio)
describe the HLE placeholder convention for Citra-derived emulators.

## Local AppImage follow-up

A separate local Ubuntu 26.04 development AppImage from commit `ad5c636`
ran the same Super Haxagon compatibility copy and Azahar for 360 frames in
each of two fresh profiles. With SDL's dummy backend it received zero audio
frames without a placeholder and 193,920 with one created by the source
helper. The new missing-audio hint appeared in a separate NSA homebrew run.
A later packaged-host run used a test-only `LD_PRELOAD` shim to simulate
keyboard input: the homebrew entered a game, saved a score, and showed it after
relaunch. The shim also simulated SDL pointer presses that opened NSA's guide
in both screen layouts. A separate run measured 400,762 nonzero sample values
out of 541,440 queued through the muted SDL dummy backend. Another run used
SDL's PulseAudio driver routed to a temporary PipeWire null sink; its monitor
captured 622,592 sample values, of which 348,331 were nonzero. The default
speaker output was unchanged and the temporary sink was removed. This tests
the packaged host and a silent audio-service path, not the packaged graphical
setup action, physical input, speakers or commercial games. The artifacts remain local and were
not published; see [package validation](package-validation.md).

## December 6 display and input follow-up

The developer-published NSA 1.1.4 homebrew displayed its top and touch screens
in both stacked (400×480) and side-by-side (720×240) layouts. An injected SDL
mouse state passed through Savepoint's pointer mapping and activated the guide
in each layout. This is simulated input, not a physical mouse test. Existing
user saves were not used.

### Fresh isolated rerun

A later source-host run on the same Linux desktop used Azahar 2127.1 and the
local Super Haxagon compatibility copy with simulated button presses and a
fresh per-game profile. The game entered a round and wrote a score; a second
launch showed the saved best score. The first run received 653,440 audio
frames through SDL's muted dummy backend. Of 1,306,880 measured sample values,
819,315 were nonzero (peak magnitude 30,491). The profile used the optional
zero-filled HLE placeholder described above, not console firmware.

NSA 1.1.4 also showed its guide after a simulated touch in both stacked and
side-by-side layouts; both ran 420 frames. Those NSA runs delivered no audio
frames, which alone does not establish a failure because the tested scene may
be silent and those profiles did not use the optional placeholder. These tests
do not establish physical input, physical speaker output, or commercial-game
compatibility.

## December 7 physical audio follow-up

On the project owner's Linux desktop, an AppImage host test ran the local
Super Haxagon compatibility copy with Azahar 2127.1 and an isolated profile.
The owner played the game using the keyboard. An initial test used a temporary
loopback at 20% volume and the owner heard no audio. A subsequent test sent
audio through the normal default output using SDL's PulseAudio backend, and
the owner confirmed hearing game sound. In a separate packaged-host test with
no audio driver or sink forced, SDL selected PulseAudio and the owner again
confirmed hearing the game. This confirms audible output for that homebrew
test, not every 3DS title or the complete graphical launch flow. The
profile used the optional high-level audio placeholder described above; it was
not a console firmware dump. Earlier silent scenes and other titles still need
their own audio checks.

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
