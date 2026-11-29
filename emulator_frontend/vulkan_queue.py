"""An isolated Vulkan graphics-queue smoke test, not a libretro video backend.

Creates a logical device and verifies an image-to-buffer readback. Presentation and
libretro Vulkan context negotiation are intentionally not provided here.
"""
from __future__ import annotations
import ctypes as C
import ctypes.util
import json
import sys

from .vulkan_probe import ApplicationInfo, InstanceCreateInfo
from .vulkan_transfer import TransferBuffer, VulkanTestImage

P = C.c_void_p
U = C.c_uint32


class Extent3D(C.Structure):
    _fields_ = [('width', U), ('height', U), ('depth', U)]


class QueueFamilyProperties(C.Structure):
    _fields_ = [('queueFlags', U), ('queueCount', U), ('timestampValidBits', U), ('minImageTransferGranularity', Extent3D)]


class DeviceQueueCreateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U), ('queueFamilyIndex', U),
                ('queueCount', U), ('pQueuePriorities', C.POINTER(C.c_float))]


class DeviceCreateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U), ('queueCreateInfoCount', U),
                ('pQueueCreateInfos', C.POINTER(DeviceQueueCreateInfo)), ('enabledLayerCount', U),
                ('ppEnabledLayerNames', P), ('enabledExtensionCount', U), ('ppEnabledExtensionNames', P),
                ('pEnabledFeatures', P)]


class CommandPoolCreateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U), ('queueFamilyIndex', U)]


class CommandBufferAllocateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('commandPool', C.c_uint64), ('level', U), ('commandBufferCount', U)]


class CommandBufferBeginInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U), ('pInheritanceInfo', P)]


class SubmitInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('waitSemaphoreCount', U), ('pWaitSemaphores', P),
                ('pWaitDstStageMask', P), ('commandBufferCount', U), ('pCommandBuffers', C.POINTER(P)),
                ('signalSemaphoreCount', U), ('pSignalSemaphores', P)]


def _bind(lib, name, args, result=C.c_int32):
    fn = getattr(lib, name)
    fn.argtypes, fn.restype = args, result
    return fn


def _check(result, operation):
    if result != 0:
        raise RuntimeError(f'{operation} failed (Vulkan result {result})')


def run_queue_test():
    if C.sizeof(P) != 8:
        return {'success': False, 'message': 'Vulkan queue test currently supports 64-bit systems only.'}
    name = ctypes.util.find_library('vulkan') or ('vulkan-1.dll' if sys.platform == 'win32' else None)
    if not name:
        return {'success': False, 'message': 'Vulkan loader not found.'}
    try:
        lib = C.CDLL(name)
        create_instance = _bind(lib, 'vkCreateInstance', [C.POINTER(InstanceCreateInfo), P, C.POINTER(P)])
        destroy_instance = _bind(lib, 'vkDestroyInstance', [P, P], None)
        enumerate_devices = _bind(lib, 'vkEnumeratePhysicalDevices', [P, C.POINTER(U), C.POINTER(P)])
        get_properties = _bind(lib, 'vkGetPhysicalDeviceProperties', [P, P], None)
        get_families = _bind(lib, 'vkGetPhysicalDeviceQueueFamilyProperties', [P, C.POINTER(U), C.POINTER(QueueFamilyProperties)], None)
        create_device = _bind(lib, 'vkCreateDevice', [P, C.POINTER(DeviceCreateInfo), P, C.POINTER(P)])
        destroy_device = _bind(lib, 'vkDestroyDevice', [P, P], None)
        get_queue = _bind(lib, 'vkGetDeviceQueue', [P, U, U, C.POINTER(P)], None)
        create_pool = _bind(lib, 'vkCreateCommandPool', [P, C.POINTER(CommandPoolCreateInfo), P, C.POINTER(C.c_uint64)])
        destroy_pool = _bind(lib, 'vkDestroyCommandPool', [P, C.c_uint64, P], None)
        allocate = _bind(lib, 'vkAllocateCommandBuffers', [P, C.POINTER(CommandBufferAllocateInfo), C.POINTER(P)])
        begin = _bind(lib, 'vkBeginCommandBuffer', [P, C.POINTER(CommandBufferBeginInfo)])
        end = _bind(lib, 'vkEndCommandBuffer', [P])
        submit = _bind(lib, 'vkQueueSubmit', [P, U, C.POINTER(SubmitInfo), C.c_uint64])
        wait = _bind(lib, 'vkQueueWaitIdle', [P])
        app = ApplicationInfo(0, None, b'Savepoint Vulkan queue test', 0, b'Savepoint', 0, 1 << 22)
        create_info = InstanceCreateInfo(1, None, 0, C.pointer(app), 0, None, 0, None)
        instance = P()
        _check(create_instance(C.byref(create_info), None, C.byref(instance)), 'Instance creation')
        try:
            count = U()
            _check(enumerate_devices(instance, C.byref(count), None), 'Device enumeration')
            if not 0 < count.value <= 64:
                raise RuntimeError('No Vulkan device, or too many devices, were reported.')
            devices = (P * count.value)()
            _check(enumerate_devices(instance, C.byref(count), devices), 'Device enumeration')
            candidates = []
            for physical in devices[:count.value]:
                raw = (C.c_uint64 * 256)()
                get_properties(physical, C.byref(raw))
                header = C.cast(raw, C.POINTER(U))
                label = C.string_at(C.addressof(raw) + 20, 256).split(b'\0', 1)[0].decode('utf-8', 'replace')
                families_count = U()
                get_families(physical, C.byref(families_count), None)
                if not 0 < families_count.value <= 256:
                    continue
                families = (QueueFamilyProperties * families_count.value)()
                get_families(physical, C.byref(families_count), families)
                for index, family in enumerate(families[:families_count.value]):
                    if family.queueCount and family.queueFlags & 1:  # VK_QUEUE_GRAPHICS_BIT
                        candidates.append((header[4] == 4, physical, index, label))
                        break
            if not candidates:
                raise RuntimeError('No Vulkan graphics queue was found.')
            # Prefer hardware; do not assume a particular vendor or selected GPU.
            _, physical, family_index, device_name = min(candidates, key=lambda c: c[0])
            priority = C.c_float(1.0)
            queue_info = DeviceQueueCreateInfo(2, None, 0, family_index, 1, C.pointer(priority))
            device_info = DeviceCreateInfo(3, None, 0, 1, C.pointer(queue_info), 0, None, 0, None, None)
            device = P()
            _check(create_device(physical, C.byref(device_info), None, C.byref(device)), 'Logical device creation')
            try:
                queue = P()
                get_queue(device, family_index, 0, C.byref(queue))
                if not queue:
                    raise RuntimeError('Vulkan returned a null graphics queue.')
                pool_info = CommandPoolCreateInfo(39, None, 0, family_index)
                pool = C.c_uint64()
                _check(create_pool(device, C.byref(pool_info), None, C.byref(pool)), 'Command pool creation')
                try:
                    alloc_info = CommandBufferAllocateInfo(40, None, pool.value, 0, 1)
                    command = P()
                    _check(allocate(device, C.byref(alloc_info), C.byref(command)), 'Command buffer allocation')
                    begin_info = CommandBufferBeginInfo(42, None, 1, None)  # one-time submit
                    transfer = TransferBuffer(lib, physical, device)
                    image = None
                    try:
                        image = VulkanTestImage(lib, physical, device)
                        _check(begin(command, C.byref(begin_info)), 'Command buffer begin')
                        image.record_copy(command, transfer)
                        _check(end(command), 'Command buffer end')
                        submit_info = SubmitInfo(4, None, 0, None, None, 1, C.pointer(command), 0, None)
                        _check(submit(queue, 1, C.byref(submit_info), 0), 'Graphics queue submission')
                        _check(wait(queue), 'Graphics queue completion')
                        actual = transfer.read()
                        if actual != bytes((255, 0, 0, 255)) * (transfer.size // 4):
                            raise RuntimeError('GPU image readback did not match the expected pixels.')
                        return {'success': True, 'device': device_name, 'bytes_verified': len(actual),
                                'message': 'Vulkan image rendered and 64 bytes of GPU readback verified.'}
                    finally:
                        if image is not None:
                            image.close()
                        transfer.close()
                finally:
                    destroy_pool(device, pool, None)
            finally:
                destroy_device(device, None)
        finally:
            destroy_instance(instance, None)
    except (OSError, AttributeError, RuntimeError) as exc:
        return {'success': False, 'message': str(exc)}


def main():
    print(json.dumps(run_queue_test()))


if __name__ == '__main__':
    main()
