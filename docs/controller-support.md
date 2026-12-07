# Controller support: target and current status

Savepoint reads controllers through SDL2 and forwards button/axis values through
the libretro input API. The host now prefers SDL's standardized GameController
mapping for controllers SDL recognizes, and keeps raw joystick input as a
fallback. A virtual-controller test covers that translation. This is a software
test only: no physical controller or Bluetooth connection has yet been
validated end to end.

## Wii games with a GameCube-style keyboard

For Wii games that support GameCube controllers, Savepoint's Dolphin core host
defaults to a player-one GameCube device. The default keyboard layout is:

| GameCube control | Keyboard |
| --- | --- |
| Main stick | Arrow keys |
| A / B | Z / X |
| X / Y | S / A |
| L / R | Left Shift / E |
| Z | W |
| C-stick | I / K / J / L for up / down / left / right |
| D-pad | T / G / F / H for up / down / left / right |
| Half-tilt modifier | Hold Left Ctrl with an arrow |
| Start | Enter |

These are digital keyboard inputs: stick directions are full tilt unless the
half-tilt modifier is held. In Wii GameCube mode the main stick and D-pad are
separate, so moving does not also send D-pad inputs. The **Controllers**
page lets you change the underlying libretro keyboard bindings, including the
right-stick directions. Existing saved bindings take precedence over defaults.
Bindings apply to other cores too; the exact interpretation depends on the
core. Escape closes the game.

For Brawl's attacks, special moves, charging and defensive controls, see the
[Brawl keyboard guide](brawl-keyboard.md). Earlier local packages may still map
the arrows to both the stick and D-pad; the separation requires a newer build.

In **Performance**, set **Wii Dolphin controller mode** to **core default**
for a game that needs a Wii Remote or for comparison with the core's own
behavior. That setting does not itself configure a Wii Remote; Wii Remote and
motion support are not yet validated. The GameCube mode applies only to Wii
entries launched with a Dolphin libretro core, not to unrelated systems or cores.

## Controller families

| Controller | Typical connection | Current status and caveats |
| --- | --- | --- |
| Xbox 360 | USB wired; wireless normally needs the Xbox 360 Wireless Gaming Receiver | SDL GameController mapping path added. Wireless receiver support depends on its OS driver. Not physically tested. |
| Xbox One / Series | USB; Bluetooth on supported controller revisions; Xbox Wireless Adapter on some platforms | SDL GameController mapping path added. Bluetooth capability varies by hardware revision and OS. Not physically tested. |
| PlayStation 4 DualShock 4 | USB or OS-paired Bluetooth | Uses SDL's standardized gamepad mapping when SDL recognizes it. Touchpad, light bar, rumble, and motion are not implemented. Not physically tested. |
| Nintendo Switch Pro / Joy-Con | USB or OS-paired Bluetooth | Uses SDL's standardized mapping when recognized. Joy-Con pairing/combining and motion are not implemented. Not physically tested. |
| GameCube controller | Official Wii U/Switch USB adapter or another SDL-visible adapter | SDL can expose supported HIDAPI adapters, but availability depends on SDL build, adapter, permissions, and OS. Official adapter support is particularly platform-dependent; not physically tested. |
| Wii Remote | Bluetooth; some users use a sensor bar or Dolphin Bar | SDL2's Wii HIDAPI driver is optional and its documentation warns that it does not work with Dolphin Bar. Savepoint has an opt-in to request that SDL driver; not physically tested. |

Bluetooth pairing is performed by the operating system, not Savepoint. A
controller appearing in the OS or SDL device list does not prove that its
buttons, axes, triggers, or player assignment work correctly in a game. USB
adapters, proprietary wireless receivers, OS drivers, permissions, and SDL
build flags can all affect availability.

## Platform connection notes

| Platform | What the app uses | Important limits |
| --- | --- | --- |
| Linux | The distro's SDL2 build and kernel device drivers; pair Bluetooth in the desktop's Bluetooth settings. | Some USB HID adapters may need udev permissions or SDL built with the relevant HIDAPI/libusb backend. |
| Windows | SDL2's Windows joystick/GameController backends; pair supported Bluetooth devices in Windows Settings. | Xbox 360 wireless generally needs its dedicated receiver and working driver. Other wireless adapters are not interchangeable. |
| macOS | Homebrew SDL2 in the current source preview; pair supported controllers in System Settings. | No physical Mac controller test or packaged macOS application exists yet. Linux `.so` SDL cores are not usable. |

## Try the optional Wii Remote HIDAPI path

Connect/pair the Wii Remote first, then start Savepoint with:

```sh
SAVEPOINT_ENABLE_WII_REMOTE=1 python3 -m emulator_frontend.app
```

Savepoint sets SDL's `SDL_JOYSTICK_HIDAPI_WII` hint before joystick
initialization. This only asks the installed SDL2 build to enable that backend;
it does not install a driver, pair the remote, add Dolphin Bar support, or
guarantee that a Wii Remote is exposed as a joystick. On Windows or macOS,
start Savepoint from a terminal with the variable set in that shell.

## Current input limitations

- Connect controllers before launching a game. Hot-plugging, dynamic player
  reassignment, rumble, touchpad, motion sensors, and controller-specific UI
  prompts are not implemented.
- Up to four joystick devices are sampled. SDL-recognized standard controllers
  use consistent button names; unrecognized devices use generic raw joystick
  indices and may need manual remapping in **Controllers**.
- Custom raw button/axis bindings use the generic joystick path; restore default
  bindings to use SDL's standard layout.
- SDL virtual-device tests validate host translation, not a physical device,
  Bluetooth pairing, operating-system driver, or emulator game.

## Validation plan

Record each result by controller model/revision, wired or Bluetooth transport,
OS release, SDL version/backend, and adapter/receiver. Test discovery, every
button, D-pad, both sticks, triggers, four-player ordering, disconnect behavior,
and in-game response. Keep Bluetooth and USB results distinct; they are
separate transport/driver paths. Do not mark a family as supported based only
on its name appearing in the device list.

SDL references: [GameController mappings](https://wiki.libsdl.org/SDL2/SDL_GameControllerAddMapping),
[Wii HIDAPI hint](https://wiki.libsdl.org/SDL2/SDL_HINT_JOYSTICK_HIDAPI_WII), and
[GameCube HIDAPI hint](https://wiki.libsdl.org/SDL2/SDL_HINT_JOYSTICK_HIDAPI_GAMECUBE).
