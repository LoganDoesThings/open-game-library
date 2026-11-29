"""Unthrottled, headless libretro callback benchmark. Does not play audio/video."""
import argparse
import ctypes as c
import hashlib
import json
import os
import resource
import sys
import time
from pathlib import Path

os.environ.setdefault('SDL_VIDEODRIVER', 'dummy')
os.environ.setdefault('SDL_AUDIODRIVER', 'dummy')
from emulator_frontend.libretro_host import Host, SystemInfo, GameInfo

class Bench(Host):
    def __init__(self, *args):
        self.video_count = 0
        super().__init__(*args)
    def video(self, data, width, height, pitch):
        if data:
            self.video_count += 1
        super().video(data, width, height, pitch)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--core', required=True); parser.add_argument('--game', required=True)
    parser.add_argument('--root', required=True); parser.add_argument('--warmup', type=int, default=180)
    parser.add_argument('--frames', type=int, default=900)
    parser.add_argument('--ds-threads', choices=('default', '1', '2', '3', '4'), default='default')
    a = parser.parse_args()
    host = Bench(a.core, a.game, a.root, {'ds_threads': a.ds_threads})
    try:
        if host.core.retro_api_version() != 1: raise RuntimeError('Unexpected API version')
        info = SystemInfo(); host.core.retro_get_system_info(c.byref(info))
        host.core.retro_init(); host.initialized = True
        path = os.fsencode(str(Path(a.game).absolute()))
        content = None if info.need_fullpath else c.create_string_buffer(Path(a.game).read_bytes())
        game = GameInfo(path, c.cast(content,c.c_void_p) if content else None, len(content)-1 if content else 0, None)
        if not host.core.retro_load_game(c.byref(game)):
            print('Core rejected game; hardware rendering may be required', file=sys.stderr, flush=True)
            os._exit(1)
        host.loaded = True
        for _ in range(a.warmup): host.core.retro_run()
        start = time.perf_counter(); cpu_start = resource.getrusage(resource.RUSAGE_SELF)
        for _ in range(a.frames): host.core.retro_run()
        cpu_end = resource.getrusage(resource.RUSAGE_SELF); elapsed = time.perf_counter()-start
        cpu = (cpu_end.ru_utime+cpu_end.ru_stime)-(cpu_start.ru_utime+cpu_start.ru_stime)
        frame_hash = hashlib.sha256(host.frame[0]).hexdigest() if host.frame else None
        print('RESULT '+json.dumps({'host':'python','frames':a.frames,'seconds':elapsed,'cpu_seconds':cpu,'fps':a.frames/elapsed,'video_callbacks':host.video_count,'frame_sha256':frame_hash}), flush=True)
    finally:
        host.close()

if __name__=='__main__': main()
