"""Experimental single-queue libretro Vulkan image bridge.

This intentionally supports a narrow subset and must be used in an isolated
worker. Unsupported synchronization modes fail closed, never silently ignored.
"""
import ctypes as C
import ctypes.util
import sys
import threading
from .vulkan_probe import ApplicationInfo, InstanceCreateInfo, QueueFamilyProperties
from .vulkan_queue import (DeviceQueueCreateInfo, DeviceCreateInfo, CommandPoolCreateInfo,
                           CommandBufferAllocateInfo, CommandBufferBeginInfo, SubmitInfo)
from .vulkan_transfer import (TransferBuffer, ImageMemoryBarrier, ImageSubresourceRange,
                              ImageSubresourceLayers, BufferImageCopy, Offset3D, Extent3D)

P=C.c_void_p
U=C.c_uint32
H=C.c_uint64

class ComponentMapping(C.Structure):
    _fields_=[('r',U),('g',U),('b',U),('a',U)]

class ViewCreateInfo(C.Structure):
    _fields_=[('sType',U),('pNext',P),('flags',U),('image',H),('viewType',U),('format',U),
              ('components',ComponentMapping),('subresourceRange',ImageSubresourceRange)]

class CoreImage(C.Structure):
    _fields_=[('image_view',H),('image_layout',U),('create_info',ViewCreateInfo)]

SET_IMAGE=C.CFUNCTYPE(None,P,C.POINTER(CoreImage),U,C.POINTER(H),U)
GET_INDEX=C.CFUNCTYPE(U,P)
COMMANDS=C.CFUNCTYPE(None,P,U,C.POINTER(P))
VOID=C.CFUNCTYPE(None,P)
SIGNAL=C.CFUNCTYPE(None,P,H)

class Negotiation(C.Structure):
    _fields_=[('interface_type',U),('interface_version',U),('get_application_info',P),
              ('create_device',P),('destroy_device',P),('create_instance',P),('create_device2',P)]

class NegotiationV1(C.Structure):
    _fields_=Negotiation._fields_[:5]

class NegotiatedContext(C.Structure):
    _fields_=[('gpu',P),('device',P),('queue',P),('queue_family_index',U),
              ('presentation_queue',P),('presentation_queue_family_index',U)]

CREATE_DEVICE=C.CFUNCTYPE(C.c_bool,C.POINTER(NegotiatedContext),P,P,H,P,
                          C.POINTER(C.c_char_p),U,C.POINTER(C.c_char_p),U,P)

class VulkanInterface(C.Structure):
    _fields_=[('interface_type',U),('interface_version',U),('handle',P),('instance',P),('gpu',P),
              ('device',P),('get_device_proc_addr',P),('get_instance_proc_addr',P),('queue',P),
              ('queue_index',U),('set_image',SET_IMAGE),('get_sync_index',GET_INDEX),
              ('get_sync_index_mask',GET_INDEX),('set_command_buffers',COMMANDS),
              ('wait_sync_index',VOID),('lock_queue',VOID),('unlock_queue',VOID),('set_signal_semaphore',SIGNAL)]


def bind(lib,name,args,result=C.c_int32):
    f=getattr(lib,name); f.argtypes=args; f.restype=result; return f


def check(result,operation):
    if result != 0: raise RuntimeError(f'{operation} failed (Vulkan result {result}).')


class VulkanCoreContext:
    def __init__(self, negotiation=None):
        name=ctypes.util.find_library('vulkan') or ('vulkan-1.dll' if sys.platform=='win32' else None)
        if not name or C.sizeof(P)!=8: raise RuntimeError('64-bit Vulkan loader is required.')
        self.lib=C.CDLL(name); self.instance=P(); self.device=P(); self.queue=P(); self.pool=H()
        self.buffer=None; self.pending=None; self.error=None; self.lock=threading.RLock()
        self.negotiation=negotiation; self.negotiated=False
        l=self.lib
        self.create_instance=bind(l,'vkCreateInstance',[C.POINTER(InstanceCreateInfo),P,C.POINTER(P)])
        self.destroy_instance=bind(l,'vkDestroyInstance',[P,P],None)
        self.enum=bind(l,'vkEnumeratePhysicalDevices',[P,C.POINTER(U),C.POINTER(P)])
        self.families=bind(l,'vkGetPhysicalDeviceQueueFamilyProperties',[P,C.POINTER(U),C.POINTER(QueueFamilyProperties)],None)
        self.properties=bind(l,'vkGetPhysicalDeviceProperties',[P,P],None)
        self.create_device=bind(l,'vkCreateDevice',[P,C.POINTER(DeviceCreateInfo),P,C.POINTER(P)])
        self.destroy_device=bind(l,'vkDestroyDevice',[P,P],None)
        self.get_queue=bind(l,'vkGetDeviceQueue',[P,U,U,C.POINTER(P)],None)
        self.wait=bind(l,'vkQueueWaitIdle',[P])
        self.create_pool=bind(l,'vkCreateCommandPool',[P,C.POINTER(CommandPoolCreateInfo),P,C.POINTER(H)])
        self.destroy_pool=bind(l,'vkDestroyCommandPool',[P,H,P],None)
        self.reset_pool=bind(l,'vkResetCommandPool',[P,H,U])
        self.allocate=bind(l,'vkAllocateCommandBuffers',[P,C.POINTER(CommandBufferAllocateInfo),C.POINTER(P)])
        self.begin=bind(l,'vkBeginCommandBuffer',[P,C.POINTER(CommandBufferBeginInfo)])
        self.end=bind(l,'vkEndCommandBuffer',[P])
        self.submit=bind(l,'vkQueueSubmit',[P,U,C.POINTER(SubmitInfo),H])
        self.barrier=bind(l,'vkCmdPipelineBarrier',[P,U,U,U,U,P,U,P,U,C.POINTER(ImageMemoryBarrier)],None)
        self.copy=bind(l,'vkCmdCopyImageToBuffer',[P,H,U,H,U,C.POINTER(BufferImageCopy)],None)
        try:
            from .vulkan_probe import ExtensionProperties
            enum_ext=bind(l,'vkEnumerateInstanceExtensionProperties',[C.c_char_p,C.POINTER(U),C.POINTER(ExtensionProperties)])
            n=U(); check(enum_ext(None,C.byref(n),None),'Instance extension query')
            if n.value>4096: raise RuntimeError('Too many Vulkan instance extensions.')
            props=(ExtensionProperties*n.value)()
            if n.value: check(enum_ext(None,C.byref(n),props),'Instance extension query')
            available={x.extensionName for x in props[:n.value]}
            wanted=(b'VK_KHR_surface',b'VK_KHR_xlib_surface',b'VK_KHR_xcb_surface',b'VK_KHR_wayland_surface',b'VK_KHR_win32_surface')
            selected=[x for x in wanted if x in available]
            names=(C.c_char_p*len(selected))(*selected)
            api=(1<<22)|(3<<12) if negotiation else (1<<22)|(1<<12)
            app=ApplicationInfo(0,None,b'Savepoint experimental core bridge',0,b'Savepoint',0,api)
            ci=InstanceCreateInfo(1,None,0,C.pointer(app),0,None,len(selected),C.cast(names,P) if selected else None)
            check(self.create_instance(C.byref(ci),None,C.byref(self.instance)),'Instance creation')
            count=U(); check(self.enum(self.instance,C.byref(count),None),'Device enumeration')
            if not 0<count.value<=64: raise RuntimeError('No Vulkan device available.')
            devs=(P*count.value)(); check(self.enum(self.instance,C.byref(count),devs),'Device enumeration')
            candidates=[]
            for gpu in devs[:count.value]:
                raw=(C.c_uint64*256)(); self.properties(gpu,C.byref(raw)); header=C.cast(raw,C.POINTER(U))
                if (header[0]&0x1fffffff)<((1<<22)|(1<<12)): continue
                n=U(); self.families(gpu,C.byref(n),None)
                if not 0<n.value<=256: continue
                q=(QueueFamilyProperties*n.value)(); self.families(gpu,C.byref(n),q)
                for i,f in enumerate(q[:n.value]):
                    if f.queueCount and f.queueFlags&3==3:
                        candidates.append((header[4]==4,gpu,i)); break
            if not candidates: raise RuntimeError('No Vulkan 1.1 graphics/compute queue.')
            _,self.gpu,self.family=min(candidates,key=lambda x:x[0])
            if negotiation and negotiation.create_device:
                context=NegotiatedContext()
                features=(U*64)()  # A zero-initialized VkPhysicalDeviceFeatures.
                create=CREATE_DEVICE(negotiation.create_device)
                ok=create(C.byref(context),self.instance,self.gpu,0,C.cast(l.vkGetInstanceProcAddr,P),
                          None,0,None,0,C.cast(features,P))
                if not ok: raise RuntimeError('Core declined Vulkan device negotiation.')
                self.negotiated=True
                self.gpu,self.device,self.queue,self.family=context.gpu,P(context.device),P(context.queue),context.queue_family_index
                if not self.gpu or not self.device or not self.queue:
                    raise RuntimeError('Core returned an incomplete Vulkan device.')
            else:
                priority=C.c_float(1); qi=DeviceQueueCreateInfo(2,None,0,self.family,1,C.pointer(priority))
                di=DeviceCreateInfo(3,None,0,1,C.pointer(qi),0,None,0,None,None)
                check(self.create_device(self.gpu,C.byref(di),None,C.byref(self.device)),'Device creation')
                self.get_queue(self.device,self.family,0,C.byref(self.queue))
            if not self.queue: raise RuntimeError('Vulkan queue unavailable.')
            pi=CommandPoolCreateInfo(39,None,0,self.family)
            check(self.create_pool(self.device,C.byref(pi),None,C.byref(self.pool)),'Command pool creation')
            ai=CommandBufferAllocateInfo(40,None,self.pool.value,0,1); self.command=P()
            check(self.allocate(self.device,C.byref(ai),C.byref(self.command)),'Command allocation')
            self.callbacks=(SET_IMAGE(self._set_image),GET_INDEX(lambda _:0),GET_INDEX(lambda _:1),
                            COMMANDS(self._commands),VOID(self._wait),VOID(self._lock),VOID(self._unlock),SIGNAL(self._signal))
            self.interface=VulkanInterface(0,5,None,self.instance,self.gpu,self.device,
                C.cast(l.vkGetDeviceProcAddr,P),C.cast(l.vkGetInstanceProcAddr,P),self.queue,self.family,*self.callbacks)
        except Exception:
            self.close(); raise

    def _set_image(self,handle,image,count,semaphores,family):
        if not image: self.error='Core provided a null Vulkan image.'; return
        if count or family not in (self.family,0xffffffff):
            self.error='Unsupported Vulkan semaphore or queue ownership transfer.'; return
        self.pending=CoreImage.from_buffer_copy(image.contents)

    def _commands(self,handle,count,commands):
        if count: self.error='Deferred core Vulkan command buffers are not supported.'

    def _signal(self,handle,semaphore):
        if semaphore: self.error='Core Vulkan signal semaphores are not supported.'

    def _wait(self,handle):
        try:
            with self.lock: check(self.wait(self.queue),'Queue wait')
        except Exception as e: self.error=str(e)

    def _lock(self,handle): self.lock.acquire()
    def _unlock(self,handle): self.lock.release()

    def read_frame(self,width,height):
        if self.error: raise RuntimeError(self.error)
        if not self.pending: raise RuntimeError('Core did not supply a Vulkan image.')
        image=self.pending; self.pending=None
        if image.create_info.format not in (37,44) or image.image_layout not in (1,5):
            raise RuntimeError('Unsupported core Vulkan image format or layout.')
        if not 0<width<=4096 or not 0<height<=4096: raise RuntimeError('Unsupported Vulkan frame size.')
        size=width*height*4
        with self.lock:
            check(self.wait(self.queue),'Core frame completion')
            if self.buffer is None or self.buffer.size!=size:
                if self.buffer: self.buffer.close()
                self.buffer=TransferBuffer(self.lib,self.gpu,self.device,size)
            check(self.reset_pool(self.device,self.pool,0),'Command pool reset')
            bi=CommandBufferBeginInfo(42,None,1,None); check(self.begin(self.command,C.byref(bi)),'Command begin')
            sub=image.create_info.subresourceRange
            old=image.image_layout; copy_layout=1 if old==1 else 6
            b=ImageMemoryBarrier(45,None,0x10000,0x800,old,copy_layout,0xffffffff,0xffffffff,image.create_info.image,sub)
            self.barrier(self.command,0x10000,0x1000,0,0,None,0,None,1,C.byref(b))
            layers=ImageSubresourceLayers(1,sub.baseMipLevel,sub.baseArrayLayer,1)
            region=BufferImageCopy(0,0,0,layers,Offset3D(0,0,0),Extent3D(width,height,1))
            self.copy(self.command,image.create_info.image,copy_layout,self.buffer.buffer,1,C.byref(region))
            self.buffer.record_host_barrier(self.command)
            b=ImageMemoryBarrier(45,None,0x800,0x10000,copy_layout,old,0xffffffff,0xffffffff,image.create_info.image,sub)
            self.barrier(self.command,0x1000,0x10000,0,0,None,0,None,1,C.byref(b))
            check(self.end(self.command),'Command end')
            si=SubmitInfo(4,None,0,None,None,1,C.pointer(self.command),0,None)
            check(self.submit(self.queue,1,C.byref(si),0),'Readback submission')
            check(self.wait(self.queue),'Readback completion')
            data=self.buffer.read()
        if image.create_info.format==37:
            data=bytearray(data)
            red=data[0::4]
            data[0::4]=data[2::4]
            data[2::4]=red
            data=bytes(data)
        return data

    def close(self):
        if self.queue:
            self.wait(self.queue)
        if self.buffer: self.buffer.close(); self.buffer=None
        if self.pool.value and self.device: self.destroy_pool(self.device,self.pool,None); self.pool=H()
        if self.negotiated and self.negotiation and self.negotiation.destroy_device:
            C.CFUNCTYPE(None)(self.negotiation.destroy_device)(); self.negotiated=False
        if self.device: self.destroy_device(self.device,None); self.device=P()
        if self.instance: self.destroy_instance(self.instance,None); self.instance=P()
