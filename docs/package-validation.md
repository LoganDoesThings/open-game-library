# Package validation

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
