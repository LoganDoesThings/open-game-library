"""Experimental out-of-process libretro host using the SDL2 runtime.

Implements a limited libretro subset with experimental desktop OpenGL and Vulkan
support. It does not load RetroArch. Unsupported environment requests return false.
"""
from __future__ import annotations
import argparse
import ctypes as C
import json
import os
import sys
import time
from pathlib import Path

from .core import data_dir, game_save_directory, performance_settings
from .three_ds_audio import missing_homebrew_audio_marker
from .sdl_runtime import find_sdl2
from .libretro_types import HardwareRender
from .opengl_host import OpenGLHost
from .controllers import GamepadInput, normalize_input_bindings
from .display_geometry import fitted_rect, pointer_position
from .core_requirements import check_core_requirements
from .atomic_file import atomic_write

P = C.c_void_p
U = C.c_uint
ENV = C.CFUNCTYPE(C.c_bool, U, P)
VIDEO = C.CFUNCTYPE(None, P, U, U, C.c_size_t)
AUDIO = C.CFUNCTYPE(None, C.c_int16, C.c_int16)
BATCH = C.CFUNCTYPE(C.c_size_t, C.POINTER(C.c_int16), C.c_size_t)
POLL = C.CFUNCTYPE(None)
INPUT = C.CFUNCTYPE(C.c_int16, U, U, U, U)
GET_FRAMEBUFFER = C.CFUNCTYPE(C.c_size_t)
GET_PROC_ADDRESS = C.CFUNCTYPE(P, C.c_char_p)
HW_FRAME_VALID = C.c_void_p(-1).value
MAX_IN_MEMORY_CONTENT = 512 * 1024 * 1024
MAX_SAVE_RAM = 512 * 1024 * 1024
MAX_QUEUED_AUDIO_BYTES = 262144


def read_in_memory_content(path):
    """Avoid reading arbitrarily large disc images into host memory."""
    if path.stat().st_size > MAX_IN_MEMORY_CONTENT:
        raise RuntimeError('This core requested the entire game in memory; files larger than 512 MiB are not supported in that mode.')
    return path.read_bytes()

class SystemInfo(C.Structure):
    _fields_ = [('name', C.c_char_p), ('version', C.c_char_p), ('extensions', C.c_char_p), ('need_fullpath', C.c_bool), ('block_extract', C.c_bool)]
class Geometry(C.Structure):
    _fields_ = [('base_width', U), ('base_height', U), ('max_width', U), ('max_height', U), ('aspect_ratio', C.c_float)]
class Timing(C.Structure):
    _fields_ = [('fps', C.c_double), ('sample_rate', C.c_double)]
class AVInfo(C.Structure):
    _fields_ = [('geometry', Geometry), ('timing', Timing)]
class GameInfo(C.Structure):
    _fields_ = [('path', C.c_char_p), ('data', P), ('size', C.c_size_t), ('meta', C.c_char_p)]
class Variable(C.Structure):
    _fields_ = [('key', C.c_char_p), ('value', C.c_char_p)]
class CoreMessage(C.Structure):
    _fields_ = [('message', C.c_char_p), ('frames', U)]
class AudioSpec(C.Structure):
    _fields_ = [('freq', C.c_int), ('format', C.c_uint16), ('channels', C.c_uint8), ('silence', C.c_uint8), ('samples', C.c_uint16), ('padding', C.c_uint16), ('size', C.c_uint32), ('callback', P), ('userdata', P)]
class RendererInfo(C.Structure):
    _fields_ = [('name', C.c_char_p), ('flags', U), ('num_texture_formats', U), ('texture_formats', U * 16), ('max_texture_width', C.c_int), ('max_texture_height', C.c_int)]
class Rect(C.Structure):
    _fields_ = [('x', C.c_int), ('y', C.c_int), ('w', C.c_int), ('h', C.c_int)]


def function(lib, name, args, result):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn

class Host:
    def __init__(self, core_path, game_path, root, settings=None, bindings=None, system=None):
        self.core_path, self.game_path = Path(core_path), Path(game_path)
        self.system = system
        if not self.core_path.is_file() or not self.game_path.is_file():
            raise RuntimeError('Core or game file does not exist.')
        check_core_requirements(self.core_path)
        self.input_bindings = normalize_input_bindings(bindings)
        self.keyboard_bindings = self.input_bindings["keyboard"]
        name = find_sdl2()
        if not name:
            raise RuntimeError('SDL2 runtime not found.')
        self.s = C.CDLL(name)
        self._sdl_functions()
        if os.environ.get('SAVEPOINT_ENABLE_WII_REMOTE') == '1':
            if not self.s.SDL_SetHint(b'SDL_JOYSTICK_HIDAPI_WII', b'1'):
                print('Warning: SDL2 did not enable its Wii Remote HIDAPI driver.', flush=True)
        # SDL_INIT_JOYSTICK is required for the raw gamepad bridge.
        if self.s.SDL_Init(0x20 | 0x10 | 0x200) != 0:
            raise RuntimeError('SDL initialization failed: ' + self.error())
        self.core = C.CDLL(str(self.core_path))
        self._core_functions()
        self.pixel_format = 0
        self.settings = performance_settings(settings, {'threads': os.cpu_count()})
        resolution = {'native': '256x192', '2x': '512x384', '3x': '768x576', '4x': '1024x768'}.get(self.settings['ds_resolution'])
        self.option_overrides = {
            b'desmume_use_external_bios': self.settings['ds_external_bios'].encode(),
            # These cores use the host's desktop OpenGL path.
            b'rpcs3_renderer': b'opengl',
            b'xemu_renderer': b'opengl',
            b'desmume_pointer_mouse': b'enabled',
            b'desmume_pointer_type': b'touch',
            b'desmume_screens_layout': b'left/right' if self.settings['dual_screen_layout'] == 'side by side' else b'top/bottom',
            b'citra_layout_option': b'side_by_side' if self.settings['dual_screen_layout'] == 'side by side' else b'default',
            b'citra_resolution_factor': {'native': b'1', '2x': b'2', '3x': b'3', '4x': b'4'}[self.settings['three_ds_resolution']],
            b'citra_custom_textures': self.settings['three_ds_custom_textures'].encode(),
            b'dolphin_efb_scale': {'native': b'1', '2x': b'2', '3x': b'3'}[self.settings['dolphin_resolution']],
        }
        if self.settings['ds_threads'] != 'default':
            self.option_overrides[b'desmume_num_cores'] = self.settings['ds_threads'].encode()
        if resolution:
            self.option_overrides[b'desmume_internal_resolution'] = resolution.encode()
        self.capture_frame = False
        self.variables = {}
        self.frame = None
        self.window = self.renderer = self.texture = None
        self.texture_size = None
        self.audio_device = 0
        self.audio_frames_received = 0
        self.audio_frames_queued = 0
        self.audio_queue_error = False
        self.core_name = b''
        self.partial_save_size = None
        self.frames = 0
        self.shutdown_requested = False
        self.loaded = False
        self.save_writes_allowed = False
        self.initialized = False
        self.failed_core_load = False
        self.hardware_render_requested = False
        self.hardware_request = None
        self.hardware = None
        self.vulkan = None
        self.vulkan_started = False
        self.vulkan_negotiation = None
        self.experimental_vulkan = os.environ.get('SAVEPOINT_EXPERIMENTAL_VULKAN') == '1'
        self.hardware_frame_size = None
        self.frame_size = None
        self.video_error = None
        self.hw_frame_callback = GET_FRAMEBUFFER(lambda: self.hardware.fbo.value if self.hardware else 0)
        self.hw_proc_callback = GET_PROC_ADDRESS(lambda name: self.s.SDL_GL_GetProcAddress(name))
        self.keys = None
        # Gamepad bridge: initialised here so SDL joystick subsystem is already up
        try:
            self.gamepad = GamepadInput(self.s, bindings=self.input_bindings["controller"])
            if self.gamepad.handles:
                print(f'Controllers detected: {len(self.gamepad.handles)}', flush=True)
            else:
                print('No controllers detected; keyboard input only.', flush=True)
        except (AttributeError, OSError, ValueError) as exc:
            print(f'Controller initialisation failed: {exc}', flush=True)
            self.gamepad = None
        self.system_dir = Path(root) / 'system'
        self.assets_dir = Path(root) / 'assets'
        self.save_dir = game_save_directory(root, str(self.game_path))
        self.system_dir.mkdir(parents=True, exist_ok=True)
        self.assets_dir.mkdir(parents=True, exist_ok=True)
        self.save_dir.mkdir(parents=True, exist_ok=True)
        self.paths = [os.fsencode(str(self.system_dir)), os.fsencode(str(self.save_dir)), os.fsencode(str(self.assets_dir))]
        self.callbacks = (ENV(self.environment), VIDEO(self.video), AUDIO(self.audio), BATCH(self.audio_batch), POLL(self.input_poll), INPUT(self.input_state))
        self.core.retro_set_environment(self.callbacks[0])
        self.core.retro_set_video_refresh(self.callbacks[1])
        self.core.retro_set_audio_sample(self.callbacks[2])
        self.core.retro_set_audio_sample_batch(self.callbacks[3])
        self.core.retro_set_input_poll(self.callbacks[4])
        self.core.retro_set_input_state(self.callbacks[5])

    def error(self):
        value = self.s.SDL_GetError()
        return value.decode(errors='replace') if value else 'unknown error'

    def _sdl_functions(self):
        s = self.s
        for name, args, result in [
            ('SDL_Init',[U],C.c_int), ('SDL_Quit',[],None), ('SDL_GetError',[],C.c_char_p),
            ('SDL_SetHint',[C.c_char_p,C.c_char_p],C.c_bool),
            ('SDL_CreateWindow',[C.c_char_p,C.c_int,C.c_int,C.c_int,C.c_int,U],P), ('SDL_DestroyWindow',[P],None),
            ('SDL_CreateRenderer',[P,C.c_int,U],P), ('SDL_DestroyRenderer',[P],None),
            ('SDL_GetRendererInfo',[P,C.POINTER(RendererInfo)],C.c_int),
            ('SDL_GetRendererOutputSize',[P,C.POINTER(C.c_int),C.POINTER(C.c_int)],C.c_int),
            ('SDL_CreateTexture',[P,U,C.c_int,C.c_int,C.c_int],P), ('SDL_DestroyTexture',[P],None),
            ('SDL_UpdateTexture',[P,P,P,C.c_int],C.c_int), ('SDL_RenderClear',[P],C.c_int),
            ('SDL_SetRenderDrawColor',[P,C.c_uint8,C.c_uint8,C.c_uint8,C.c_uint8],C.c_int),
            ('SDL_RenderCopy',[P,P,P,P],C.c_int), ('SDL_RenderPresent',[P],None),
            ('SDL_PollEvent',[P],C.c_int), ('SDL_GetKeyboardState',[P],C.POINTER(C.c_uint8)),
            ('SDL_GetWindowSize',[P,C.POINTER(C.c_int),C.POINTER(C.c_int)],None),
            ('SDL_GL_SetAttribute',[C.c_int,C.c_int],C.c_int),
            ('SDL_GL_CreateContext',[P],P), ('SDL_GL_DeleteContext',[P],None),
            ('SDL_GL_MakeCurrent',[P,P],C.c_int), ('SDL_GL_GetProcAddress',[C.c_char_p],P),
            ('SDL_GL_GetDrawableSize',[P,C.POINTER(C.c_int),C.POINTER(C.c_int)],None),
            ('SDL_GL_SwapWindow',[P],None),
            ('SDL_GetMouseState',[C.POINTER(C.c_int),C.POINTER(C.c_int)],U),
            ('SDL_GetCurrentAudioDriver',[],C.c_char_p),
            ('SDL_OpenAudioDevice',[C.c_char_p,C.c_int,C.POINTER(AudioSpec),C.POINTER(AudioSpec),C.c_int],U),
            ('SDL_PauseAudioDevice',[U,C.c_int],None), ('SDL_CloseAudioDevice',[U],None),
            ('SDL_QueueAudio',[U,P,C.c_uint32],C.c_int), ('SDL_GetQueuedAudioSize',[U],C.c_uint32),
        ]:
            function(s,name,args,result)

    def _core_functions(self):
        c = self.core
        for name, args, result in [
            ('retro_api_version',[],U), ('retro_init',[],None), ('retro_deinit',[],None),
            ('retro_get_system_info',[C.POINTER(SystemInfo)],None), ('retro_get_system_av_info',[C.POINTER(AVInfo)],None),
            ('retro_load_game',[C.POINTER(GameInfo)],C.c_bool), ('retro_unload_game',[],None), ('retro_run',[],None),
            ('retro_get_memory_data',[U],P), ('retro_get_memory_size',[U],C.c_size_t),
            ('retro_set_environment',[ENV],None), ('retro_set_video_refresh',[VIDEO],None), ('retro_set_audio_sample',[AUDIO],None),
            ('retro_set_audio_sample_batch',[BATCH],None), ('retro_set_input_poll',[POLL],None), ('retro_set_input_state',[INPUT],None),
        ]:
            function(c,name,args,result)

    def environment(self, cmd, data):
        try:
            if cmd == 7:  # RETRO_ENVIRONMENT_SHUTDOWN
                self.shutdown_requested = True
                return True
            if cmd in (6, 60) and data:  # legacy and extended core messages
                # Both message structures begin with the same message pointer.
                message = C.cast(data, C.POINTER(CoreMessage)).contents.message
                if message:
                    print('Core message:', message.decode(errors='replace'), flush=True)
                return True
            if cmd == 56 and self.experimental_vulkan and data:
                C.cast(data, C.POINTER(U))[0] = 6
                return True
            if cmd == (41 | 0x10000) and self.vulkan and data:
                C.cast(data, C.POINTER(P))[0] = C.addressof(self.vulkan.interface)
                return True
            if cmd == (43 | 0x10000) and self.experimental_vulkan and data:
                from .vulkan_core import Negotiation, NegotiationV1
                negotiation = C.cast(data, C.POINTER(NegotiationV1)).contents
                if negotiation.interface_type != 0 or negotiation.interface_version not in (1, 2):
                    return False
                if negotiation.interface_version >= 2:
                    extended = C.cast(data, C.POINTER(Negotiation)).contents
                    if extended.create_instance or extended.create_device2:
                        return False
                self.vulkan_negotiation = Negotiation(negotiation.interface_type, negotiation.interface_version,
                                                     negotiation.get_application_info, negotiation.create_device,
                                                     negotiation.destroy_device, None, None)
                return True
            if cmd in (9, 30, 31):
                C.cast(data,C.POINTER(C.c_char_p))[0] = self.paths[{9: 0, 31: 1, 30: 2}[cmd]]
                return True
            if cmd == 10:
                value = C.cast(data,C.POINTER(U))[0]
                if value not in (0,1,2): return False
                self.pixel_format = value
                return True
            if cmd == 14:
                self.hardware_render_requested = True
                if not data:
                    return False
                request = C.cast(data, C.POINTER(HardwareRender)).contents
                if request.context_type == 6 and request.context_reset and self.experimental_vulkan:
                    self.hardware_request = HardwareRender.from_buffer_copy(request)
                    return True
                if request.context_type not in (1, 3) or not request.context_reset:
                    detail = ''
                    if request.context_type == 6:
                        detail = (' (experimental Vulkan is disabled)' if not self.experimental_vulkan
                                  else ' (missing context reset callback)')
                    print(f'Unsupported hardware context type: {request.context_type}{detail}', flush=True)
                    return False
                request.get_current_framebuffer = C.cast(self.hw_frame_callback, P).value
                request.get_proc_address = C.cast(self.hw_proc_callback, P).value
                self.hardware_request = HardwareRender.from_buffer_copy(request)
                return True
            if cmd == 16:
                v = C.cast(data,C.POINTER(Variable)); index = 0
                while v[index].key:
                    raw = v[index].value or b''
                    choices = [value.strip() for value in raw.split(b';',1)[-1].strip().split(b'|')]
                    requested = self.option_overrides.get(v[index].key)
                    # Older DeSmuME releases spell this value "enable".
                    if v[index].key == b'desmume_pointer_mouse' and requested == b'enabled' and b'enabled' not in choices and b'enable' in choices:
                        requested = b'enable'
                    selected = requested if requested in choices else choices[0]
                    self.variables[v[index].key] = selected
                    if requested:
                        print(f"Core option {v[index].key.decode(errors='replace')}: {selected.decode(errors='replace')}" + (" (requested value unavailable)" if selected != requested else ""), flush=True)
                    index += 1
                return True
            if cmd == 15:
                v = C.cast(data,C.POINTER(Variable))
                value = self.variables.get(v[0].key)
                if value is None: return False
                v[0].value = value
                return True
            if cmd == 17:
                C.cast(data,C.POINTER(C.c_bool))[0] = False
                return True
            if cmd == 3:  # overscan
                C.cast(data,C.POINTER(C.c_bool))[0] = False
                return True
            if cmd == 4:  # supports duplicate frames
                C.cast(data,C.POINTER(C.c_bool))[0] = True
                return True
            if cmd in (11, 18):  # optional input descriptors and no-game hint
                return True
            return False
        except Exception as exc:
            print('Environment callback error:',exc,flush=True)
            return False

    def video(self, data, width, height, pitch):
        if not data or not width or not height: return
        try:
            if width > 8192 or height > 8192: raise ValueError('Unsupported frame size')
            self.frame_size = (width, height)
            if data == HW_FRAME_VALID:
                if self.vulkan:
                    raw = self.vulkan.read_frame(width, height)
                    self.pixel_format = 1
                    pixels = C.create_string_buffer(raw)
                    self.video(C.cast(pixels, P), width, height, width * 4)
                    return
                if not self.hardware:
                    raise RuntimeError('Hardware frame received without an OpenGL context.')
                self.hardware.present(width, height)
                self.hardware_frame_size = (width, height)
                return
            bytes_per_pixel = 4 if self.pixel_format == 1 else 2
            if pitch < width * bytes_per_pixel or pitch > 8192 * 4:
                raise ValueError('Invalid software frame pitch')
            if not self.renderer or self.capture_frame:
                self.frame = (C.string_at(data, pitch * height), width, height, pitch, self.pixel_format)
            if not self.renderer: return
            if self.texture_size != (width,height,self.pixel_format):
                if self.texture: self.s.SDL_DestroyTexture(self.texture)
                # libretro: 0=XRGB1555, 1=XRGB8888, 2=RGB565
                formats = (353570562, 372645892, 353701890)
                self.texture = self.s.SDL_CreateTexture(self.renderer, formats[self.pixel_format], 1, width, height)
                if not self.texture: raise RuntimeError('Texture creation failed: '+self.error())
                self.texture_size = (width,height,self.pixel_format)
            if self.s.SDL_UpdateTexture(self.texture,None,data,pitch) != 0: raise RuntimeError(self.error())
            w=C.c_int(); h=C.c_int(); self.s.SDL_GetRendererOutputSize(self.renderer,C.byref(w),C.byref(h))
            dest=Rect(*fitted_rect(w.value,h.value,width,height))
            self.s.SDL_SetRenderDrawColor(self.renderer,0,0,0,255)
            self.s.SDL_RenderClear(self.renderer)
            self.s.SDL_RenderCopy(self.renderer,self.texture,None,C.byref(dest))
            self.s.SDL_RenderPresent(self.renderer)
        except Exception as exc:
            print('Video error:',exc,flush=True)
            self.video_error = str(exc)

    def audio(self, left, right):
        data = (C.c_int16 * 2)(left,right)
        self.audio_batch(data,1)
    def audio_batch(self, samples, count):
        if count and (not samples or count > MAX_QUEUED_AUDIO_BYTES // 4):
            return 0
        self.audio_frames_received += count
        if self.audio_device and count:
            queued = self.s.SDL_GetQueuedAudioSize(self.audio_device)
            if queued + count * 4 <= MAX_QUEUED_AUDIO_BYTES:
                if self.s.SDL_QueueAudio(self.audio_device,samples,count*4) == 0:
                    self.audio_frames_queued += count
                else:
                    self.audio_queue_error = True
        return count
    def input_poll(self):
        self.keys = self.s.SDL_GetKeyboardState(None)
        if self.gamepad:
            self.gamepad.poll()

    def input_state(self, port, device, index, ident):
        # --- RETRO_DEVICE_JOYPAD (1) ---
        if device == 1:
            if ident > 15:
                return 0
            # Gamepad has priority; keyboard is a fallback for port 0
            if self.gamepad and self.gamepad.button_state(port, ident):
                return 1
            if port == 0 and self.keys:
                # Wii GameCube D-pad controls are independent of the main
                # stick: in Brawl the D-pad taunts while the stick moves.
                wii_gc = (getattr(self, 'system', None) == 'Wii'
                          and getattr(self, 'core_name', b'').lower().startswith(b'dolphin')
                          and getattr(self, 'settings', {}).get('wii_controller') == 'GameCube')
                key_id = 20 + ident - 4 if wii_gc and 4 <= ident <= 7 else ident
                scancode = self.keyboard_bindings.get(key_id)
                return int(bool(self.keys[scancode])) if scancode is not None else 0
            return 0
        # --- RETRO_DEVICE_ANALOG (5) ---
        if device == 5:
            value = self.gamepad.analog_state(port, index, ident) if self.gamepad else 0
            if value or port != 0 or index not in (0, 1) or ident not in (0, 1) or not self.keys:
                return value
            negative, positive = ((6, 7) if ident == 0 else (4, 5)) if index == 0 else ((18, 19) if ident == 0 else (16, 17))
            def pressed(button):
                code = self.keyboard_bindings.get(button)
                return bool(code is not None and self.keys[code])
            wii_gc = (getattr(self, 'system', None) == 'Wii'
                      and getattr(self, 'core_name', b'').lower().startswith(b'dolphin')
                      and getattr(self, 'settings', {}).get('wii_controller') == 'GameCube')
            magnitude = 16384 if index == 0 and wii_gc and pressed(24) else 32767
            return (int(pressed(positive)) - int(pressed(negative))) * magnitude
        # --- RETRO_DEVICE_POINTER (6) ---
        if device == 6 and self.window:
            x=C.c_int(); y=C.c_int(); w=C.c_int(); h=C.c_int()
            buttons=self.s.SDL_GetMouseState(C.byref(x),C.byref(y)); self.s.SDL_GetWindowSize(self.window,C.byref(w),C.byref(h))
            frame_width,frame_height = self.frame_size or (w.value,h.value)
            px,py,inside=pointer_position(x.value,y.value,w.value,h.value,frame_width,frame_height)
            if ident == 0: return px
            if ident == 1: return py
            if ident == 2: return int(inside and bool(buttons & 1))
        return 0

    def configure_wii_controller(self):
        """Select Dolphin's GameCube-on-Wii device after the core is running."""
        if (self.system != 'Wii' or not self.core_name.lower().startswith(b'dolphin')
                or self.settings['wii_controller'] != 'GameCube'):
            return
        setter = getattr(self.core, 'retro_set_controller_port_device', None)
        if setter:
            setter.argtypes = [U, U]; setter.restype = None
            setter(0, (6 << 8) | 1)
            print('Wii Dolphin: GameCube controller selected for player 1.', flush=True)
        else:
            print('Wii Dolphin: core does not expose controller selection.', flush=True)

    def run(self, max_frames=0, screenshot=None):
        self.capture_frame = bool(screenshot)
        if self.core.retro_api_version() != 1: raise RuntimeError('Unsupported libretro API version.')
        info=SystemInfo(); self.core.retro_get_system_info(C.byref(info))
        self.core_name = info.name or b''
        print('Core:', (info.name or b'?').decode(errors='replace'), (info.version or b'').decode(errors='replace'),flush=True)
        self.core.retro_init(); self.initialized=True
        path=os.fsencode(str(self.game_path.absolute()))
        content=None
        if not info.need_fullpath:
            content=C.create_string_buffer(read_in_memory_content(self.game_path))
        game=GameInfo(path, C.cast(content,P) if content else None, len(content)-1 if content else 0, None)
        if not self.core.retro_load_game(C.byref(game)):
            # Some cores cannot safely deinitialize after a failed graphics setup.
            # The isolated host process will release its resources on exit.
            self.initialized = False
            self.failed_core_load = True
            if self.hardware_render_requested:
                raise RuntimeError('Core requested a hardware context that could not be provided.')
            raise RuntimeError('Core rejected this game.')
        self.loaded=True
        if self.hardware_request and self.hardware_request.context_type == 6:
            from .vulkan_core import VulkanCoreContext
            self.vulkan = VulkanCoreContext(self.vulkan_negotiation)
            print('Experimental Vulkan core bridge initialized.', flush=True)
        self.restore_save()
        self.save_writes_allowed=True
        av=AVInfo(); self.core.retro_get_system_av_info(C.byref(av))
        width,height=av.geometry.base_width,av.geometry.base_height
        if not width or not height or width > 8192 or height > 8192: raise RuntimeError('Core reported invalid video dimensions.')
        fps=av.timing.fps if 1 <= av.timing.fps <= 240 else 60.0
        print(f'Video: {width}x{height}, {fps:.2f} fps; audio: {av.timing.sample_rate:.0f} Hz',flush=True)
        scale = int(self.settings['scale'])
        if self.hardware_request and not self.vulkan:
            try:
                self.hardware = OpenGLHost(self.s, self.hardware_request, width, height,
                                           av.geometry.max_width, av.geometry.max_height, scale,
                                           self.settings['filter'])
                self.window = self.hardware.window
                self.hardware.start()
            except Exception:
                # A core may have partially initialized native graphics state.
                self.failed_core_load = True
                raise
        else:
            self.window=self.s.SDL_CreateWindow(b'Savepoint - Game',0x2FFF0000,0x2FFF0000,min(width*scale,4096),min(height*scale,4096),0x24)
            if not self.window: raise RuntimeError('Window creation failed: '+self.error())
            self.s.SDL_SetHint(b'SDL_RENDER_SCALE_QUALITY', b'1' if self.settings['filter'] == 'linear' else b'0')
            renderer = self.settings['renderer']
            if renderer == 'software':
                self.renderer = self.s.SDL_CreateRenderer(self.window, -1, 1)
                used = 'software'
            else:
                self.renderer = self.s.SDL_CreateRenderer(self.window, -1, 2)
                used = 'accelerated'
                if not self.renderer and renderer == 'auto':
                    self.renderer = self.s.SDL_CreateRenderer(self.window, -1, 1)
                    used = 'software fallback'
            if not self.renderer: raise RuntimeError('Renderer creation failed: '+self.error())
            details = RendererInfo()
            backend = ''
            if self.s.SDL_GetRendererInfo(self.renderer, C.byref(details)) == 0 and details.name:
                backend = ' (' + details.name.decode(errors='replace') + ')'
            print(f'Renderer: {used}{backend}; scaling: {self.settings["filter"]}; window scale: {scale}x', flush=True)
            if self.vulkan and self.hardware_request.context_reset:
                C.CFUNCTYPE(None)(self.hardware_request.context_reset)()
                self.vulkan_started = True
                if self.vulkan.error:
                    raise RuntimeError(self.vulkan.error)
        if 8000 <= av.timing.sample_rate <= 192000:
            desired=AudioSpec(int(av.timing.sample_rate),0x8010,2,0,1024,0,0,None,None); obtained=AudioSpec()
            self.audio_device=self.s.SDL_OpenAudioDevice(None,0,C.byref(desired),C.byref(obtained),0)
            if self.audio_device:
                driver = self.s.SDL_GetCurrentAudioDriver()
                name = driver.decode(errors='replace') if driver else 'unknown'
                print(f'Audio device opened: {name}; {obtained.freq} Hz, {obtained.channels} channels.', flush=True)
                self.s.SDL_PauseAudioDevice(self.audio_device,0)
            else: print('Audio unavailable:',self.error(),flush=True)
        else:
            print('Audio unavailable: core reported an unsupported sample rate.', flush=True)
        if (self.system == 'Wii' and self.core_name.lower().startswith(b'dolphin')
                and self.settings['wii_controller'] == 'GameCube'):
            print('GameCube defaults: arrows=stick, T/G/F/H=D-pad, Z=A, X=B, S=X, A=Y, left Shift=L, E=R, W=Z, I/J/K/L=C-stick, Enter=Start, Esc=quit. Bindings can be changed in Controllers.', flush=True)
        else:
            print('Default controls: arrows, Z=A, X=B, A=Y, S=X, Q=L, W=R, Enter=Start, right Shift=Select, Esc=quit. Bindings can be changed in Controllers.',flush=True)
        event=C.create_string_buffer(64); deadline=time.monotonic(); running=True
        timing_start = deadline
        timing_frames = self.frames
        slow_frames = 0
        longest_frame = 0.0
        # Dolphin's GameCube-on-Wii subclass must be selected after its game
        # and graphics state are live. Calling it before load can crash the core.
        while running and not self.shutdown_requested and (not max_frames or self.frames < max_frames):
            frame_started = time.monotonic()
            while self.s.SDL_PollEvent(C.byref(event)):
                if C.cast(event,C.POINTER(U))[0] == 0x100: running=False
            keys=self.s.SDL_GetKeyboardState(None)
            if keys and keys[41]: running=False
            if not running: break
            if self.frames == 120:
                self.configure_wii_controller()
            self.core.retro_run(); self.frames += 1
            if self.video_error:
                raise RuntimeError('Video callback failed: ' + self.video_error)
            deadline += 1/fps
            delay=deadline-time.monotonic()
            if delay > 0: time.sleep(min(delay,.05))
            elif delay < -0.25: deadline=time.monotonic()
            frame_seconds = time.monotonic() - frame_started
            longest_frame = max(longest_frame, frame_seconds)
            if frame_seconds > 2.0 / fps:
                slow_frames += 1
        elapsed = time.monotonic() - timing_start
        if elapsed > 0 and self.frames > timing_frames:
            average = (self.frames - timing_frames) / elapsed
            print(f'Host timing: {average:.1f} loop FPS (target {fps:.2f}); '
                  f'{slow_frames} frames over twice the target interval; '
                  f'longest {longest_frame * 1000:.1f} ms.', flush=True)
        if screenshot and self.hardware and self.hardware_frame_size:
            self.hardware.save_ppm(screenshot, *self.hardware_frame_size)
        elif screenshot and self.frame: self.write_screenshot(screenshot)
        print(f'Audio frames: received {self.audio_frames_received}, queued {self.audio_frames_queued}.', flush=True)
        if missing_homebrew_audio_marker(self.core_name, self.game_path, self.save_dir, self.audio_frames_received):
            print('Audio hint: some Azahar 3DS homebrew needs an optional DSP placeholder for high-level audio. '
                  'Close the game and see Diagnostics > Prepare selected 3DS homebrew audio. '
                  'Silent scenes can also produce no audio frames.', flush=True)
        if self.audio_queue_error:
            print('Audio warning: SDL rejected one or more audio batches.', flush=True)
        print(f'Ran {self.frames} frames.',flush=True)

    def restore_save(self):
        ptr=self.core.retro_get_memory_data(0); size=self.core.retro_get_memory_size(0); path=self.save_dir/'save.ram'
        if ptr and size and path.exists():
            if size > MAX_SAVE_RAM:
                raise RuntimeError('Core save RAM exceeds the supported size; refusing to load or overwrite it.')
            with path.open('rb') as save:
                data=save.read(size + 1)
            if len(data)!=size:
                # mGBA initially exposes a 128 KiB buffer before it detects a
                # 32 KiB GBA save. Do not generalize this to unknown cores or sizes.
                partial = (getattr(self, 'core_name', b'').lower() == b'mgba'
                           and self.game_path.suffix.lower() == '.gba'
                           and size == 131072 and len(data) == 32768)
                if not partial:
                    raise RuntimeError('Existing save size does not match core memory; refusing to overwrite it.')
                self.partial_save_size = len(data)
                print('Loaded 32 KiB mGBA save into its initial 128 KiB buffer.', flush=True)
            C.memmove(ptr,data,len(data))
            print('Loaded save RAM from',path,flush=True)
    def write_save(self):
        ptr=self.core.retro_get_memory_data(0); size=self.core.retro_get_memory_size(0)
        partial_size = getattr(self, 'partial_save_size', None)
        if partial_size is not None and (not ptr or size != partial_size):
            raise RuntimeError('mGBA save size did not match the restored save; refusing to overwrite it.')
        if ptr and size:
            if size > MAX_SAVE_RAM:
                raise RuntimeError('Core save RAM exceeds the supported size; refusing to write it.')
            path=self.save_dir/'save.ram'
            atomic_write(path, C.string_at(ptr,size))
            print('Saved RAM to',path,flush=True)
    def write_screenshot(self,path):
        raw,w,h,pitch,fmt=self.frame
        with open(path,'wb') as out:
            out.write(f'P6\n{w} {h}\n255\n'.encode())
            for y in range(h):
                row=bytearray()
                for x in range(w):
                    offset=y*pitch+x*(4 if fmt==1 else 2)
                    value=int.from_bytes(raw[offset:offset+(4 if fmt==1 else 2)],sys.byteorder)
                    if fmt==1: rgb=((value>>16)&255,(value>>8)&255,value&255)
                    elif fmt==2: rgb=(((value>>11)&31)*255//31,((value>>5)&63)*255//63,(value&31)*255//31)
                    else: rgb=(((value>>10)&31)*255//31,((value>>5)&31)*255//31,(value&31)*255//31)
                    row.extend(rgb)
                out.write(row)
    def close(self):
        try:
            if self.loaded:
                if self.save_writes_allowed:
                    self.write_save()
                # Hardware cores may need their live graphics state when they
                # receive context_destroy. Notify before unloading the game,
                # but keep the actual GL context alive until unload completes.
                if self.hardware:
                    self.hardware.notify_context_destroy()
                self.core.retro_unload_game()
            if self.vulkan:
                if self.vulkan_started and self.hardware_request.context_destroy:
                    C.CFUNCTYPE(None)(self.hardware_request.context_destroy)()
                self.vulkan.close()
                self.vulkan = None
            if self.hardware:
                self.hardware.close()
                self.hardware = None
                self.window = None
            if self.initialized: self.core.retro_deinit()
        finally:
            if getattr(self, 'gamepad', None):
                self.gamepad.close()
                self.gamepad = None
            if self.audio_device: self.s.SDL_CloseAudioDevice(self.audio_device)
            if self.texture: self.s.SDL_DestroyTexture(self.texture)
            if self.renderer: self.s.SDL_DestroyRenderer(self.renderer)
            if self.window: self.s.SDL_DestroyWindow(self.window)
            self.s.SDL_Quit()

def main():
    parser=argparse.ArgumentParser(description='Experimental standalone libretro host')
    parser.add_argument('--core',required=True); parser.add_argument('--game',required=True)
    parser.add_argument('--settings', default='{}', help=argparse.SUPPRESS)
    parser.add_argument('--bindings', default='{}', help=argparse.SUPPRESS)
    parser.add_argument('--system', default=None, help=argparse.SUPPRESS)
    parser.add_argument('--frames',type=int,default=0,help=argparse.SUPPRESS)
    parser.add_argument('--screenshot',help=argparse.SUPPRESS)
    args=parser.parse_args()
    host=None
    result=0
    try:
        options = json.loads(args.settings)
        if not isinstance(options, dict): raise ValueError('Settings must be a JSON object.')
        bindings = json.loads(args.bindings)
        if not isinstance(bindings, dict): raise ValueError('Bindings must be a JSON object.')
        host=Host(args.core,args.game,data_dir(), options, bindings, args.system)
        host.run(args.frames,args.screenshot)
    except Exception as exc:
        print('Host error:',exc,file=sys.stderr,flush=True)
        if host and host.failed_core_load:
            # Some cores crash in native library destructors after a failed
            # initialization. This is already a dedicated worker process.
            os._exit(1)
        result=1
    finally:
        if host:
            try: host.close()
            except Exception as exc:
                print('Cleanup error:',exc,file=sys.stderr,flush=True)
                result=1
    return result
if __name__=='__main__': sys.exit(main())
