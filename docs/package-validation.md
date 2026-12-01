# Package validation

The current alpha.3 packages were built from commit `1e13ce1` and are a
**draft**, not a public release. They contain the Savepoint app and its
runtime dependencies. Games, cores, firmware, save files and the local Super
Haxagon compatibility copy are not included.

| Package | Download size | Validation completed |
| --- | --- | --- |
| Linux x86-64 AppImage | 14.17 MiB | Checksum, packaged host startup, synthetic frame and save reload, and 220 frames of locally supplied 3DS homebrew through Azahar. |
| Linux x86-64 ZIP | 14.71 MiB | Checksum, archive integrity and synthetic core frame test. |
| Windows x86-64 ZIP | 12.42 MiB | Built on a Windows runner; checksum, archive integrity, source tests and extracted packaged host `--host --help` startup passed. |

The Linux artifacts were built on Ubuntu 22.04 with glibc 2.35. This is a
build baseline, not a guarantee of compatibility with every distribution,
graphics driver or older system. The Windows ZIP expands to roughly 28.3 MiB;
extract it in full and run `Savepoint/Savepoint.exe`. The EXE depends on its
adjacent files and is not a single-file installer.

These checks do not establish production-core gameplay, physical controller
input, audible sound or real-game save behavior. The latest Windows draft
was not tested with a real game or device, and no macOS app bundle is
provided. See [Windows validation](windows-validation.md) for earlier checks
and their scope.

The Linux package's automated native-library notice inventory reported no
unmatched libraries, but this is not a full redistribution review. Windows
runtime redistribution and end-user agreement requirements remain under
review. See [third-party notices](../THIRD-PARTY-NOTICES.md) before releasing
any package.
