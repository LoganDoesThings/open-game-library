# Third-party notices

Savepoint's own code and documentation are offered under the MIT license in the root `LICENSE`, except for material explicitly marked otherwise.

The optional adapter in `integrations/rps5e-inspector/` is GPL-2.0-only. It links to RustPS5Emu's `ps5elf` library, copyright 2025–2026 Vladislav Tislenko and contributors, under GPL-2.0-only. Its license and pinned source revision are included in that directory. The adapter is not built into the distributed Savepoint binaries; it can be built separately. Other Rust dependencies carry their own licenses. See [adapter instructions](docs/modern-console-inspection.md).

The optional `integrations/xvalkyrie-bridge/` is GPL-3.0-only and links against XValkyrie. Its license and build instructions are included with the bridge source; its binary is not bundled. See [XValkyrie bridge](docs/xvalkyrie-bridge.md).

Prebuilt distributions include software from other projects, including Python, Tcl/Tk, SDL2, PyInstaller, and additional shared libraries. Their licenses remain in effect; they are not relicensed under MIT. The experimental Windows build contains the project and SDL2 licenses and a Tk license file, but its Python, Tcl, PyInstaller, Microsoft runtime and other bundled dependency notices have not been fully reviewed or collected. Complete that review before public distribution. Linux package notices collected from the builder's installed package metadata are not a substitute for reviewing all dependency and redistribution requirements.

The AppImage additionally contains the [AppImage type-2 runtime](https://github.com/AppImage/type2-runtime), which carries its own license and statically linked dependencies. Run the AppImage with `--appimage-help` for its runtime notices; the runtime used for the first release reports upstream commit [fedfad5](https://github.com/AppImage/type2-runtime/tree/fedfad5).

Emulator cores, games, console firmware and BIOS files are not included. Third-party cores and any additional files have their own terms and are the responsibility of their respective copyright holders.
