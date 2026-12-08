# Troubleshooting

Select a game and open **Diagnostics → Check selected game** to check the
registered core and files. Then open **Diagnostics → View latest launch log**. Logs can contain game paths and computer details; review and
remove private information before sharing. A separate core process is not a
security sandbox.

## Game does not start

- Confirm the game file still exists and the correct system is selected.
- Under **Cores**, register a core for that system and select **Use selected**.
- Check the launch log for rejected content, missing dependencies or firmware.
  An extension match or detected firmware file does not prove compatibility.
- Some systems, including Switch, Xbox One and PS5, are library-only in this
  version. See [console support](console-support.md).

## No sound

Check your OS output device, volume, and the Savepoint application stream.
Look in the log for the audio device and frame counts. Queued frames do not
prove that sound reached speakers. Some Azahar homebrew requires an optional
HLE placeholder; see [3DS testing](nintendo-3ds-testing.md). It is not firmware.

## Controls or screens do not behave as expected

Select **Controllers** to inspect or change bindings. See the
[Brawl keyboard guide](brawl-keyboard.md) for Wii GameCube-style controls.
For DS/3DS, try the screen layout in **Performance** and use the lower screen
for touch. Physical controllers and some touch paths remain unverified.

## Slow or choppy gameplay

Try native internal resolution and close other demanding programs. The host
loop timing in the log helps identify stalls but does not measure display FPS
or identify their cause. See [performance](performance.md).

## Saves or crashes

Back up the relevant folder under the configuration directory's `saves`
before moving or replacing files. Save behavior differs across cores and
some saves are only flushed on a normal exit. See [getting started](getting-started.md).

For a useful issue report, include the exact Savepoint build, OS, core and
version, game or test content, steps, expected and observed results, and a
reviewed log. Do not attach games, firmware, private keys or unreviewed saves.
