# Rust vs Python core-host experiment

This is an exploratory benchmark, **not** a playable Rust host. Both programs execute the same libretro core without a renderer, audio output, timing limits, user input, or graphical window. On every nonempty video callback both copy the full software framebuffer. Audio is discarded. The benchmark measures `retro_run` and callbacks after warmup; it excludes initialization and cannot establish actual gameplay FPS, latency, audio behavior, GPU use, or performance on other cores.

## Test on 2026-11-28

- Machine: Intel Core i7-2600; Linux x86-64. Python 3.14.4; Rust 1.100.1, release build.
- Game/core: Pokémon SoulSilver (user-provided) and the same locally installed DeSmuME 0.9.11-based Ubuntu core.
- Six sequential trials, alternating Python/Rust in the order P, R, R, P, P, R; pinned to one permitted logical CPU. Each starts with fresh isolated system/save directories, runs 300 warmup frames, then measures 3,600 frames unthrottled. The last framebuffer hash matched across all six trials and each produced 3,900 video callbacks. No user save was read or written.
- Python: 484.63, 481.08, 487.24 frames/s; median **484.63**.
- Rust: 496.81, 482.19, 499.68 frames/s; median **496.81**, approximately **2.5% higher** than the Python median in this sample. The ranges overlap. Treat this as a small, noisy result, not a prediction of real-game improvement.
- The JSON metrics are in [results/soulsilver-linux-x86_64.json](results/soulsilver-linux-x86_64.json). It contains frame hashes and timing, not game data.

The benchmark is unthrottled: the number of frames processed per second is **not** an observed display frame rate. Most work is still performed in the same native DeSmuME core. Rust could still be useful for host features and safety, but this test alone does not justify promising a large speedup.

## Brawl / Wii attempt

The user's Super Smash Bros. Brawl `.rvz` was tried with a Dolphin libretro nightly core in fresh isolated folders, including a copy of the locally installed Dolphin system files. Both test hosts rejected the core's hardware-rendering request before a frame was emulated. This is not a Brawl benchmark or a claim about Dolphin's speed. Dolphin's [core documentation](https://docs.libretro.com/library/dolphin/) lists hardware renderer requirements and a `Sys` directory. Savepoint needs a libretro graphics context implementation before a comparable Wii test is meaningful. The attempt exposed a native core cleanup crash after failed initialization, so the production worker now reports the limitation and exits the isolated worker without invoking problematic native cleanup.

## Reproduce (Linux)

Build the no-dependency Rust benchmark using an installed Rust toolchain:

```sh
cargo build --release --manifest-path benchmarks/rust_core_bench/Cargo.toml
LD_LIBRARY_PATH=/path/to/core/dependencies python3 benchmarks/compare.py \
  --core /path/to/desmume_libretro.so \
  --game /path/to/game.nds --warmup 300 --frames 3600 \
  --output /tmp/savepoint-comparison.json
```

Python 3 with Tk and the SDL2 runtime are needed to initialize the existing Python host, even though the test uses SDL dummy drivers. Keep core/game paths and logs private. The script creates temporary system and save directories and deletes them on exit. Core binaries are native code; only test cores you trust. Hardware-rendered cores cannot run under this test harness.
