# XValkyrie preflight bridge

Savepoint can optionally use a small separate bridge linked to XValkyrie's own `xv_launcher` analysis code. Select an Xbox One `.exe`, `.xvc` or `.xvd` entry and choose **Inspect**. The bridge reports XValkyrie's classification; it does not run guest code, decrypt or mount packages, or prove compatibility. A PE signature alone does not prove a file is an Xbox game. The bridge is an isolated helper, not a separate emulator application. Xbox One launch remains disabled.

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

The bridge was built and tested on Linux against that upstream revision using synthetic malformed PE and XVD files. Both produced expected classifications; no real Xbox game or title execution was tested. XValkyrie explicitly does **not** execute Xbox titles on Linux. Windows build and runtime are untested in Savepoint. A real Windows backend requires a separately designed integration of `xv::runtime::execute`, graphics, input, audio, saves, and process lifecycle, followed by a trial on Windows with compatible authorized content. Its upstream execution function explicitly warns it is not sandboxed. The bridge in this revision exposes inspection only; it does not wrap or call execution.
