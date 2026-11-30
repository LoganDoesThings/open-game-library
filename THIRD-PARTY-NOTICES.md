# Third-party notices

Savepoint's own code and documentation are offered under the MIT license in the root `LICENSE`, except for material explicitly marked otherwise.

The optional adapter in `integrations/rps5e-inspector/` is GPL-2.0-only. It links to RustPS5Emu's `ps5elf` library, copyright 2025–2026 Vladislav Tislenko and contributors, under GPL-2.0-only. Its license and pinned source revision are included in that directory. The adapter is not built into the distributed Savepoint binaries; it can be built separately. Other Rust dependencies carry their own licenses. See [adapter instructions](docs/modern-console-inspection.md).

The optional `integrations/xvalkyrie-bridge/` is GPL-3.0-only and links against XValkyrie. Its license and build instructions are included with the bridge source; its binary is not bundled. See [XValkyrie bridge](docs/xvalkyrie-bridge.md).

Prebuilt distributions include software from other projects, including Python, Tcl/Tk, SDL2, PyInstaller, OpenSSL, libffi, zlib, and additional shared libraries. Their licenses remain in effect; they are not relicensed under MIT.

The Windows package includes upstream license texts for CPython 3.13.17 and its Microsoft CRT conditions, OpenSSL 3.5.9, libffi, zlib, Tcl/Tk, PyInstaller, and SDL2. See the `licenses/` directory and its `SOURCES.md` manifest. Collecting these notices does not itself establish redistribution rights. In particular, the CPython Windows CRT terms require downstream distributors and end users to agree to conditions protecting Microsoft's Distributable Code, and the bundled Microsoft runtime files' distribution terms still require authoritative review. Keep the Windows release unpublished until those conditions and the required end-user agreement are confirmed.

Linux package notices are matched against Debian package-owned library files by SHA-256, with unmatched libraries or notices reported in `licenses/COLLECTION-INFO.txt`. This automated inventory is not a substitute for reviewing all dependency and redistribution requirements.

The AppImage additionally contains the [AppImage type-2 runtime](https://github.com/AppImage/type2-runtime), which carries its own license and statically linked dependencies. The Linux package's `licenses/` directory includes license texts and a source manifest for the runtime, musl, libfuse, squashfuse, zstd, and zlib. Run the AppImage with `--appimage-help` for its component list and source links; the runtime used for the first release reports upstream commit [fedfad5](https://github.com/AppImage/type2-runtime/tree/fedfad5). The runtime help does not identify every component revision, so the inventory does not by itself establish complete redistribution compliance.

Emulator cores, games, console firmware and BIOS files are not included. Third-party cores and any additional files have their own terms and are the responsibility of their respective copyright holders.
