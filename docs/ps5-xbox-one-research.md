# PS5 and Xbox One integration research

Reviewed 2026-11-28. The projects below are research leads; Savepoint now optionally uses RPS5E’s SELF header parser as described in [file inspection](modern-console-inspection.md), but does not integrate either emulator engine. Their reported status and requirements can change. Savepoint's PS5 and Xbox One entries remain library-only; it does not currently run these projects or provide their system services.

## Why simply choosing a core does not work

Savepoint currently hosts libretro shared libraries through a limited frontend with software frames and experimental desktop OpenGL. A project being open source does not automatically mean it implements the libretro core ABI or can run inside this host. A console engine must initialize its runtime, translate console APIs and graphics, provide input/audio, handle game storage, and manage graphics contexts in a way Savepoint can actually integrate. Even a libretro port would require any missing frontend capabilities. Game compatibility, content formats, and firmware requirements must be tested per project.

## PS5 candidates

- [RustPS5Emu (RPS5E)](https://github.com/keklick1337/rps5e): Rust-based PS5 compatibility layer targeting Linux and Windows. Its authors describe alpha status and report some titles reaching gameplay; these are upstream claims, not Savepoint test results. It implements system-library translation and Vulkan graphics and exposes separate Rust crates, but no libretro adapter was identified in the reviewed documentation. Its README lists an x86-64-v3 CPU and a Vulkan 1.3 GPU with `VK_KHR_fragment_shader_barycentric`, with NVIDIA Turing or newer among supported examples. It is GPL-2.0-only. A native integration would require investigation of its API, lifecycle, graphics, input, saves, licensing and compatibility before implementation.
- [SharpEmu](https://github.com/sharpemu/sharpemu): C# PS5 project for Linux and Windows; its maintainers describe it as early and experimental with Vulkan output and varying compatibility. It appears to be a standalone program, not a demonstrated drop-in libretro core. Its GPL-2.0 license and integration surface require review.
- [Kyty](https://github.com/InoriRus/Kyty): MIT-licensed PS4/PS5 research code. Its README describes early PS5 homebrew support and Windows build targets. Potentially useful as a research reference, but not proof of a working Savepoint backend.

The checked machine has an Intel i7-2600 and NVIDIA GTX 970. The CPU flags reported by Linux include AVX but not AVX2; the GTX 970 is Maxwell, preceding Turing ([NVIDIA architecture list](https://developer.nvidia.com/maxwell-compute-architecture)). These appear below RPS5E's stated x86-64-v3 and GPU guidance. This is a comparison against one project's published requirements, not a universal verdict on all PS5 projects or a test of a particular game. Its README also says retail-encrypted packages cannot be used.

## Xbox One candidates

- [XValkyrie](https://github.com/sammwyy/xvalkyrie): GPL-3.0 compatibility layer that translates Xbox One and Series APIs on 64-bit Windows. Its authors report varied per-title results in their [compatibility list](https://github.com/sammwyy/xvalkyrie/blob/main/COMPATIBILITY.md). It explicitly says it does not run on Linux, and `.xvc` packages cannot be opened. It is not presented as a libretro core.
- [WinDurango](https://github.com/WinDurango/WinDurango): LGPL-3.0 Xbox One compatibility-layer project targeting Windows. It is useful for studying the translation and runtime problem, but its GitHub page does not establish a supported Linux libretro backend for Savepoint.
- [Hematite](https://github.com/Belligerently/hematite) is a Linux-native,
  GPL-3.0-or-later Xbox One runtime research project. At reviewed revision
  `004c0012ac68c7759441f6ebf481a9315b065f5f`, it exposes separate `inspect`
  and `run` CLI commands; its authors describe homebrew support and retail
  games as research. These are upstream claims, not Savepoint validation. It
  is not a libretro core and guest code runs with the user's permissions. A
  native integration would require a separately reviewed, versioned interface,
  graphics/input/audio/saves lifecycle, license review and trusted homebrew
  testing. No Hematite code, binary or execution path is bundled in Savepoint.

## Suggested engineering path

1. Define a backend interface that preserves Savepoint's own frontend and process isolation while supporting native engines beyond libretro. Decide the boundary and lifecycle based on upstream APIs and licensing; do not assume a standalone executable is an embeddable library.
2. Prototype one PS5 engine on compatible hardware with a legal test or homebrew, and check what reusable API and Vulkan capabilities it actually exposes. Verify results independently and isolate writable data before integrating it.
3. Investigate an Xbox One engine's Windows dependencies and whether a supported Linux route exists; build and test a backend only when the upstream technology and required APIs permit it.
4. Add input, graphics, storage, error handling, compatibility checks, licensing and reproducible packaging before calling either system supported.

The projects do not supply copyrighted games, keys or firmware. The optional inspector links RPS5E’s ps5elf parser when built; no third-party emulator engine is bundled.
