"""SDL2 joystick diagnostics and game-input bridge for the libretro host.

ControllerMonitor — detects and reads connected joysticks for the UI test page.
GamepadInput      — translates SDL joystick state into libretro button values
                    during a game session.  It is loaded inside the host process
                    alongside the core.

Default libretro button layout (RETRO_DEVICE_JOYPAD):
  0 B, 1 Y, 2 Select, 3 Start, 4 Up, 5 Down, 6 Left, 7 Right,
  8 A, 9 X, 10 L, 11 R, 12 L2, 13 R2, 14 L3, 15 R3

Default axis mapping (SDL GameController-like):
  axis 0 = left stick X, axis 1 = left stick Y,
  axis 2 = right stick X, axis 3 = right stick Y,
  axis 4 = left trigger, axis 5 = right trigger  (SDL_GameController order)
"""
from __future__ import annotations

import ctypes
from typing import Dict, List, Optional

from .sdl_runtime import find_sdl2


# ---------------------------------------------------------------------------
# Default binding tables
# ---------------------------------------------------------------------------

# libretro button id -> (SDL button index, or None if axis-driven)
#
# These are the defaults for a generic/Xbox-layout controller where
# SDL maps the face buttons as:
#   0=A(south), 1=B(east), 2=X(west), 3=Y(north),
#   4=LB, 5=RB, 6=Back/Select, 7=Start, 8=L3, 9=R3,
#   10=Guide
#
# libretro  <-> Xbox face:   B=south(0), Y=west(2), A=east(1), X=north(3)
DEFAULT_BTN_MAP: Dict[int, int] = {
    0:  0,   # B  → SDL button 0 (A/south on Xbox)
    1:  2,   # Y  → SDL button 2 (X/west  on Xbox)
    2:  6,   # Select → SDL button 6 (Back/Select)
    3:  7,   # Start  → SDL button 7 (Start/Menu)
    8:  1,   # A  → SDL button 1 (B/east  on Xbox)
    9:  3,   # X  → SDL button 3 (Y/north on Xbox)
    10: 4,   # L  → SDL button 4 (LB)
    11: 5,   # R  → SDL button 5 (RB)
    14: 8,   # L3 → SDL button 8
    15: 9,   # R3 → SDL button 9
}

# libretro button id -> (axis_index, direction): direction +1 or -1
DEFAULT_AXIS_BTN_MAP: Dict[int, tuple] = {
    4:  (1, -1),  # Up    → left stick Y negative
    5:  (1,  1),  # Down  → left stick Y positive
    6:  (0, -1),  # Left  → left stick X negative
    7:  (0,  1),  # Right → left stick X positive
    12: (4,  1),  # L2    → left trigger  (axis 4)
    13: (5,  1),  # R2    → right trigger (axis 5)
}

# SDL axis index -> libretro axis id
#   libretro: 0=left X, 1=left Y, 2=right X, 3=right Y
DEFAULT_ANALOG_MAP: Dict[int, tuple] = {
    0: (0, 0),  # SDL axis 0 → retro left stick X
    1: (0, 1),  # SDL axis 1 → retro left stick Y
    2: (1, 0),  # SDL axis 2 → retro right stick X
    3: (1, 1),  # SDL axis 3 → retro right stick Y
}

# SDL_GameController button IDs are standardized across mapped controllers.
STANDARD_BTN_MAP = {
    0: 0,   # libretro B -> SDL A / south
    1: 2,   # libretro Y -> SDL X / west
    2: 4,   # Select -> Back
    3: 6,   # Start -> Start
    4: 11,  # D-pad up
    5: 12,  # D-pad down
    6: 13,  # D-pad left
    7: 14,  # D-pad right
    8: 1,   # libretro A -> SDL B / east
    9: 3,   # libretro X -> SDL Y / north
    10: 9,  # Left shoulder
    11: 10, # Right shoulder
    14: 7,  # Left stick click
    15: 8,  # Right stick click
}
STANDARD_ANALOG_AXES = (0, 1, 2, 3, 4, 5)

# Deadzone for axis-driven digital buttons (0-32767)
AXIS_DEADZONE = 10000

# SDL hat values → libretro D-pad buttons set
HAT_UP    = 0x01
HAT_RIGHT = 0x02
HAT_DOWN  = 0x04
HAT_LEFT  = 0x08
HAT_TO_BUTTONS = {
    HAT_UP:    4,   # libretro Up
    HAT_DOWN:  5,
    HAT_LEFT:  6,
    HAT_RIGHT: 7,
}


DEFAULT_KEYBOARD_MAP: Dict[int, int] = {
    0: 27, 1: 4, 2: 229, 3: 40,
    4: 82, 5: 81, 6: 80, 7: 79,
    8: 29, 9: 22, 10: 20, 11: 26,
    12: 225, 13: 8, 16: 12, 17: 14, 18: 13, 19: 15,
    20: 23, 21: 10, 22: 9, 23: 11, 24: 224,
}

KEYBOARD_BUTTON_NAMES = {
    0: "B", 1: "Y", 2: "Select", 3: "Start",
    4: "Up", 5: "Down", 6: "Left", 7: "Right",
    8: "A", 9: "X", 10: "L", 11: "R",
    12: "L2 (GameCube L)", 13: "R2 (GameCube R)",
    16: "Right stick up", 17: "Right stick down",
    18: "Right stick left", 19: "Right stick right",
    20: "Wii GameCube D-pad up", 21: "Wii GameCube D-pad down",
    22: "Wii GameCube D-pad left", 23: "Wii GameCube D-pad right",
    24: "Wii GameCube half-tilt modifier",
}

SDL_SCANCODES = {
    **{chr(ord("A") + index): 4 + index for index in range(26)},
    **{str((index + 1) % 10): 30 + index for index in range(10)},
    "Enter": 40, "Escape": 41, "Backspace": 42, "Tab": 43, "Space": 44,
    "Right Shift": 229, "Left Shift": 225, "Right Ctrl": 228, "Left Ctrl": 224,
    "Right Alt": 230, "Left Alt": 226,
    "Up": 82, "Down": 81, "Left": 80, "Right": 79,
}


def normalize_controller_bindings(bindings: Optional[dict] = None) -> dict:
    """Validate saved SDL button and axis mappings and fill in defaults."""
    if bindings is None:
        bindings = {}
    if not isinstance(bindings, dict):
        raise ValueError("Controller bindings must be a JSON object.")

    normalized = {
        "btn": dict(DEFAULT_BTN_MAP),
        "axis_btn": dict(DEFAULT_AXIS_BTN_MAP),
        "analog": dict(DEFAULT_ANALOG_MAP),
    }

    raw_buttons = bindings.get("btn", {})
    if not isinstance(raw_buttons, dict):
        raise ValueError("Controller button bindings must be an object.")
    for raw_id, raw_index in raw_buttons.items():
        try:
            button_id, button_index = int(raw_id), int(raw_index)
        except (TypeError, ValueError) as exc:
            raise ValueError("Controller button bindings must use numeric IDs.") from exc
        if not 0 <= button_id <= 15 or not -1 <= button_index < 128:
            raise ValueError("Controller button IDs must be 0–15 and SDL buttons -1–127.")
        normalized["btn"][button_id] = button_index

    raw_axis_buttons = bindings.get("axis_btn", {})
    if not isinstance(raw_axis_buttons, dict):
        raise ValueError("Controller axis-button bindings must be an object.")
    for raw_id, raw_pair in raw_axis_buttons.items():
        try:
            button_id = int(raw_id)
            axis_index, direction = int(raw_pair[0]), int(raw_pair[1])
        except (TypeError, ValueError, IndexError, KeyError) as exc:
            raise ValueError("Controller axis-button bindings must be [axis, direction] pairs.") from exc
        if not 0 <= button_id <= 15 or not 0 <= axis_index < 32 or direction not in (-1, 1):
            raise ValueError("Controller axis-button bindings contain an invalid ID, axis, or direction.")
        normalized["axis_btn"][button_id] = (axis_index, direction)

    raw_analog = bindings.get("analog", {})
    if not isinstance(raw_analog, dict):
        raise ValueError("Controller analog bindings must be an object.")
    for raw_axis, raw_pair in raw_analog.items():
        try:
            sdl_axis = int(raw_axis)
            retro_index, retro_axis = int(raw_pair[0]), int(raw_pair[1])
        except (TypeError, ValueError, IndexError, KeyError) as exc:
            raise ValueError("Controller analog bindings must be [stick, axis] pairs.") from exc
        if not 0 <= sdl_axis < 32 or retro_index not in (0, 1) or retro_axis not in (0, 1):
            raise ValueError("Controller analog bindings contain an invalid SDL axis or libretro target.")
        normalized["analog"][sdl_axis] = (retro_index, retro_axis)
    return normalized


def normalize_input_bindings(bindings: Optional[dict] = None) -> dict:
    """Validate the saved keyboard/controller maps and supply missing defaults."""
    if bindings is None:
        bindings = {}
    if not isinstance(bindings, dict):
        raise ValueError("Input bindings must be a JSON object.")

    raw_keyboard = bindings.get("keyboard", {})
    if not isinstance(raw_keyboard, dict):
        raise ValueError("Keyboard bindings must be an object.")
    keyboard = dict(DEFAULT_KEYBOARD_MAP)
    for raw_id, raw_scancode in raw_keyboard.items():
        try:
            button_id, scancode = int(raw_id), int(raw_scancode)
        except (TypeError, ValueError) as exc:
            raise ValueError("Keyboard bindings must use numeric IDs and SDL scancodes.") from exc
        if button_id not in KEYBOARD_BUTTON_NAMES or not 1 <= scancode <= 511:
            raise ValueError("Keyboard bindings contain an invalid libretro button or SDL scancode.")
        keyboard[button_id] = scancode

    return {
        "keyboard": keyboard,
        "controller": normalize_controller_bindings(bindings.get("controller")),
    }


class ControllerError(Exception):
    pass


# ---------------------------------------------------------------------------
# ControllerMonitor (UI diagnostics — no game session needed)
# ---------------------------------------------------------------------------

class ControllerMonitor:
    """Read connected SDL joystick devices without grabbing input."""

    def __init__(self):
        name = find_sdl2()
        if not name:
            raise ControllerError("SDL2 was not found. Install the SDL2 runtime to test controllers.")
        try:
            self.sdl = ctypes.CDLL(name)
            self._configure()
            if self.sdl.SDL_InitSubSystem(0x00000200) != 0:  # SDL_INIT_JOYSTICK
                raise ControllerError("SDL2 could not initialize joystick input.")
        except (OSError, AttributeError) as exc:
            raise ControllerError(f"Could not load SDL2 controller support: {exc}") from exc
        self.handles = []

    def _configure(self):
        sdl = self.sdl
        signatures = {
            "SDL_InitSubSystem":  ([ctypes.c_uint32], ctypes.c_int),
            "SDL_QuitSubSystem":  ([ctypes.c_uint32], None),
            "SDL_NumJoysticks":   ([], ctypes.c_int),
            "SDL_JoystickUpdate": ([], None),
            "SDL_JoystickOpen":   ([ctypes.c_int], ctypes.c_void_p),
            "SDL_JoystickClose":  ([ctypes.c_void_p], None),
            "SDL_JoystickName":   ([ctypes.c_void_p], ctypes.c_char_p),
            "SDL_JoystickGetAttached": ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickNumButtons":  ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickNumAxes":     ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickNumHats":     ([ctypes.c_void_p], ctypes.c_int),
            "SDL_JoystickGetButton":   ([ctypes.c_void_p, ctypes.c_int], ctypes.c_uint8),
            "SDL_JoystickGetAxis":     ([ctypes.c_void_p, ctypes.c_int], ctypes.c_int16),
            "SDL_JoystickGetHat":      ([ctypes.c_void_p, ctypes.c_int], ctypes.c_uint8),
        }
        for function, (args, result) in signatures.items():
            fn = getattr(sdl, function)
            fn.argtypes, fn.restype = args, result

    def refresh(self):
        self._close_handles()
        count = self.sdl.SDL_NumJoysticks()
        if count < 0:
            raise ControllerError("SDL2 could not enumerate controllers.")
        self.handles = [handle for index in range(count)
                        if (handle := self.sdl.SDL_JoystickOpen(index))]
        return [self.name(handle) for handle in self.handles]

    def name(self, handle):
        raw = self.sdl.SDL_JoystickName(handle)
        return raw.decode("utf-8", errors="replace") if raw else "Unknown controller"

    def read(self, index):
        if index < 0 or index >= len(self.handles):
            return "Select a controller, then press a button or move a stick."
        s = self.sdl
        s.SDL_JoystickUpdate()
        handle = self.handles[index]
        if not s.SDL_JoystickGetAttached(handle):
            return "Controller disconnected. Select Refresh devices."
        buttons = [str(i) for i in range(min(128, max(0, s.SDL_JoystickNumButtons(handle))))
                   if s.SDL_JoystickGetButton(handle, i)]
        axes = [f"{i}: {s.SDL_JoystickGetAxis(handle, i)}"
                for i in range(min(32, max(0, s.SDL_JoystickNumAxes(handle))))]
        hats = [f"{i}: {s.SDL_JoystickGetHat(handle, i)}"
                for i in range(min(16, max(0, s.SDL_JoystickNumHats(handle))))]
        return (f"Pressed buttons: {', '.join(buttons) or 'none'}\n"
                f"Axes: {', '.join(axes) or 'none'}\n"
                f"Hats: {', '.join(hats) or 'none'}")

    def _close_handles(self):
        for handle in self.handles:
            self.sdl.SDL_JoystickClose(handle)
        self.handles = []

    def close(self):
        self._close_handles()
        self.sdl.SDL_QuitSubSystem(0x00000200)


# ---------------------------------------------------------------------------
# GamepadInput — in-game controller → libretro bridge
# ---------------------------------------------------------------------------

class GamepadInput:
    """Route SDL joystick state into libretro input callbacks.

    One instance is created by the libretro host after SDL is initialised.
    Call ``poll()`` every frame (from ``input_poll``), then
    ``button_state(port, btn_id)`` and ``analog_state(port, index, axis_id)``
    from ``input_state``.

    ``bindings`` is a dict loaded from the user's config::

        {
            "btn": {"0": 0, "1": 2, ...},     # libretro_id: sdl_button_index
            "axis_btn": {"4": [1, -1], ...},   # libretro_id: [sdl_axis, direction]
            "analog": {"0": [0, 0], ...}       # sdl_axis_idx: [retro_index, retro_axis]
        }

    If ``bindings`` is None, default Xbox-layout maps are used.
    """

    def __init__(self, sdl: ctypes.CDLL, bindings: Optional[dict] = None,
                 max_players: int = 4):
        self.sdl = sdl
        self.max_players = max_players
        self._configure_sdl()

        normalized = normalize_controller_bindings(bindings)
        self.btn_map = normalized["btn"]
        self.axis_btn_map = normalized["axis_btn"]
        self.analog_map = normalized["analog"]
        defaults = normalize_controller_bindings()
        self.use_standard_mapping = normalized == defaults
        self.handles: List[ctypes.c_void_p] = []
        self._controller_handles: List[Optional[ctypes.c_void_p]] = []
        self._hat_states: List[int] = []
        self._btn_states: List[List[int]] = []
        self._axis_states: List[List[int]] = []
        self._standard_btn_states: List[Optional[List[int]]] = []
        self._standard_axis_states: List[Optional[List[int]]] = []
        self._open_joysticks()

    # ------------------------------------------------------------------
    def _configure_sdl(self):
        s = self.sdl
        for name, args, result in [
            ("SDL_NumJoysticks",    [],                            ctypes.c_int),
            ("SDL_JoystickOpen",    [ctypes.c_int],                ctypes.c_void_p),
            ("SDL_JoystickClose",   [ctypes.c_void_p],             None),
            ("SDL_JoystickUpdate",  [],                            None),
            ("SDL_JoystickGetAttached", [ctypes.c_void_p],         ctypes.c_int),
            ("SDL_JoystickNumButtons",  [ctypes.c_void_p],         ctypes.c_int),
            ("SDL_JoystickNumAxes",     [ctypes.c_void_p],         ctypes.c_int),
            ("SDL_JoystickNumHats",     [ctypes.c_void_p],         ctypes.c_int),
            ("SDL_JoystickGetButton",   [ctypes.c_void_p, ctypes.c_int], ctypes.c_uint8),
            ("SDL_JoystickGetAxis",     [ctypes.c_void_p, ctypes.c_int], ctypes.c_int16),
            ("SDL_JoystickGetHat",      [ctypes.c_void_p, ctypes.c_int], ctypes.c_uint8),
            ("SDL_IsGameController", [ctypes.c_int], ctypes.c_int),
            ("SDL_GameControllerOpen", [ctypes.c_int], ctypes.c_void_p),
            ("SDL_GameControllerClose", [ctypes.c_void_p], None),
            ("SDL_GameControllerGetJoystick", [ctypes.c_void_p], ctypes.c_void_p),
            ("SDL_GameControllerGetAttached", [ctypes.c_void_p], ctypes.c_int),
            ("SDL_GameControllerGetButton", [ctypes.c_void_p, ctypes.c_int], ctypes.c_uint8),
            ("SDL_GameControllerGetAxis", [ctypes.c_void_p, ctypes.c_int], ctypes.c_int16),
        ]:
            try:
                fn = getattr(s, name)
            except AttributeError:
                if name.startswith("SDL_GameController") or name == "SDL_IsGameController":
                    continue
                raise
            fn.argtypes, fn.restype = args, result

    def _open_joysticks(self):
        s = self.sdl
        count = s.SDL_NumJoysticks()
        for i in range(min(count, self.max_players)):
            controller = None
            if (self.use_standard_mapping and hasattr(s, "SDL_IsGameController")
                    and s.SDL_IsGameController(i)):
                controller = s.SDL_GameControllerOpen(i)
                handle = s.SDL_GameControllerGetJoystick(controller) if controller else None
                if not handle and controller:
                    s.SDL_GameControllerClose(controller)
                    controller = None
            else:
                handle = None
            if not handle:
                handle = s.SDL_JoystickOpen(i)
            if handle:
                self.handles.append(handle)
                self._controller_handles.append(controller)

    # ------------------------------------------------------------------
    def poll(self):
        """Call once per frame, inside the libretro input_poll callback."""
        s = self.sdl
        s.SDL_JoystickUpdate()
        self._btn_states = []
        self._axis_states = []
        self._hat_states = []
        self._standard_btn_states = []
        self._standard_axis_states = []
        for handle, controller in zip(self.handles, self._controller_handles):
            attached = (s.SDL_GameControllerGetAttached(controller) if controller
                        else s.SDL_JoystickGetAttached(handle))
            if not attached:
                self._btn_states.append([])
                self._axis_states.append([])
                self._hat_states.append(0)
                self._standard_btn_states.append(None)
                self._standard_axis_states.append(None)
                continue
            if controller:
                buttons = [s.SDL_GameControllerGetButton(controller, i) for i in range(21)]
                axes = [s.SDL_GameControllerGetAxis(controller, i)
                        for i in STANDARD_ANALOG_AXES]
                self._btn_states.append([])
                self._axis_states.append([])
                self._hat_states.append(0)
                self._standard_btn_states.append(buttons)
                self._standard_axis_states.append(axes)
                continue
            nb = max(0, s.SDL_JoystickNumButtons(handle))
            na = max(0, s.SDL_JoystickNumAxes(handle))
            nh = max(0, s.SDL_JoystickNumHats(handle))
            self._btn_states.append([s.SDL_JoystickGetButton(handle, i) for i in range(nb)])
            self._axis_states.append([s.SDL_JoystickGetAxis(handle, i) for i in range(na)])
            # Combine all hats into one bitmask for port
            hat = 0
            for hi in range(nh):
                hat |= s.SDL_JoystickGetHat(handle, hi)
            self._hat_states.append(hat)
            self._standard_btn_states.append(None)
            self._standard_axis_states.append(None)

    # ------------------------------------------------------------------
    def button_state(self, port: int, btn_id: int) -> int:
        """Return 1 if libretro button ``btn_id`` is pressed on ``port``."""
        if port < 0 or port >= len(self._btn_states):
            return 0
        standard = (self._standard_btn_states[port]
                    if port < len(self._standard_btn_states) else None)
        if standard is not None:
            button = STANDARD_BTN_MAP.get(btn_id)
            if button is not None and standard[button]:
                return 1
            trigger_axis = {12: 4, 13: 5}.get(btn_id)
            if trigger_axis is not None:
                axes = self._standard_axis_states[port]
                return int(axes[trigger_axis] > AXIS_DEADZONE)
            return 0
        btns = self._btn_states[port]
        axes = self._axis_states[port] if port < len(self._axis_states) else []
        hat  = self._hat_states[port]  if port < len(self._hat_states)  else 0

        # Hat d-pad (highest priority so d-pad on hats works out of the box)
        if btn_id in HAT_TO_BUTTONS.values():
            hat_bit = {v: k for k, v in HAT_TO_BUTTONS.items()}.get(btn_id, 0)
            if hat & hat_bit:
                return 1

        # Button map
        if btn_id in self.btn_map:
            sdl_btn = self.btn_map[btn_id]
            if 0 <= sdl_btn < len(btns) and btns[sdl_btn]:
                return 1

        # Axis-driven digital button
        if btn_id in self.axis_btn_map:
            ax_idx, direction = self.axis_btn_map[btn_id]
            if ax_idx < len(axes):
                val = axes[ax_idx]
                if direction > 0 and val > AXIS_DEADZONE:
                    return 1
                if direction < 0 and val < -AXIS_DEADZONE:
                    return 1

        return 0

    def analog_state(self, port: int, index: int, axis_id: int) -> int:
        """Return the analog axis value (-32767..32767) for the libretro analog stick."""
        if port < 0 or port >= len(self._axis_states):
            return 0
        standard_axes = (self._standard_axis_states[port]
                         if port < len(self._standard_axis_states) else None)
        if standard_axes is not None:
            for sdl_ax, (retro_idx, retro_axis) in self.analog_map.items():
                if (retro_idx == index and retro_axis == axis_id
                        and 0 <= sdl_ax < 4):
                    return max(-32767, min(32767, int(standard_axes[sdl_ax])))
            return 0
        axes = self._axis_states[port]
        for sdl_ax, (retro_idx, retro_axis) in self.analog_map.items():
            if retro_idx == index and retro_axis == axis_id and sdl_ax < len(axes):
                return max(-32767, min(32767, int(axes[sdl_ax])))
        return 0

    # ------------------------------------------------------------------
    def close(self):
        for handle, controller in zip(self.handles, self._controller_handles):
            if controller:
                self.sdl.SDL_GameControllerClose(controller)
            else:
                self.sdl.SDL_JoystickClose(handle)
        self.handles = []
        self._controller_handles = []

    # ------------------------------------------------------------------
    @staticmethod
    def default_bindings() -> dict:
        """Return the default binding tables as a JSON-serialisable dict."""
        return {
            "btn": {str(k): v for k, v in DEFAULT_BTN_MAP.items()},
            "axis_btn": {str(k): list(v) for k, v in DEFAULT_AXIS_BTN_MAP.items()},
            "analog": {str(k): list(v) for k, v in DEFAULT_ANALOG_MAP.items()},
        }

    @staticmethod
    def libretro_button_names() -> Dict[int, str]:
        return {
            0: "B", 1: "Y", 2: "Select", 3: "Start",
            4: "Up", 5: "Down", 6: "Left", 7: "Right",
            8: "A", 9: "X", 10: "L", 11: "R",
            12: "L2", 13: "R2", 14: "L3", 15: "R3",
        }
