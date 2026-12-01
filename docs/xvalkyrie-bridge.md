# XValkyrie preflight bridge

Savepoint can optionally use a small separate bridge linked to XValkyrie's own `xv_launcher` analysis code. Select an Xbox One `.exe`, `.xvc`, `.xvd`, `AppxManifest.xml`, or `MicrosoftGame.config` entry and choose **Inspect**. The bridge reports XValkyrie's classification; it does not run guest code, decrypt or mount packages, or prove compatibility. A PE signature alone does not prove a file is an Xbox game. The bridge is an isolated helper, not a separate emulator application. Xbox One launch remains disabled.

The bridge code in `integrations/xvalkyrie-bridge/` is GPL-3.0-only, as is [XValkyrie](https://github.com/sammwyy/xvalkyrie). It is built separately, is not bundled in Savepoint's binary packages, and requires its own license compliance and source distribution if redistributed. It uses XValkyrie revision `66e6cafaac631539e446f43a0d5c211bcd7c2aef`; APIs and status classifications may change in later revisions. CMake downloads XValkyrie's pinned third-party build dependencies. Consult their licenses as well.

## Linux build and install

From a Savepoint source checkout, with Git, CMake 3.25+, a C++20 compiler and XValkyrie's [Linux build prerequisites](https://github.com/sammwyy/xvalkyrie/blob/66e6cafaac631539e446f43a0d5c211bcd7c2aef/README.md) installed:

```sh
git clone https://github.com/sammwyy/xvalkyrie.git /tmp/savepoint-xvalkyrie-src
git -C /tmp/savepoint-xvalkyrie-src checkout 66e6cafaac631539e446f43a0d5c211bcd7c2aef
bridge="$PWD/integrations/xvalkyrie-bridge"
cmake -S /tmp/savepoint-xvalkyrie-src -B /tmp/savepoint-xvalkyrie-build \
  -DXV_VULKAN=OFF -DBUILD_TESTING=OFF \
  -DCMAKE_PROJECT_XValkyrie_INCLUDE="$bridge/inject.cmake" \
  -DSAVEPOINT_BRIDGE_SOURCE="$bridge/bridge.cpp"
cmake --build /tmp/savepoint-xvalkyrie-build --target savepoint-xvalkyrie-bridge
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/open-game-library/tools"
install -m 755 /tmp/savepoint-xvalkyrie-src/build/linux/savepoint-xvalkyrie-bridge \
  "${XDG_CONFIG_HOME:-$HOME/.config}/open-game-library/tools/"
```

The bridge was built and tested on Linux against that upstream revision using synthetic malformed PE and XVD files and an unpacked title manifest. They produced expected classifications; a manifest symlink escaping its title directory was rejected; no real Xbox game or title execution was tested. XValkyrie explicitly does **not** execute Xbox titles on Linux. A Windows CI build and preflight smoke test passed; title execution remains untested in Savepoint. A real Windows backend requires a separately designed integration of `xv::runtime::execute`, graphics, input, audio, saves, and process lifecycle, followed by a trial on Windows with compatible authorized content. Its upstream execution function explicitly warns it is not sandboxed. The default bridge exposes inspection only; a separately gated Windows execution prototype is described below.

## Experimental Windows execution work in progress

A Windows-only `experimental-run` bridge entry point and a Savepoint-side command-line worker have been started, and a Windows CI build and preflight smoke test passed; **title execution has not been tested**. The regular library Play action remains disabled. The bridge's execution option is off by default; on non-Windows builds CMake rejects enabling it. A bridge built without the option reports `execution: false` through the `capabilities` command.

The experimental code calls XValkyrie's `runtime::title_target`, `runtime::title_registry`, and `runtime::execute` for an executable identified as Xbox One, using a separate per-title saves and shader-cache folder. It requests the upstream offline network mode and leaves missing imports disallowed. That setting is not a network sandbox. The worker requires an unpacked `.exe` with a PE signature or a recognized title manifest; the bridge resolves manifests with XValkyrie and refuses executables outside their title directory, asks the bridge for its protocol and execution capability, and constructs a separate process without a shell. XVC/XVD files are rejected. **A separate process is not a security sandbox:** the upstream runtime warns that guest code runs without one. Do not execute untrusted titles.

For a future Windows development trial, configure XValkyrie at the pinned revision with the same injection variables above plus `-DSAVEPOINT_XV_EXPERIMENTAL_EXECUTION=ON`, then build `savepoint-xvalkyrie-bridge`. The CI build and capability check passed; graphics, audio, input, save behavior, title compatibility, and execution failure handling still need verification. After a Windows build exists, the source harness can be checked without launching the game using:

```text
python -m emulator_frontend.xbox_one_backend --bridge PATH_TO_BRIDGE_EXE --game PATH_TO_UNPACKED_GAME_EXE
```

The harness requires a bridge that advertises protocol 1 and experimental execution. Its explicit `--execute` flag requests a real launch; do not use it until the Windows build has been reviewed and tested. This is not enabled in the normal Savepoint UI or distributed as a prebuilt Windows backend.

The worker now also requires `preflight: true` and invokes the native
`preflight FILE` command before reporting readiness or constructing an execution
trial. The command requires an Xbox One target and an upstream runnable import
plan; malformed files, unknown/other targets and unresolved imports are rejected.
Older bridge binaries must be rebuilt. This check does not execute guest code,
prove compatibility, or prevent the title files changing before execution.
The execution path still re-reads and checks its executable. The December 1
Windows rebuild and negative native tests passed; no real title was run.

The manually triggered **Experimental Xbox One bridge check** GitHub Actions
workflow builds this pinned Windows bridge, runs the worker validation tests,
checks its capability response, and inspects a synthetic malformed executable.
It does not run guest code, test a game, or publish a binary. A successful
workflow is build and preflight evidence only; see its run results for status.

The [Windows CI run](https://github.com/LoganDoesThings/open-game-library/actions/runs/46351386089) built the execution-enabled bridge at Savepoint commit `4d1c413` against XValkyrie `66e6cafaac631539e446f43a0d5c211bcd7c2aef`. It passed the worker tests, capability check and malformed PE inspection. No guest executable was run.

See the [Windows laptop test guide](xbox-one-windows-laptop-test.md) for the build and validation sequence.
