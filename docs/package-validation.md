# Package validation

## December 7 local Linux AppImage

A separate unpublished Linux x86-64 AppImage and ZIP were built from source
commit `9f761fc` in Ubuntu 22.04 (glibc 2.35). The AppImage checksum is
`44e8bcd37efb5ed84c26037068e5cc4b82316163cacdd273112d4c415034b82d`.
Both archive checksums and ZIP integrity passed. The desktop window opened on
the project Linux computer. The ZIP also ran a synthetic core and restored its
save in a network-disconnected Ubuntu 22.04 build container.
On the project desktop, a direct FUSE-mounted AppImage launch failed with
`Operation not permitted`; tests used `APPIMAGE_EXTRACT_AND_RUN=1`. The local
artifact folder includes `Start-Savepoint-AppImage.sh` to use that mode.

With a fresh isolated profile, the AppImage's Dolphin `2609.0.154+a254275e91`
host created Brawl save files and reached character selection with simulated
keyboard input; a second launch progressed into the intro without a new-save
prompt. The first run queued 2,720,317 audio frames to SDL's muted dummy backend;
2,510,017 of 5,440,634 measured sample values were nonzero. An Azahar 2127.1
homebrew run also saved and restored a score, with non-silent muted audio.
Physical speakers and input, a full packaged match and other machines remain
untested. No user saves, games, cores or firmware are bundled.

The initial build failed to load Dolphin on the test computer because the
bundled OpenSSL crypto library conflicted with newer system libraries. The
corrected Linux launchers prefer system OpenSSL 3 when available and fall
back to the bundled library. Other distributions and core dependency
combinations still require testing. Automated notice collection is not a
completed redistribution review; this local build is not a public release.

## Alpha.4 draft

The alpha.4 packages were built from commit `7ebf401` and are a
**draft**, not a public release. They contain the Savepoint app and its
runtime dependencies. Games, cores, firmware, save files and the local Super
Haxagon compatibility copy are not included.

| Package | Download size | Validation completed |
| --- | --- | --- |
| Linux x86-64 AppImage | 14.18 MiB | Checksum and locally supplied 3DS homebrew through Azahar with simulated input and muted, non-silent audio. |
| Linux x86-64 ZIP | 14.85 MiB | Checksum, archive integrity, synthetic core frames and save reload, including a synthetic run in an Ubuntu 22.04 container. |
| Windows x86-64 ZIP | 12.58 MiB | Built on a Windows runner; checksum, archive integrity, source tests and extracted packaged host `--host --help` startup passed. |

The Linux artifacts were built on Ubuntu 22.04 with glibc 2.35. This is a
build baseline, not a guarantee of compatibility with every distribution,
graphics driver or older system. The Windows ZIP expands to roughly 28.3 MiB;
extract it in full and run `Savepoint/Savepoint.exe`. The EXE depends on its
adjacent files and is not a single-file installer.

These checks do not establish commercial-game compatibility, physical controller
input, audible sound or real-game save behavior. The latest Windows draft
was not tested with a real game or device, and no macOS app bundle is
provided. See [Windows validation](windows-validation.md) for earlier checks
and their scope.

The Linux package's automated native-library notice inventory reported no
unmatched libraries, but this is not a full redistribution review. Windows
runtime redistribution and end-user agreement requirements remain under
review. See [third-party notices](../THIRD-PARTY-NOTICES.md) before releasing
any package.

## December 6 local development build

A separate, unpublished x86-64 build from commit `ad5c636` was produced on
Ubuntu 26.04.1 (glibc 2.43). This is a local test artifact, not a replacement
for the alpha.4 draft above and not evidence of compatibility with older Linux
distributions. Its AppImage and ZIP checksums and ZIP archive integrity passed.

The AppImage host ran NSA 1.1.4 3DS homebrew for 180 frames and showed the
new missing-audio diagnostic. It also ran Super Haxagon with Azahar 2127.1
for 360 frames in two isolated profiles: the muted SDL dummy backend received
zero audio frames without the optional placeholder and 193,920 frames with
it. The placeholder was prepared using the source helper. A follow-up run used
a test-only `LD_PRELOAD` shim to inject SDL keyboard and
pointer state into the unchanged AppImage host. Super Haxagon progressed into
gameplay, created a score and displayed that score on relaunch. NSA homebrew's
guide responded to simulated touch in both stacked and side-by-side layouts.
A separate test hook measured 400,762 nonzero values among 541,440 queued
samples through the muted SDL dummy backend. A PulseAudio-on-PipeWire run
routed to a temporary null sink captured nonzero samples without changing the
default speaker output. The packaged graphical setup action, physical input,
audible playback, and commercial 3DS games were not tested. The extracted ZIP
also ran the same 3DS homebrew and core with simulated keyboard input: it
reached a game-over screen, produced non-silent samples on the dummy backend,
and displayed its recorded score after relaunch. A separate synthetic core
wrote save RAM, then restored and updated it on a second launch.

The automated native-library notice inventory found no unmatched files. This
is not a complete redistribution review. The local build was not uploaded
or published.

## December 9 local build follow-up

A Linux AppImage and ZIP were built from main commit `71d2e1c` on an Ubuntu
22.04-based builder and their SHA-256 checksums verified. The AppImage's
Diagnostics → Check selected game menu opened on the project desktop. With
isolated profiles and SDL's dummy audio device, DeSmuME ran SoulSilver's intro
for 1,200 frames after providing the existing TinyXML dependency; Azahar ran
Super Haxagon homebrew and displayed a previous score after relaunch. Simulated
pointer input opened the NSA homebrew guide in both stacked and side-by-side
layouts; Dolphin
ran Brawl for 600 frames. Input was simulated where used. These checks do not
establish DS gameplay, physical touch, audible audio, Wii game save/reload, or
compatibility with other titles or machines. The new AppImage is local only.

A Windows x64 ZIP was built from the same commit on a GitHub Windows runner,
passed automated tests, packaged-host startup and checksum validation, and was
saved to a separate unpublished validation draft. It has not been tested with
real games or devices on the owner's laptop. Distribution and third-party
license review remain pending. Existing releases were not replaced.
