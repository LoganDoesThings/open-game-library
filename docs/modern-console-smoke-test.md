# Xbox, Xbox 360 and PS3 smoke test

This page records an early 2026-11-28 experiment. Savepoint later gained a
limited experimental Xbox 360 Vulkan path; see [current console support](console-support.md)
for subsequent results. The early Vulkan failure below is historical.

Tested 2026-11-28 on Linux x86-64 using Savepoint's own libretro host, an Intel i7-2600, an NVIDIA GTX 970 (OpenGL 4.6), and the official Libretro Linux nightly cores. These are **host smoke tests**, not game or gameplay validation. The test content was a deliberately invalid synthetic ISO; no ROM or game was used. Each core ran with an isolated temporary system and save directory. For PS3, a copy of the owner's official update PUP was present. The Xbox boot ROM and flash BIOS were not present. The user's existing Xbox hard disk was not used or changed.

| Core | Observation | What it means |
| --- | --- | --- |
| RPCS3 v0.0.43-20243, libretro 1f33e9d | Default Vulkan request was rejected. After configuring the documented OpenGL renderer, the core initialized an OpenGL 4.6 context and returned from five host frames. Its own log reports the placeholder as an invalid or unsupported executable. | The core and graphics context initialize on this machine. A zero process exit and rendered host frames are **not** evidence that a game booted, firmware was installed, or PS3 games work. |
| xemu 0.8.136-53, libretro f3d554c | The core loaded and accepted the OpenGL option but rejected the synthetic image before a graphics context was established. | Neither game rendering nor required console firmware was tested. A valid XISO and user-provided boot ROM and flash BIOS are still needed. |
| Xenia Edge 074d3f0, libretro 6acda17 | The core loaded, requested libretro hardware context type 6 (Vulkan), and the host rejected it. | Savepoint needs a Vulkan frontend implementation before an Xbox 360 game can be tested with this core. |

Savepoint requests `opengl` through legacy libretro core options for RPCS3 and xemu. Its later Vulkan bridge is limited to an experimental Xbox 360 path, not general Vulkan support. The core must expose the requested renderer choice. This is a starting point, not a compatibility guarantee; a core version that does not offer it uses its own default. RPCS3 and xemu have other graphics and API requirements not yet verified by Savepoint.

Core SHA-256 values for reproducing this specific test:

```text
rpcs3_libretro.so       60c887bb2415b29bc3b26cdacee1b9538a099efc4577b5dba81224747819ce59
xemu_libretro.so         af107d536ba12552e75e7b6b3e0522b34c86e52bff37c5a87a50e41f364ae1da
xenia_edge_libretro.so   8cf8ac05bf76b710e7edd3bf9ac3b2b2bccf96132c1bf4a6e159822f97123526
```

The cores were fetched from the [Libretro Linux nightly build directory](https://buildbot.libretro.com/nightly/linux/x86_64/latest/), whose `latest` files can change. Requirements and options: [RPCS3](https://docs.libretro.com/library/rpcs3/), [xemu](https://docs.libretro.com/library/xemu/), [Xenia Edge](https://docs.libretro.com/library/xenia_edge/). Cores and system files are not included in this repository.

Follow-up experiments with open Xbox boot alternatives and PS3 homebrew are in [open console test content](open-console-test-content.md).
