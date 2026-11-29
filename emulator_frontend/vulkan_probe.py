"""Read-only Vulkan loader/device discovery, intended for an isolated process.

This does not create a window, test presentation, or implement libretro Vulkan.
"""
from __future__ import annotations
import ctypes as C
import ctypes.util
import json
import sys


class ApplicationInfo(C.Structure):
    _fields_ = [('sType', C.c_uint32), ('pNext', C.c_void_p), ('pApplicationName', C.c_char_p),
                ('applicationVersion', C.c_uint32), ('pEngineName', C.c_char_p),
                ('engineVersion', C.c_uint32), ('apiVersion', C.c_uint32)]


class InstanceCreateInfo(C.Structure):
    _fields_ = [('sType', C.c_uint32), ('pNext', C.c_void_p), ('flags', C.c_uint32),
                ('pApplicationInfo', C.POINTER(ApplicationInfo)), ('enabledLayerCount', C.c_uint32),
                ('ppEnabledLayerNames', C.c_void_p), ('enabledExtensionCount', C.c_uint32),
                ('ppEnabledExtensionNames', C.c_void_p)]


class QueueFamilyProperties(C.Structure):
    _fields_ = [('queueFlags', C.c_uint32), ('queueCount', C.c_uint32),
                ('timestampValidBits', C.c_uint32), ('minImageTransferGranularity', C.c_uint32 * 3)]


class ExtensionProperties(C.Structure):
    _fields_ = [('extensionName', C.c_char * 256), ('specVersion', C.c_uint32)]


def version(value):
    return f'{(value >> 22) & 0x7f}.{(value >> 12) & 0x3ff}.{value & 0xfff}'


def graphics_compute_queues(families):
    """Identify queues usable for a shared Vulkan graphics/compute device."""
    return [index for index, family in enumerate(families)
            if family.queueCount and (family.queueFlags & 0x3) == 0x3]


def inspect_vulkan():
    name = ctypes.util.find_library('vulkan')
    if not name and sys.platform == 'win32':
        name = 'vulkan-1.dll'
    if not name:
        return {'available': False, 'message': 'Vulkan loader was not found.', 'devices': []}
    try:
        lib = C.CDLL(name)
        create = lib.vkCreateInstance
        create.argtypes = [C.POINTER(InstanceCreateInfo), C.c_void_p, C.POINTER(C.c_void_p)]
        create.restype = C.c_int32
        destroy = lib.vkDestroyInstance
        destroy.argtypes = [C.c_void_p, C.c_void_p]
        destroy.restype = None
        enumerate_devices = lib.vkEnumeratePhysicalDevices
        enumerate_devices.argtypes = [C.c_void_p, C.POINTER(C.c_uint32), C.POINTER(C.c_void_p)]
        enumerate_devices.restype = C.c_int32
        properties = lib.vkGetPhysicalDeviceProperties
        properties.argtypes = [C.c_void_p, C.c_void_p]
        properties.restype = None
        queue_properties = lib.vkGetPhysicalDeviceQueueFamilyProperties
        queue_properties.argtypes = [C.c_void_p, C.POINTER(C.c_uint32), C.POINTER(QueueFamilyProperties)]
        queue_properties.restype = None
        enumerate_extensions = lib.vkEnumerateDeviceExtensionProperties
        enumerate_extensions.argtypes = [C.c_void_p, C.c_char_p, C.POINTER(C.c_uint32), C.POINTER(ExtensionProperties)]
        enumerate_extensions.restype = C.c_int32
        app = ApplicationInfo(0, None, b'Savepoint Vulkan probe', 0, b'Savepoint', 0, 1 << 22)
        settings = InstanceCreateInfo(1, None, 0, C.pointer(app), 0, None, 0, None)
        instance = C.c_void_p()
        result = create(C.byref(settings), None, C.byref(instance))
        if result != 0:
            return {'available': False, 'message': f'Vulkan instance creation failed (code {result}).', 'devices': []}
        try:
            count = C.c_uint32()
            result = enumerate_devices(instance, C.byref(count), None)
            if result != 0:
                return {'available': False, 'message': f'Device enumeration failed (code {result}).', 'devices': []}
            if count.value == 0:
                return {'available': False, 'message': 'Vulkan loaded, but no device was reported.', 'devices': []}
            if count.value > 64:
                return {'available': False, 'message': 'Vulkan reported too many devices.', 'devices': []}
            handles = (C.c_void_p * count.value)()
            result = enumerate_devices(instance, C.byref(count), handles)
            if result not in (0, 5):  # VK_INCOMPLETE: the returned entries are still valid
                return {'available': False, 'message': f'Device enumeration failed (code {result}).', 'devices': []}
            devices = []
            for handle in handles[:count.value]:
                # VkPhysicalDeviceProperties begins with five uint32 values and a
                # 256-byte name. Allocate more than the full Vulkan 1.x structure.
                raw = (C.c_uint64 * 256)()
                properties(handle, C.byref(raw))
                header = C.cast(raw, C.POINTER(C.c_uint32))
                device_name = C.string_at(C.addressof(raw) + 20, 256).split(b'\0', 1)[0]
                family_count = C.c_uint32()
                queue_properties(handle, C.byref(family_count), None)
                queues = None
                if 0 < family_count.value <= 256:
                    families = (QueueFamilyProperties * family_count.value)()
                    queue_properties(handle, C.byref(family_count), families)
                    queues = graphics_compute_queues(families[:family_count.value])
                extension_count = C.c_uint32()
                extension_result = enumerate_extensions(handle, None, C.byref(extension_count), None)
                swapchain = None
                if extension_result == 0 and extension_count.value == 0:
                    swapchain = False
                elif extension_result == 0 and extension_count.value <= 4096:
                    extensions = (ExtensionProperties * extension_count.value)()
                    extension_result = enumerate_extensions(handle, None, C.byref(extension_count), extensions)
                    # An incomplete enumeration cannot prove that an extension is missing.
                    if extension_result == 0:
                        swapchain = any(item.extensionName == b'VK_KHR_swapchain'
                                        for item in extensions[:extension_count.value])
                devices.append({'name': device_name.decode('utf-8', errors='replace'),
                                'api': version(header[0]), 'type': int(header[4]),
                                'api_1_1': (header[0] & 0x1fffffff) >= ((1 << 22) | (1 << 12)),
                                'graphics_compute_queues': queues, 'swapchain_extension': swapchain})
            return {'available': bool(devices), 'message': 'Vulkan device enumeration completed.', 'devices': devices}
        finally:
            destroy(instance, None)
    except (OSError, AttributeError) as exc:
        return {'available': False, 'message': f'Vulkan probe failed: {exc}', 'devices': []}


def main():
    print(json.dumps(inspect_vulkan()))


if __name__ == '__main__':
    main()
