"""One-frame Vulkan swapchain trial. This is not a libretro backend."""
import ctypes as C
from .vulkan_queue import (DeviceQueueCreateInfo, DeviceCreateInfo, CommandPoolCreateInfo,
                           CommandBufferAllocateInfo, CommandBufferBeginInfo, SubmitInfo)
from .vulkan_transfer import (ImageMemoryBarrier, ImageSubresourceRange, ClearColorValue,
                              ImageSubresourceLayers, Offset3D, VulkanTestImage,
                              BufferImageCopy, Extent3D, TransferBuffer)

P = C.c_void_p
U = C.c_uint32
H = C.c_uint64


class Extent2D(C.Structure):
    _fields_ = [('width', U), ('height', U)]


class SurfaceCapabilities(C.Structure):
    _fields_ = [('minImageCount', U), ('maxImageCount', U), ('currentExtent', Extent2D),
                ('minImageExtent', Extent2D), ('maxImageExtent', Extent2D), ('maxImageArrayLayers', U),
                ('supportedTransforms', U), ('currentTransform', U), ('supportedCompositeAlpha', U),
                ('supportedUsageFlags', U)]


class SurfaceFormat(C.Structure):
    _fields_ = [('format', U), ('colorSpace', U)]


class FormatProperties(C.Structure):
    _fields_ = [('linearTilingFeatures', U), ('optimalTilingFeatures', U), ('bufferFeatures', U)]


class SwapchainCreateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U), ('surface', H), ('minImageCount', U),
                ('imageFormat', U), ('imageColorSpace', U), ('imageExtent', Extent2D),
                ('imageArrayLayers', U), ('imageUsage', U), ('imageSharingMode', U),
                ('queueFamilyIndexCount', U), ('pQueueFamilyIndices', C.POINTER(U)),
                ('preTransform', U), ('compositeAlpha', U), ('presentMode', U), ('clipped', U),
                ('oldSwapchain', H)]


class SemaphoreCreateInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('flags', U)]


class PresentInfo(C.Structure):
    _fields_ = [('sType', U), ('pNext', P), ('waitSemaphoreCount', U), ('pWaitSemaphores', C.POINTER(H)),
                ('swapchainCount', U), ('pSwapchains', C.POINTER(H)), ('pImageIndices', C.POINTER(U)),
                ('pResults', C.POINTER(C.c_int32))]


class ImageBlit(C.Structure):
    _fields_ = [('srcSubresource', ImageSubresourceLayers), ('srcOffsets', Offset3D * 2),
                ('dstSubresource', ImageSubresourceLayers), ('dstOffsets', Offset3D * 2)]


def _bind(lib, name, args, result=C.c_int32):
    f = getattr(lib, name)
    f.argtypes, f.restype = args, result
    return f


def _check(code, operation):
    if code != 0:
        raise RuntimeError(f'{operation} failed (Vulkan result {code}).')


def choose_extent(capabilities, width=64, height=64):
    if capabilities.currentExtent.width != 0xffffffff:
        return capabilities.currentExtent
    return Extent2D(max(capabilities.minImageExtent.width, min(width, capabilities.maxImageExtent.width)),
                    max(capabilities.minImageExtent.height, min(height, capabilities.maxImageExtent.height)))


def present_test(lib, physical, surface, family, hold_seconds=0, width=64, height=64):
    """Blit a separate synthetic source image to a presentable image.

    A successful queue-present return does not verify visible pixels. All
    resources are owned here and destroyed before the surface or instance.
    """
    caps_fn = _bind(lib, 'vkGetPhysicalDeviceSurfaceCapabilitiesKHR', [P, H, C.POINTER(SurfaceCapabilities)])
    formats_fn = _bind(lib, 'vkGetPhysicalDeviceSurfaceFormatsKHR', [P, H, C.POINTER(U), C.POINTER(SurfaceFormat)])
    format_properties = _bind(lib, 'vkGetPhysicalDeviceFormatProperties', [P, U, C.POINTER(FormatProperties)], None)
    create_device = _bind(lib, 'vkCreateDevice', [P, C.POINTER(DeviceCreateInfo), P, C.POINTER(P)])
    destroy_device = _bind(lib, 'vkDestroyDevice', [P, P], None)
    get_queue = _bind(lib, 'vkGetDeviceQueue', [P, U, U, C.POINTER(P)], None)
    create_swapchain = _bind(lib, 'vkCreateSwapchainKHR', [P, C.POINTER(SwapchainCreateInfo), P, C.POINTER(H)])
    destroy_swapchain = _bind(lib, 'vkDestroySwapchainKHR', [P, H, P], None)
    get_images = _bind(lib, 'vkGetSwapchainImagesKHR', [P, H, C.POINTER(U), C.POINTER(H)])
    create_semaphore = _bind(lib, 'vkCreateSemaphore', [P, C.POINTER(SemaphoreCreateInfo), P, C.POINTER(H)])
    destroy_semaphore = _bind(lib, 'vkDestroySemaphore', [P, H, P], None)
    acquire = _bind(lib, 'vkAcquireNextImageKHR', [P, H, H, H, H, C.POINTER(U)])
    create_pool = _bind(lib, 'vkCreateCommandPool', [P, C.POINTER(CommandPoolCreateInfo), P, C.POINTER(H)])
    destroy_pool = _bind(lib, 'vkDestroyCommandPool', [P, H, P], None)
    allocate = _bind(lib, 'vkAllocateCommandBuffers', [P, C.POINTER(CommandBufferAllocateInfo), C.POINTER(P)])
    begin = _bind(lib, 'vkBeginCommandBuffer', [P, C.POINTER(CommandBufferBeginInfo)])
    end = _bind(lib, 'vkEndCommandBuffer', [P])
    barrier = _bind(lib, 'vkCmdPipelineBarrier', [P, U, U, U, U, P, U, P, U, C.POINTER(ImageMemoryBarrier)], None)
    clear = _bind(lib, 'vkCmdClearColorImage', [P, H, U, C.POINTER(ClearColorValue), U, C.POINTER(ImageSubresourceRange)], None)
    blit = _bind(lib, 'vkCmdBlitImage', [P, H, U, H, U, U, C.POINTER(ImageBlit), U], None)
    copy_to_buffer = _bind(lib, 'vkCmdCopyImageToBuffer', [P, H, U, H, U, C.POINTER(BufferImageCopy)], None)
    submit = _bind(lib, 'vkQueueSubmit', [P, U, C.POINTER(SubmitInfo), H])
    present = _bind(lib, 'vkQueuePresentKHR', [P, C.POINTER(PresentInfo)])
    wait = _bind(lib, 'vkDeviceWaitIdle', [P])
    caps = SurfaceCapabilities()
    _check(caps_fn(physical, surface, C.byref(caps)), 'Surface capabilities query')
    if not (caps.supportedUsageFlags & 2) or not caps.supportedCompositeAlpha:
        raise RuntimeError('Surface does not support transfer-destination swapchain images.')
    count = U()
    _check(formats_fn(physical, surface, C.byref(count), None), 'Surface format query')
    if not 0 < count.value <= 256:
        raise RuntimeError('Surface reported no formats or too many formats.')
    formats = (SurfaceFormat * count.value)()
    _check(formats_fn(physical, surface, C.byref(count), formats), 'Surface format query')
    # Restrict the clear operation to common normalized color formats.
    fmt = next((item for item in formats[:count.value] if item.format in (0, 37, 43, 44, 50)), None)
    if fmt is None:
        raise RuntimeError('Surface has no supported normalized color format for the test.')
    if fmt.format == 0:  # VK_FORMAT_UNDEFINED means the application chooses.
        fmt = SurfaceFormat(44, fmt.colorSpace)
    src_props, dst_props = FormatProperties(), FormatProperties()
    format_properties(physical, 37, C.byref(src_props))
    format_properties(physical, fmt.format, C.byref(dst_props))
    if not (src_props.optimalTilingFeatures & 0x400 and dst_props.optimalTilingFeatures & 0x800):
        raise RuntimeError('Vulkan image formats do not support the required blit operation.')
    extent = choose_extent(caps, width, height)
    if not extent.width or not extent.height:
        raise RuntimeError('Surface has zero size.')
    image_count = caps.minImageCount + 1
    if caps.maxImageCount:
        image_count = min(image_count, caps.maxImageCount)
    priority = C.c_float(1.0)
    qi = DeviceQueueCreateInfo(2, None, 0, family, 1, C.pointer(priority))
    ext = (C.c_char_p * 1)(b'VK_KHR_swapchain')
    di = DeviceCreateInfo(3, None, 0, 1, C.pointer(qi), 0, None, 1, C.cast(ext, P), None)
    device = P()
    _check(create_device(physical, C.byref(di), None, C.byref(device)), 'Logical device creation')
    swapchain, pool, available, rendered = H(), H(), H(), H()
    source = readback = None
    try:
        queue = P()
        get_queue(device, family, 0, C.byref(queue))
        if not queue:
            raise RuntimeError('Vulkan returned a null queue.')
        alpha = caps.supportedCompositeAlpha & -caps.supportedCompositeAlpha
        can_readback = bool(caps.supportedUsageFlags & 1) and extent.width >= 4 and extent.height >= 4
        ci = SwapchainCreateInfo(1000001000, None, 0, surface, image_count, fmt.format, fmt.colorSpace,
                                 extent, 1, 3 if can_readback else 2, 0, 0, None, caps.currentTransform, alpha, 2, 1, 0)
        _check(create_swapchain(device, C.byref(ci), None, C.byref(swapchain)), 'Swapchain creation')
        count = U()
        _check(get_images(device, swapchain, C.byref(count), None), 'Swapchain image query')
        if not 0 < count.value <= 64:
            raise RuntimeError('Invalid number of swapchain images.')
        images = (H * count.value)()
        _check(get_images(device, swapchain, C.byref(count), images), 'Swapchain image query')
        si = SemaphoreCreateInfo(9, None, 0)
        _check(create_semaphore(device, C.byref(si), None, C.byref(available)), 'Acquire semaphore creation')
        _check(create_semaphore(device, C.byref(si), None, C.byref(rendered)), 'Render semaphore creation')
        index = U()
        result = acquire(device, swapchain, 2_000_000_000, available, 0, C.byref(index))
        if result not in (0, 1000001003):  # VK_SUBOPTIMAL_KHR still yields an image
            _check(result, 'Swapchain image acquisition')
        pi = CommandPoolCreateInfo(39, None, 0, family)
        _check(create_pool(device, C.byref(pi), None, C.byref(pool)), 'Command pool creation')
        ai = CommandBufferAllocateInfo(40, None, pool.value, 0, 1)
        command = P()
        _check(allocate(device, C.byref(ai), C.byref(command)), 'Command buffer allocation')
        bi = CommandBufferBeginInfo(42, None, 1, None)
        source = VulkanTestImage(lib, physical, device)
        if can_readback:
            readback = TransferBuffer(lib, physical, device)
        _check(begin(command, C.byref(bi)), 'Command buffer begin')
        rng = ImageSubresourceRange(1, 0, 1, 0, 1)
        # Simulate a core-owned image, then transfer it to the window image.
        change = ImageMemoryBarrier(45, None, 0, 0x1000, 0, 7, 0xffffffff, 0xffffffff, source.image.value, rng)
        barrier(command, 0x1000, 0x1000, 0, 0, None, 0, None, 1, C.byref(change))
        color = ClearColorValue()
        color.float32[:] = (0.8, 0.02, 0.04, 1.0)
        clear(command, source.image.value, 7, C.byref(color), 1, C.byref(rng))
        change = ImageMemoryBarrier(45, None, 0x1000, 0x800, 7, 6, 0xffffffff, 0xffffffff, source.image.value, rng)
        barrier(command, 0x1000, 0x1000, 0, 0, None, 0, None, 1, C.byref(change))
        change = ImageMemoryBarrier(45, None, 0, 0x1000, 0, 7, 0xffffffff, 0xffffffff, images[index.value], rng)
        barrier(command, 0x1000, 0x1000, 0, 0, None, 0, None, 1, C.byref(change))
        layers = ImageSubresourceLayers(1, 0, 0, 1)
        region = ImageBlit(layers, (Offset3D * 2)(Offset3D(0, 0, 0), Offset3D(4, 4, 1)),
                           layers, (Offset3D * 2)(Offset3D(0, 0, 0), Offset3D(extent.width, extent.height, 1)))
        blit(command, source.image.value, 6, images[index.value], 7, 1, C.byref(region), 0)
        old_layout = 7
        if readback is not None:
            change = ImageMemoryBarrier(45, None, 0x1000, 0x800, 7, 6, 0xffffffff, 0xffffffff, images[index.value], rng)
            barrier(command, 0x1000, 0x1000, 0, 0, None, 0, None, 1, C.byref(change))
            copy = BufferImageCopy(0, 0, 0, layers, Offset3D(0, 0, 0), Extent3D(4, 4, 1))
            copy_to_buffer(command, images[index.value], 6, readback.buffer, 1, C.byref(copy))
            readback.record_host_barrier(command)
            old_layout = 6
        change = ImageMemoryBarrier(45, None, 0x800 if readback is not None else 0x1000, 0,
                                    old_layout, 1000001002, 0xffffffff, 0xffffffff, images[index.value], rng)
        barrier(command, 0x1000, 0x2000, 0, 0, None, 0, None, 1, C.byref(change))
        _check(end(command), 'Command buffer end')
        stage = U(0x1000)
        submit_info = SubmitInfo(4, None, 1, C.cast(C.pointer(available), P), C.cast(C.pointer(stage), P),
                                 1, C.pointer(command), 1, C.cast(C.pointer(rendered), P))
        _check(submit(queue, 1, C.byref(submit_info), 0), 'Queue submission')
        present_info = PresentInfo(1000001001, None, 1, C.pointer(rendered), 1, C.pointer(swapchain), C.pointer(index), None)
        result = present(queue, C.byref(present_info))
        if result not in (0, 1000001003):
            _check(result, 'Queue presentation')
        _check(wait(device), 'Device idle')
        pixels_verified = False
        if readback is not None:
            pixels = readback.read()
            red_index = 0 if fmt.format in (37, 43) else 2
            blue_index = 2 if red_index == 0 else 0
            pixels_verified = all(pixels[i + red_index] > pixels[i + 1] + 20 and
                                  pixels[i + red_index] > pixels[i + blue_index] + 20 and
                                  pixels[i + 3] > 240 for i in range(0, len(pixels), 4))
            if not pixels_verified:
                raise RuntimeError('Swapchain readback did not match the synthetic red source image.')
        if hold_seconds:
            import time
            time.sleep(min(max(hold_seconds, 0), 5))
        return {'width': extent.width, 'height': extent.height, 'format': fmt.format,
                'suboptimal': result == 1000001003, 'source_image_blitted': True,
                'swapchain_pixels_verified': pixels_verified}
    finally:
        wait(device)
        if pool.value:
            destroy_pool(device, pool, None)
        if rendered.value:
            destroy_semaphore(device, rendered, None)
        if available.value:
            destroy_semaphore(device, available, None)
        if source is not None:
            source.close()
        if readback is not None:
            readback.close()
        if swapchain.value:
            destroy_swapchain(device, swapchain, None)
        destroy_device(device, None)
