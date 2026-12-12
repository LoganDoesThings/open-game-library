# Console support and current status

Savepoint is a frontend and experimental core host. A library category means
it can organize selected file types; it does not guarantee a compatible core,
firmware, game, controls, audio, saves, or performance. Cores, games, and
firmware are not included. Test results below describe the specific Linux
experiments in this project, not every game or platform.

| Console | Current status |
| --- | --- |
| Game Boy | Library and compatible-core path; real-game play not validated here. |
| Game Boy Color | Library and compatible-core path; real-game play not validated here. |
| Game Boy Advance | Library and compatible-core path; real-game play not validated here. |
| Nintendo DS | The owner reported saving and reloading Pokémon SoulSilver to the expected point with DeSmuME on Linux. Other games, touch and audio need separate testing. |
| Nintendo 3DS | Azahar homebrew ran with both screens; the owner tested keyboard input and heard audio. An isolated homebrew score was saved and restored using simulated input. Commercial games remain unverified. |
| Nintendo GameCube | Library and candidate-core path; real-game play not validated here. |
| Nintendo Wii | The owner completed a Brawl match using the GameCube-style keyboard layout and heard audio. Other modes, physical controllers and game save/reload need testing. |
| Nintendo Switch | Library only; launching disabled. |
| PlayStation 3 | A homebrew application reached its main screen; commercial games and controls not validated. |
| PlayStation 4 | Library and experimental candidate-core path; games not validated. |
| PlayStation 5 | Library and optional file inspection only; launching disabled. |
| Original Xbox | Halo: Combat Evolved reached its campaign opening cinematic; gameplay and controls not validated. |
| Xbox 360 | Super Meat Boy trial reached opening screens using the experimental Vulkan bridge on Linux; gameplay, sound and saves unvalidated. |
| Xbox One | Library and file inspection only; launching disabled. |

Windows package startup and a synthetic core were tested on Windows 11; real
console cores and games were not. macOS source CI passed on selected runners;
real hardware, GUI and games are untested. Keyboard and SDL joystick
input and basic remapping are connected to the host, but physical controllers
and their behavior in real games still need validation. See [getting started](getting-started.md),
[modern systems](modern-consoles.md), and [Xbox engineering notes](xbox-engine-path.md).

For dated, title-specific evidence, see the [compatibility matrix](compatibility-matrix.md).
