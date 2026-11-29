"""Isolated SDL/Vulkan surface probe; not a libretro Vulkan backend."""
from __future__ import annotations
import ctypes as C
import ctypes.util
import json
import sys

from .sdl_runtime import find_sdl2
from .vulkan_probe import ApplicationInfo, InstanceCreateInfo, QueueFamilyProperties

P = C.c_void_p
U = C.c_uint32
H = C.c_uint64


def _bind(lib, name, args, result):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn


def _check(code, operation):
    if code != 0:
        raise RuntimeError(f'{operation} failed (Vulkan result {code}).')


def run_surface_test(present=False, visible=False):
    """Create a hidden SDL window and verify Vulkan queues can present to it.

    With present=True, also submit one test image to a swapchain. This is not
    a libretro interface. Run in a separate process because native graphics
    drivers may terminate the process.
    """
    if C.sizeof(P) != 8:
        return {'success': False, 'message': 'The Vulkan surface test requires a 64-bit system.'}
    sdl_name = find_sdl2()
    vk_name = ctypes.util.find_library('vulkan') or ('vulkan-1.dll' if sys.platform == 'win32' else None)
    if not sdl_name or not vk_name:
        return {'success': False, 'message': 'SDL2 or the Vulkan loader was not found.'}
    sdl = None
    window = None
    instance = P()
    surface = H()
    video_initialized = False
    vulkan_loaded = False
    destroy_instance = destroy_surface = None
    try:
        sdl = C.CDLL(sdl_name)
        init = _bind(sdl, 'SDL_Init', [U], C.c_int)
        quit_sdl = _bind(sdl, 'SDL_Quit', [], None)
        get_error = _bind(sdl, 'SDL_GetError', [], C.c_char_p)
        create_window = _bind(sdl, 'SDL_CreateWindow', [C.c_char_p, C.c_int, C.c_int, C.c_int, C.c_int, U], P)
        destroy_window = _bind(sdl, 'SDL_DestroyWindow', [P], None)
        load_vulkan = _bind(sdl, 'SDL_Vulkan_LoadLibrary', [C.c_char_p], C.c_int)
        unload_vulkan = _bind(sdl, 'SDL_Vulkan_UnloadLibrary', [], None)
        get_extensions = _bind(sdl, 'SDL_Vulkan_GetInstanceExtensions', [P, C.POINTER(U), C.POINTER(C.c_char_p)], C.c_int)
        create_surface = _bind(sdl, 'SDL_Vulkan_CreateSurface', [P, P, C.POINTER(H)], C.c_int)

        def sdl_error(operation):
            error = get_error()
            raise RuntimeError(f"{operation}: {error.decode('utf-8', 'replace') if error else 'unknown SDL error'}")

        if init(0x20) != 0:  # SDL_INIT_VIDEO
            sdl_error('SDL video initialization failed')
        video_initialized = True
        if load_vulkan(None) != 0:
            sdl_error('SDL could not load Vulkan')
        vulkan_loaded = True
        window = create_window(b'Savepoint Vulkan frame test', 0x2FFF0000, 0x2FFF0000,
                               640 if visible else 64, 480 if visible else 64,
                               0x10000000 | (0x4 if visible else 0x8))  # VULKAN | SHOWN/HIDDEN
        if not window:
            sdl_error('SDL Vulkan window creation failed')
        count = U()
        if not get_extensions(window, C.byref(count), None):
            sdl_error('SDL Vulkan extension query failed')
        if not 0 < count.value <= 128:
            raise RuntimeError('SDL reported an invalid number of Vulkan instance extensions.')
        names = (C.c_char_p * count.value)()
        if not get_extensions(window, C.byref(count), names):
            sdl_error('SDL Vulkan extension query failed')

        lib = C.CDLL(vk_name)
        create_instance = _bind(lib, 'vkCreateInstance', [C.POINTER(InstanceCreateInfo), P, C.POINTER(P)], C.c_int32)
        destroy_instance = _bind(lib, 'vkDestroyInstance', [P, P], None)
        destroy_surface = _bind(lib, 'vkDestroySurfaceKHR', [P, H, P], None)
        enumerate_devices = _bind(lib, 'vkEnumeratePhysicalDevices', [P, C.POINTER(U), C.POINTER(P)], C.c_int32)
        get_properties = _bind(lib, 'vkGetPhysicalDeviceProperties', [P, P], None)
        get_families = _bind(lib, 'vkGetPhysicalDeviceQueueFamilyProperties', [P, C.POINTER(U), C.POINTER(QueueFamilyProperties)], None)
        surface_support = _bind(lib, 'vkGetPhysicalDeviceSurfaceSupportKHR', [P, U, H, C.POINTER(U)], C.c_int32)
        app = ApplicationInfo(0, None, b'Savepoint surface test', 0, b'Savepoint', 0, (1 << 22))
        info = InstanceCreateInfo(1, None, 0, C.pointer(app), 0, None, count.value, C.cast(names, P))
        _check(create_instance(C.byref(info), None, C.byref(instance)), 'Vulkan instance creation')
        if not create_surface(window, instance, C.byref(surface)):
            sdl_error('Vulkan surface creation failed')
        count = U()
        _check(enumerate_devices(instance, C.byref(count), None), 'Vulkan device enumeration')
        if not 0 < count.value <= 64:
            raise RuntimeError('No Vulkan devices, or too many devices, were reported.')
        devices = (P * count.value)()
        _check(enumerate_devices(instance, C.byref(count), devices), 'Vulkan device enumeration')
        results = []
        candidates = []
        for physical in devices[:count.value]:
            raw = (C.c_uint64 * 256)()
            get_properties(physical, C.byref(raw))
            label = C.string_at(C.addressof(raw) + 20, 256).split(b'\0', 1)[0].decode('utf-8', 'replace')
            header = C.cast(raw, C.POINTER(U))
            family_count = U()
            get_families(physical, C.byref(family_count), None)
            if not 0 < family_count.value <= 256:
                continue
            families = (QueueFamilyProperties * family_count.value)()
            get_families(physical, C.byref(family_count), families)
            compatible = []
            for index, family in enumerate(families[:family_count.value]):
                if not family.queueCount or (family.queueFlags & 3) != 3:
                    continue
                supported = U()
                _check(surface_support(physical, index, surface, C.byref(supported)), 'Vulkan surface support query')
                if supported.value:
                    compatible.append(index)
            results.append({'name': label, 'type': int(header[4]), 'queue_families': compatible})
            if compatible:
                candidates.append((int(header[4]) == 4, physical, compatible[0], label))
        success = any(item['queue_families'] for item in results)
        report = {'success': success, 'devices': results,
                  'message': ('A graphics/compute queue supports presentation to an SDL Vulkan surface.' if success
                              else 'No combined graphics/compute queue could present to this SDL Vulkan surface.')}
        if present and success:
            from .vulkan_present import present_test
            _, physical, family, label = min(candidates, key=lambda c: c[0])
            report['frame'] = present_test(lib, physical, surface, family,
                                           hold_seconds=3 if visible else 0,
                                           width=640 if visible else 64,
                                           height=480 if visible else 64)
            report['device'] = label
            report['message'] = 'A Vulkan test image was submitted for presentation; visible pixels were not verified.'
        return report
    except (OSError, AttributeError, RuntimeError) as exc:
        return {'success': False, 'message': str(exc), 'devices': []}
    finally:
        if surface.value and destroy_surface and instance.value:
            destroy_surface(instance, surface, None)
        if instance.value and destroy_instance:
            destroy_instance(instance, None)
        if window and sdl:
            destroy_window(window)
        if vulkan_loaded and sdl:
            unload_vulkan()
        if video_initialized and sdl:
            quit_sdl()


def main():
    print(json.dumps(run_surface_test(present='--present' in sys.argv[1:], visible='--visible' in sys.argv[1:])))


if __name__ == '__main__':
    main()
