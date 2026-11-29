# Modern-console file inspection

Select a PS5 or Xbox One file in the library and choose **Inspect**. This reads file headers locally; it does not execute, decrypt, authenticate, mount, or establish the playability of a game. Play remains disabled for these platforms until real engine backends are integrated and tested.

For SELF files, Savepoint can call its small separate Rust adapter built against [RustPS5Emu's ps5elf library](https://github.com/keklick1337/rps5e/tree/22e26be3326a3d06fe1f5dd937a0fa8fcf996196/crates/ps5elf). The adapter is GPL-2.0-only, including the upstream library; its license is in `integrations/rps5e-inspector/LICENSE`. It does not include the RPS5E emulator or run its graphics, input, or system services. It reads at most 4 MiB, so unusually large headers may not parse. Unrecognized, malformed, encrypted, and truncated files are not evidence of compatibility. A SELF signature alone does not prove the console generation.

The adapter is optional and is not included in the binary distributions. To build and install it on Linux with Rust and Cargo installed, from the source checkout run:

```sh
cargo build --locked --release --manifest-path integrations/rps5e-inspector/Cargo.toml
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/open-game-library/tools"
install -m 755 integrations/rps5e-inspector/target/release/savepoint-rps5e-inspector "${XDG_CONFIG_HOME:-$HOME/.config}/open-game-library/tools/"
```

On Windows, build the adapter with Cargo and place `savepoint-rps5e-inspector.exe` in `%APPDATA%\open-game-library\tools`. On macOS place the built binary in `~/Library/Application Support/open-game-library/tools`. These builds are not yet tested. Cargo fetches the exact RPS5E revision recorded in the manifest and the dependencies pinned in `Cargo.lock`. Review upstream and dependency licenses before redistributing a compiled adapter; the GPL source and distribution obligations apply.

For Xbox One, Savepoint independently checks a bounded XVD header for its signature and selected public header fields, informed by [XValkyrie's inspector](https://github.com/sammwyy/xvalkyrie/tree/main/src/formats/xvd). XValkyrie itself is not linked or included; it is currently Windows-only, and its package inspector does not open XVC content. Header fields are informational and unverified. No game or firmware is supplied or uploaded.
