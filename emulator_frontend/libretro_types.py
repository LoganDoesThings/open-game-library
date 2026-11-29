"""Structures for the public libretro hardware-rendering ABI."""
import ctypes as C


class HardwareRender(C.Structure):
    _fields_ = [
        ('context_type', C.c_uint), ('context_reset', C.c_void_p),
        ('get_current_framebuffer', C.c_void_p), ('get_proc_address', C.c_void_p),
        ('depth', C.c_bool), ('stencil', C.c_bool), ('bottom_left_origin', C.c_bool),
        ('version_major', C.c_uint), ('version_minor', C.c_uint),
        ('cache_context', C.c_bool), ('context_destroy', C.c_void_p),
        ('debug_context', C.c_bool),
    ]
