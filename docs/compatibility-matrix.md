# Compatibility evidence

These results describe specific tests, not a guarantee for an entire console,
all versions, or different computers. **Not tested** means no conclusion.
Controls, sound, and saves should be checked independently. Test content and
cores are separate from Savepoint.

| Date | Title and core | Environment | Evidence | Not established |
| --- | --- | --- | --- | --- |
| 2026-12-07 | Super Smash Bros. Brawl, Dolphin libretro `2609.0.154+a254275e91` | Linux desktop, local AppImage, NVIDIA GTX 970, GameCube-style keyboard | Owner completed a match and confirmed controls and audible audio. An isolated session ran 9,000 frames. | Other modes, physical controllers, save/reload, other hardware |
| 2026-12-07 | Super Haxagon compatibility homebrew, Azahar `2127.1` | Linux desktop, local AppImage, isolated profile, HLE audio placeholder | Owner played and heard audio; a separate simulated-input test saved a score and displayed it after restart. | Commercial games, physical touch, save/reload through the full library flow |
| 2026-12-11 | Pokémon SoulSilver, DeSmuME libretro | Linux desktop, local AppImage | Owner reported an in-game save, restart, and successful return to the expected point. | Other titles, touch, audible audio, complete playthrough |
| 2026-12-05 | Pokémon SoulSilver, DeSmuME libretro | Linux desktop, isolated source-host profile | Simulated input reached the information menu. | Gameplay, in-game save/reload and audible audio |
| Earlier | Super Meat Boy trial, Xenia Edge libretro | Linux desktop, experimental Vulkan bridge | Reached opening screens. | Gameplay, input, audio and saves |
| Earlier | PS3 homebrew, RPCS3 core | Linux desktop | Reached a main screen. | Commercial games, controls, saves and audio |

See [Wii testing](wii-test.md), [3DS testing](nintendo-3ds-testing.md),
[DS testing](ds-test.md), and [console support](console-support.md) for more
context and limitations. A title or core update can change results.
