"""Experimental libretro desktop OpenGL context and framebuffer support."""
import ctypes as C
from .display_geometry import fitted_rect

P = C.c_void_p
U = C.c_uint
I = C.c_int


def _safe_framebuffer_size(width, height, max_width, max_height):
    reported_width, reported_height = max(width, max_width), max(height, max_height)
    if (reported_width > 8192 or reported_height > 8192
            or reported_width * reported_height > 16_777_216):
        return width, height
    return reported_width, reported_height


class OpenGLHost:
    """Own an SDL GL context and a libretro framebuffer for one core process."""
    def __init__(self, sdl, request, width, height, max_width, max_height, scale, image_filter):
        self.s = sdl
        self.request = request
        self.image_filter = image_filter
        self.window = self.context = None
        self.fbo = U(0)
        self.texture = U(0)
        self.depth_buffer = U(0)
        reported_width, reported_height = max(width, max_width), max(height, max_height)
        self.width, self.height = _safe_framebuffer_size(width, height, max_width, max_height)
        if (self.width, self.height) != (reported_width, reported_height):
            print(
                f'OpenGL core reported oversized maximum framebuffer '
                f'{reported_width}x{reported_height}; starting at {width}x{height}.',
                flush=True,
            )
        self.ready = False
        if self.width > 8192 or self.height > 8192 or self.width * self.height > 16_777_216:
            raise RuntimeError('Core requested an OpenGL framebuffer too large for the experimental host.')
        try:
            # SDL GL profile / context version constants from SDL_video.h.
            is_core = request.context_type == 3
            major = max(3, request.version_major) if is_core else 3
            minor = request.version_minor if is_core and request.version_major >= 3 else 3
            for attribute, value in ((17, major), (18, minor), (21, 1 if is_core else 2)):
                if self.s.SDL_GL_SetAttribute(attribute, value) != 0:
                    raise RuntimeError('Could not configure OpenGL: ' + self.error())
            self.window = self.s.SDL_CreateWindow(b'Savepoint - Game', 0x2FFF0000, 0x2FFF0000,
                                                  min(width * scale, 4096), min(height * scale, 4096), 0x26)
            if not self.window:
                raise RuntimeError('OpenGL window creation failed: ' + self.error())
            self.context = self.s.SDL_GL_CreateContext(self.window)
            if not self.context:
                raise RuntimeError('OpenGL context creation failed: ' + self.error())
            if self.s.SDL_GL_MakeCurrent(self.window, self.context) != 0:
                raise RuntimeError('Could not activate OpenGL context: ' + self.error())
            self._load_gl()
            self._create_framebuffer()
            self.ready = True
            print(f'OpenGL core context: {major}.{minor}; framebuffer {self.width}x{self.height}', flush=True)
            renderer = self.get_string(0x1F01)
            version = self.get_string(0x1F02)
            if renderer and version:
                print('OpenGL driver:', renderer.decode(errors='replace'), version.decode(errors='replace'), flush=True)
        except Exception:
            self.close(notify_core=False)
            raise

    def start(self):
        if self.request.context_reset:
            C.CFUNCTYPE(None)(self.request.context_reset)()

    def error(self):
        value = self.s.SDL_GetError()
        return value.decode(errors='replace') if value else 'unknown SDL error'

    def _function(self, name, args, result=None):
        address = self.s.SDL_GL_GetProcAddress(name.encode())
        if not address:
            raise RuntimeError('OpenGL function unavailable: ' + name)
        return C.CFUNCTYPE(result, *args)(address)

    def _load_gl(self):
        self.get_string = self._function('glGetString', [U], C.c_char_p)
        self.gen_framebuffers = self._function('glGenFramebuffers', [I, C.POINTER(U)])
        self.bind_framebuffer = self._function('glBindFramebuffer', [U, U])
        self.delete_framebuffers = self._function('glDeleteFramebuffers', [I, C.POINTER(U)])
        self.check_framebuffer = self._function('glCheckFramebufferStatus', [U], U)
        self.framebuffer_texture = self._function('glFramebufferTexture2D', [U, U, U, U, I])
        self.gen_textures = self._function('glGenTextures', [I, C.POINTER(U)])
        self.bind_texture = self._function('glBindTexture', [U, U])
        self.delete_textures = self._function('glDeleteTextures', [I, C.POINTER(U)])
        self.tex_parameter = self._function('glTexParameteri', [U, U, I])
        self.tex_image = self._function('glTexImage2D', [U, I, I, I, I, I, U, U, P])
        self.gen_renderbuffers = self._function('glGenRenderbuffers', [I, C.POINTER(U)])
        self.bind_renderbuffer = self._function('glBindRenderbuffer', [U, U])
        self.delete_renderbuffers = self._function('glDeleteRenderbuffers', [I, C.POINTER(U)])
        self.renderbuffer_storage = self._function('glRenderbufferStorage', [U, U, I, I])
        self.framebuffer_renderbuffer = self._function('glFramebufferRenderbuffer', [U, U, U, U])
        self.blit = self._function('glBlitFramebuffer', [I,I,I,I,I,I,I,I,U,U])
        self.clear_buffer = self._function('glClearBufferfv', [U, I, C.POINTER(C.c_float)])
        self.get_integer = self._function('glGetIntegerv', [U, C.POINTER(I)])
        self.is_enabled = self._function('glIsEnabled', [U], C.c_ubyte)
        self.enable = self._function('glEnable', [U])
        self.disable = self._function('glDisable', [U])
        self.read_pixels = self._function('glReadPixels', [I,I,I,I,U,U,P])

    def _create_framebuffer(self):
        gl_framebuffer, gl_texture = 0x8D40, 0x0DE1
        self.gen_framebuffers(1, C.byref(self.fbo))
        self.bind_framebuffer(gl_framebuffer, self.fbo.value)
        self.gen_textures(1, C.byref(self.texture))
        self.bind_texture(gl_texture, self.texture.value)
        self.tex_parameter(gl_texture, 0x2801, 0x2600)  # nearest
        self.tex_parameter(gl_texture, 0x2800, 0x2600)
        self.tex_image(gl_texture, 0, 0x8058, self.width, self.height, 0, 0x1908, 0x1401, None)
        self.framebuffer_texture(gl_framebuffer, 0x8CE0, gl_texture, self.texture.value, 0)
        if self.request.depth or self.request.stencil:
            self.gen_renderbuffers(1, C.byref(self.depth_buffer))
            self.bind_renderbuffer(0x8D41, self.depth_buffer.value)
            combined = self.request.stencil
            self.renderbuffer_storage(0x8D41, 0x88F0 if combined else 0x81A6, self.width, self.height)
            self.framebuffer_renderbuffer(gl_framebuffer, 0x821A if combined else 0x8D00, 0x8D41, self.depth_buffer.value)
        if self.check_framebuffer(gl_framebuffer) != 0x8CD5:
            raise RuntimeError('OpenGL framebuffer is incomplete.')
        self.bind_texture(gl_texture, 0)
        self.bind_renderbuffer(0x8D41, 0)
        self.bind_framebuffer(gl_framebuffer, 0)

    def present(self, width, height):
        if width > self.width or height > self.height:
            raise RuntimeError('Core frame exceeds its declared framebuffer size.')
        old_read, old_draw = I(), I()
        self.get_integer(0x8CAA, C.byref(old_read))
        self.get_integer(0x8CA6, C.byref(old_draw))
        scissor = bool(self.is_enabled(0x0C11))
        self.disable(0x0C11)
        self.bind_framebuffer(0x8CA8, self.fbo.value)
        self.bind_framebuffer(0x8CA9, 0)
        w, h = I(), I()
        self.s.SDL_GL_GetDrawableSize(self.window, C.byref(w), C.byref(h))
        x, top, dest_w, dest_h = fitted_rect(w.value, h.value, width, height)
        bottom = h.value - top - dest_h
        self.clear_buffer(0x1800, 0, (C.c_float * 4)(0, 0, 0, 1))
        # GL's origin is bottom-left; flip when the core uses libretro's top-left convention.
        y0, y1 = (0, height) if self.request.bottom_left_origin else (height, 0)
        self.blit(0, y0, width, y1, x, bottom, x + dest_w, bottom + dest_h, 0x4000,
                  0x2601 if self.image_filter == 'linear' else 0x2600)
        self.s.SDL_GL_SwapWindow(self.window)
        self.bind_framebuffer(0x8CA8, old_read.value)
        self.bind_framebuffer(0x8CA9, old_draw.value)
        if scissor:
            self.enable(0x0C11)

    def save_ppm(self, path, width, height):
        if width > self.width or height > self.height:
            raise RuntimeError('Frame exceeds framebuffer size.')
        old = I()
        self.get_integer(0x8CAA, C.byref(old))
        self.bind_framebuffer(0x8CA8, self.fbo.value)
        pixels = (C.c_ubyte * (width * height * 4))()
        self.read_pixels(0, 0, width, height, 0x1908, 0x1401, pixels)
        self.bind_framebuffer(0x8CA8, old.value)
        with open(path, 'wb') as out:
            out.write(f'P6\n{width} {height}\n255\n'.encode())
            rows = range(height - 1, -1, -1) if self.request.bottom_left_origin else range(height)
            for y in rows:
                start = y * width * 4
                out.write(bytes(pixels[start + x] for x in range(width * 4) if x % 4 != 3))

    def notify_context_destroy(self):
        if self.context and self.ready and self.request.context_destroy:
            C.CFUNCTYPE(None)(self.request.context_destroy)()
        self.ready = False

    def close(self, notify_core=True):
        if self.context:
            if notify_core:
                self.notify_context_destroy()
            if self.depth_buffer.value and hasattr(self, 'delete_renderbuffers'):
                self.delete_renderbuffers(1, C.byref(self.depth_buffer))
            if self.texture.value and hasattr(self, 'delete_textures'):
                self.delete_textures(1, C.byref(self.texture))
            if self.fbo.value and hasattr(self, 'delete_framebuffers'):
                self.delete_framebuffers(1, C.byref(self.fbo))
            self.s.SDL_GL_DeleteContext(self.context)
            self.context = None
        if self.window:
            self.s.SDL_DestroyWindow(self.window)
            self.window = None
