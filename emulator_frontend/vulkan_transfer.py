"""Vulkan transfer/readback primitives for the experimental host.

The self-test uses a small coherent staging buffer. It does not yet import
libretro images or present them to a window.
"""
from __future__ import annotations
import ctypes as C

P = C.c_void_p
U = C.c_uint32
H = C.c_uint64


class MemoryType(C.Structure):
    _fields_ = [('propertyFlags', U), ('heapIndex', U)]


class MemoryHeap(C.Structure):
    _fields_ = [('size', H), ('flags', U)]


class MemoryProperties(C.Structure):
    _fields_ = [('memoryTypeCount', U), ('memoryTypes', MemoryType * 32),
                ('memoryHeapCount', U), ('memoryHeaps', MemoryHeap * 16)]


class BufferCreateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U), ('size', H),
                ('usage', U), ('sharingMode', U), ('queueFamilyIndexCount', U),
                ('pQueueFamilyIndices', C.POINTER(U))]


class MemoryRequirements(C.Structure):
    _fields_ = [('size', H), ('alignment', H), ('memoryTypeBits', U)]


class MemoryAllocateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('allocationSize', H), ('memoryTypeIndex', U)]


class BufferMemoryBarrier(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('srcAccessMask', U), ('dstAccessMask', U),
                ('srcQueueFamilyIndex', U), ('dstQueueFamilyIndex', U), ('buffer', H),
                ('offset', H), ('size', H)]


def _bind(lib, name, args, result=C.c_int32):
    function = getattr(lib, name)
    function.argtypes, function.restype = args, result
    return function


def _check(code, name):
    if code != 0:
        raise RuntimeError(f'{name} failed (Vulkan result {code})')


def select_memory_type(types, allowed_bits, required_flags):
    """Return a compatible type, or fail rather than silently use wrong flags."""
    for index, flags in enumerate(types):
        if allowed_bits & (1 << index) and flags & required_flags == required_flags:
            return index
    raise RuntimeError('No host-visible coherent Vulkan memory type is available.')


class TransferBuffer:
    """Own a transfer destination and its host-visible coherent memory."""
    def __init__(self, lib, physical, device, size=64):
        self.lib, self.device, self.size = lib, device, size
        self.buffer, self.memory = H(), H()
        self.mapped = False
        if size <= 0 or size % 4 or size > 64 * 1024 * 1024:
            raise ValueError('Transfer buffer size must be a positive multiple of four, at most 64 MiB.')
        self.create_buffer = _bind(lib, 'vkCreateBuffer', [P, C.POINTER(BufferCreateInfo), P, C.POINTER(H)])
        self.destroy_buffer = _bind(lib, 'vkDestroyBuffer', [P, H, P], None)
        self.get_requirements = _bind(lib, 'vkGetBufferMemoryRequirements', [P, H, C.POINTER(MemoryRequirements)], None)
        self.get_memory_properties = _bind(lib, 'vkGetPhysicalDeviceMemoryProperties', [P, C.POINTER(MemoryProperties)], None)
        self.allocate_memory = _bind(lib, 'vkAllocateMemory', [P, C.POINTER(MemoryAllocateInfo), P, C.POINTER(H)])
        self.free_memory = _bind(lib, 'vkFreeMemory', [P, H, P], None)
        self.bind_memory = _bind(lib, 'vkBindBufferMemory', [P, H, H, H])
        self.map_memory = _bind(lib, 'vkMapMemory', [P, H, H, H, U, C.POINTER(P)])
        self.unmap_memory = _bind(lib, 'vkUnmapMemory', [P, H], None)
        self.fill = _bind(lib, 'vkCmdFillBuffer', [P, H, H, H, U], None)
        self.barrier = _bind(lib, 'vkCmdPipelineBarrier', [P, U, U, U, U, P, U,
                                                           C.POINTER(BufferMemoryBarrier), U, P], None)
        try:
            info = BufferCreateInfo(12, None, 0, size, 2, 0, 0, None)  # TRANSFER_DST
            _check(self.create_buffer(device, C.byref(info), None, C.byref(self.buffer)), 'Buffer creation')
            requirements = MemoryRequirements()
            self.get_requirements(device, self.buffer, C.byref(requirements))
            properties = MemoryProperties()
            self.get_memory_properties(physical, C.byref(properties))
            if properties.memoryTypeCount > 32:
                raise RuntimeError('Vulkan reported too many memory types.')
            memory_index = select_memory_type([item.propertyFlags for item in properties.memoryTypes[:properties.memoryTypeCount]],
                                              requirements.memoryTypeBits, 0x2 | 0x4)  # HOST_VISIBLE | HOST_COHERENT
            allocation = MemoryAllocateInfo(5, None, requirements.size, memory_index)
            _check(self.allocate_memory(device, C.byref(allocation), None, C.byref(self.memory)), 'Memory allocation')
            _check(self.bind_memory(device, self.buffer, self.memory, 0), 'Buffer memory binding')
        except Exception:
            self.close()
            raise

    def record_fill(self, command, pattern):
        self.fill(command, self.buffer, 0, self.size, pattern)
        self.record_host_barrier(command)

    def record_host_barrier(self, command):
        barrier = BufferMemoryBarrier(44, None, 0x1000, 0x2000, 0xffffffff, 0xffffffff,
                                      self.buffer.value, 0, self.size)  # TRANSFER_WRITE -> HOST_READ
        self.barrier(command, 0x1000, 0x4000, 0, 0, None, 1, C.byref(barrier), 0, None)

    def read(self):
        pointer = P()
        _check(self.map_memory(self.device, self.memory, 0, self.size, 0, C.byref(pointer)), 'Memory mapping')
        self.mapped = True
        try:
            return C.string_at(pointer, self.size)
        finally:
            self.unmap_memory(self.device, self.memory)
            self.mapped = False

    def close(self):
        if self.mapped:
            self.unmap_memory(self.device, self.memory)
            self.mapped = False
        if self.buffer.value:
            self.destroy_buffer(self.device, self.buffer, None)
            self.buffer = H()
        if self.memory.value:
            self.free_memory(self.device, self.memory, None)
            self.memory = H()


class Extent3D(C.Structure):
    _fields_ = [('width', U), ('height', U), ('depth', U)]


class Offset3D(C.Structure):
    _fields_ = [('x', C.c_int32), ('y', C.c_int32), ('z', C.c_int32)]


class ImageCreateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U), ('imageType', U), ('format', U),
                ('extent', Extent3D), ('mipLevels', U), ('arrayLayers', U), ('samples', U),
                ('tiling', U), ('usage', U), ('sharingMode', U), ('queueFamilyIndexCount', U),
                ('pQueueFamilyIndices', C.POINTER(U)), ('initialLayout', U)]


class ImageSubresourceRange(C.Structure):
    _fields_ = [('aspectMask', U), ('baseMipLevel', U), ('levelCount', U),
                ('baseArrayLayer', U), ('layerCount', U)]


class ImageMemoryBarrier(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('srcAccessMask', U), ('dstAccessMask', U),
                ('oldLayout', U), ('newLayout', U), ('srcQueueFamilyIndex', U),
                ('dstQueueFamilyIndex', U), ('image', H), ('subresourceRange', ImageSubresourceRange)]


class ImageSubresourceLayers(C.Structure):
    _fields_ = [('aspectMask', U), ('mipLevel', U), ('baseArrayLayer', U), ('layerCount', U)]


class BufferImageCopy(C.Structure):
    _fields_ = [('bufferOffset', H), ('bufferRowLength', U), ('bufferImageHeight', U),
                ('imageSubresource', ImageSubresourceLayers), ('imageOffset', Offset3D), ('imageExtent', Extent3D)]


class ClearColorValue(C.Union):
    _fields_ = [('float32', C.c_float * 4), ('int32', C.c_int32 * 4), ('uint32', U * 4)]


class VulkanTestImage:
    """A tiny self-test image, cleared and copied to a staging buffer."""
    def __init__(self, lib, physical, device):
        self.device, self.image, self.memory = device, H(), H()
        self.create = _bind(lib, 'vkCreateImage', [P, C.POINTER(ImageCreateInfo), P, C.POINTER(H)])
        self.destroy = _bind(lib, 'vkDestroyImage', [P, H, P], None)
        self.requirements = _bind(lib, 'vkGetImageMemoryRequirements', [P, H, C.POINTER(MemoryRequirements)], None)
        self.mem_props = _bind(lib, 'vkGetPhysicalDeviceMemoryProperties', [P, C.POINTER(MemoryProperties)], None)
        self.allocate = _bind(lib, 'vkAllocateMemory', [P, C.POINTER(MemoryAllocateInfo), P, C.POINTER(H)])
        self.free = _bind(lib, 'vkFreeMemory', [P, H, P], None)
        self.bind = _bind(lib, 'vkBindImageMemory', [P, H, H, H])
        self.pipeline = _bind(lib, 'vkCmdPipelineBarrier', [P, U, U, U, U, P, U, P, U,
                                                            C.POINTER(ImageMemoryBarrier)], None)
        self.clear = _bind(lib, 'vkCmdClearColorImage', [P, H, U, C.POINTER(ClearColorValue), U,
                                                          C.POINTER(ImageSubresourceRange)], None)
        self.copy = _bind(lib, 'vkCmdCopyImageToBuffer', [P, H, U, H, U, C.POINTER(BufferImageCopy)], None)
        try:
            info = ImageCreateInfo(14, None, 0, 1, 37, Extent3D(4, 4, 1), 1, 1, 1, 0,
                                   0x1 | 0x2, 0, 0, None, 0)  # RGBA8, transfer src/dst
            _check(self.create(device, C.byref(info), None, C.byref(self.image)), 'Image creation')
            req = MemoryRequirements()
            self.requirements(device, self.image, C.byref(req))
            props = MemoryProperties()
            self.mem_props(physical, C.byref(props))
            if props.memoryTypeCount > 32:
                raise RuntimeError('Vulkan reported too many memory types.')
            index = select_memory_type([x.propertyFlags for x in props.memoryTypes[:props.memoryTypeCount]],
                                       req.memoryTypeBits, 0)
            allocation = MemoryAllocateInfo(5, None, req.size, index)
            _check(self.allocate(device, C.byref(allocation), None, C.byref(self.memory)), 'Image memory allocation')
            _check(self.bind(device, self.image, self.memory, 0), 'Image memory binding')
        except Exception:
            self.close()
            raise

    def record_copy(self, command, destination):
        span = ImageSubresourceRange(1, 0, 1, 0, 1)
        barrier = ImageMemoryBarrier(45, None, 0, 0x1000, 0, 7, 0xffffffff, 0xffffffff,
                                     self.image.value, span)  # undefined -> transfer dst
        self.pipeline(command, 0x1, 0x1000, 0, 0, None, 0, None, 1, C.byref(barrier))
        color = ClearColorValue()
        color.float32[:] = (1.0, 0.0, 0.0, 1.0)
        self.clear(command, self.image, 7, C.byref(color), 1, C.byref(span))
        barrier = ImageMemoryBarrier(45, None, 0x1000, 0x800, 7, 6, 0xffffffff, 0xffffffff,
                                     self.image.value, span)  # transfer dst -> src
        self.pipeline(command, 0x1000, 0x1000, 0, 0, None, 0, None, 1, C.byref(barrier))
        region = BufferImageCopy(0, 0, 0, ImageSubresourceLayers(1, 0, 0, 1),
                                 Offset3D(0, 0, 0), Extent3D(4, 4, 1))
        self.copy(command, self.image, 6, destination.buffer, 1, C.byref(region))
        destination.record_host_barrier(command)

    def close(self):
        if self.image.value:
            self.destroy(self.device, self.image, None)
            self.image = H()
        if self.memory.value:
            self.free(self.device, self.memory, None)
            self.memory = H()
