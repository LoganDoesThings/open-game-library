//! Minimal headless libretro benchmark. Not a playable emulator frontend.
use std::{
    collections::HashMap,
    env,
    ffi::{c_char, c_int, c_uint, c_void, CStr, CString},
    fs, mem,
    path::Path,
    ptr, slice,
    sync::Mutex,
    time::Instant,
};
#[link(name = "dl")]
extern "C" {
    fn dlopen(file: *const c_char, flag: c_int) -> *mut c_void;
    fn dlsym(h: *mut c_void, name: *const c_char) -> *mut c_void;
    fn dlerror() -> *const c_char;
    fn dlclose(h: *mut c_void) -> c_int;
    fn clock_gettime(clockid: c_int, tp: *mut Timespec) -> c_int;
    fn _exit(code: c_int) -> !;
}
#[repr(C)]
struct Timespec {
    sec: i64,
    nsec: i64,
}
fn cpu_time() -> f64 {
    let mut ts = Timespec { sec: 0, nsec: 0 };
    unsafe { clock_gettime(2, &mut ts) };
    ts.sec as f64 + ts.nsec as f64 / 1e9
}
#[repr(C)]
struct SystemInfo {
    name: *const c_char,
    version: *const c_char,
    extensions: *const c_char,
    fullpath: bool,
    block: bool,
}
#[repr(C)]
struct GameInfo {
    path: *const c_char,
    data: *const c_void,
    size: usize,
    meta: *const c_char,
}
#[repr(C)]
struct Variable {
    key: *const c_char,
    value: *const c_char,
}
struct State {
    paths: [CString; 3],
    options: HashMap<Vec<u8>, CString>,
    frame: Vec<u8>,
    count: u64,
    hw: bool,
}
static STATE: Mutex<Option<State>> = Mutex::new(None);
struct StateReset;
impl Drop for StateReset {
    fn drop(&mut self) {
        *STATE.lock().unwrap_or_else(|poisoned| poisoned.into_inner()) = None;
    }
}
unsafe extern "C" fn environment(cmd: c_uint, data: *mut c_void) -> bool {
    let mut state = STATE
        .lock()
        .unwrap_or_else(|poisoned| poisoned.into_inner());
    let Some(s) = state.as_mut() else {
        return false;
    };
    match cmd {
        9 | 30 | 31 => {
            if data.is_null() {
                return false;
            }
            *(data as *mut *const c_char) = s.paths[match cmd {
                9 => 0,
                31 => 1,
                _ => 2,
            }]
            .as_ptr();
            true
        }
        10 => {
            if data.is_null() {
                return false;
            }
            *(data as *const c_uint) <= 2
        }
        3 => {
            if data.is_null() {
                return false;
            }
            *(data as *mut bool) = false;
            true
        }
        4 => {
            if data.is_null() {
                return false;
            }
            *(data as *mut bool) = true;
            true
        }
        14 => {
            if !s.hw {
                eprintln!("Hardware rendering requested; this headless test does not supply a graphics context.");
            }
            s.hw = true;
            false
        }
        16 => {
            if data.is_null() {
                return false;
            }
            let mut var = data as *const Variable;
            while !(*var).key.is_null() {
                let key = CStr::from_ptr((*var).key).to_bytes().to_vec();
                let raw = if (*var).value.is_null() {
                    &[][..]
                } else {
                    CStr::from_ptr((*var).value).to_bytes()
                };
                let default = raw
                    .split(|x| *x == b';')
                    .last()
                    .unwrap_or(&[])
                    .split(|x| *x == b'|')
                    .next()
                    .unwrap_or(&[]);
                let v = String::from_utf8_lossy(default).trim().as_bytes().to_vec();
                if let Ok(value) = CString::new(v) {
                    s.options.insert(key, value);
                }
                var = var.add(1);
            }
            true
        }
        15 => {
            if data.is_null() {
                return false;
            }
            let var = &mut *(data as *mut Variable);
            if var.key.is_null() {
                return false;
            }
            let key = CStr::from_ptr(var.key).to_bytes();
            if let Some(v) = s.options.get(key) {
                var.value = v.as_ptr();
                true
            } else {
                false
            }
        }
        17 => {
            if data.is_null() {
                return false;
            }
            *(data as *mut bool) = false;
            true
        }
        11 | 18 => true,
        _ => false,
    }
}
unsafe extern "C" fn video(data: *const c_void, w: c_uint, h: c_uint, pitch: usize) {
    if !data.is_null() && data as usize != usize::MAX && w > 0 && h > 0 && h <= 8192 && w <= 8192 {
        let Some(frame_bytes) = pitch.checked_mul(h as usize) else { return; };
        if pitch < w as usize * 2 || frame_bytes > 256 * 1024 * 1024 { return; }
        let mut state = STATE
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let Some(s) = state.as_mut() else {
            return;
        };
        s.frame = slice::from_raw_parts(data as *const u8, frame_bytes).to_vec();
        s.count += 1;
    }
}
unsafe extern "C" fn audio(_: i16, _: i16) {}
unsafe extern "C" fn batch(_: *const i16, frames: usize) -> usize {
    frames
}
unsafe extern "C" fn poll() {}
unsafe extern "C" fn input(_: c_uint, _: c_uint, _: c_uint, _: c_uint) -> i16 {
    0
}
unsafe fn symbol<T: Copy>(handle: *mut c_void, name: &str) -> T {
    let n = CString::new(name).unwrap();
    let p = dlsym(handle, n.as_ptr());
    if p.is_null() {
        panic!("Missing symbol {name}");
    }
    mem::transmute_copy(&p)
}
fn main() {
    if let Err(e) = run() {
        eprintln!("Benchmark error: {e}");
        std::process::exit(1)
    }
}
fn run() -> Result<(), Box<dyn std::error::Error>> {
    let mut core = String::new();
    let mut game = String::new();
    let mut root = String::new();
    let mut frames = 900u32;
    let mut warmup = 180u32;
    let mut args = env::args().skip(1);
    while let Some(k) = args.next() {
        let v = args.next().ok_or("missing argument value")?;
        match k.as_str() {
            "--core" => core = v,
            "--game" => game = v,
            "--root" => root = v,
            "--frames" => frames = v.parse()?,
            "--warmup" => warmup = v.parse()?,
            _ => return Err(format!("unknown argument {k}").into()),
        }
    }
    let system = Path::new(&root).join("system");
    let save = Path::new(&root).join("saves");
    let assets = Path::new(&root).join("assets");
    fs::create_dir_all(&system)?;
    fs::create_dir_all(&save)?;
    fs::create_dir_all(&assets)?;
    let state = State {
        paths: [
            CString::new(system.to_string_lossy().as_bytes())?,
            CString::new(save.to_string_lossy().as_bytes())?,
            CString::new(assets.to_string_lossy().as_bytes())?,
        ],
        options: HashMap::new(),
        frame: Vec::new(),
        count: 0,
        hw: false,
    };
    unsafe {
        *STATE
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner()) = Some(state);
        let _state_reset = StateReset;
        let lib = dlopen(CString::new(core.as_bytes())?.as_ptr(), 2);
        if lib.is_null() {
            return Err(CStr::from_ptr(dlerror())
                .to_string_lossy()
                .into_owned()
                .into());
        }
        let version: unsafe extern "C" fn() -> u32 = symbol(lib, "retro_api_version");
        if version() != 1 {
            return Err("Unexpected API version".into());
        }
        let set_env: unsafe extern "C" fn(unsafe extern "C" fn(u32, *mut c_void) -> bool) =
            symbol(lib, "retro_set_environment");
        set_env(environment);
        let set_video: unsafe extern "C" fn(unsafe extern "C" fn(*const c_void, u32, u32, usize)) =
            symbol(lib, "retro_set_video_refresh");
        set_video(video);
        let set_audio: unsafe extern "C" fn(unsafe extern "C" fn(i16, i16)) =
            symbol(lib, "retro_set_audio_sample");
        set_audio(audio);
        let set_batch: unsafe extern "C" fn(unsafe extern "C" fn(*const i16, usize) -> usize) =
            symbol(lib, "retro_set_audio_sample_batch");
        set_batch(batch);
        let set_poll: unsafe extern "C" fn(unsafe extern "C" fn()) =
            symbol(lib, "retro_set_input_poll");
        set_poll(poll);
        let set_input: unsafe extern "C" fn(unsafe extern "C" fn(u32, u32, u32, u32) -> i16) =
            symbol(lib, "retro_set_input_state");
        set_input(input);
        let info_fn: unsafe extern "C" fn(*mut SystemInfo) = symbol(lib, "retro_get_system_info");
        let mut info: SystemInfo = mem::zeroed();
        info_fn(&mut info);
        let init: unsafe extern "C" fn() = symbol(lib, "retro_init");
        let deinit: unsafe extern "C" fn() = symbol(lib, "retro_deinit");
        init();
        let content = if info.fullpath {
            Vec::new()
        } else {
            fs::read(&game)?
        };
        let path = CString::new(game.as_bytes())?;
        let gi = GameInfo {
            path: path.as_ptr(),
            data: if info.fullpath {
                ptr::null()
            } else {
                content.as_ptr() as *const c_void
            },
            size: content.len(),
            meta: ptr::null(),
        };
        // A core that rejects hardware initialization may not safely deinitialize;
        // leave cleanup to this isolated benchmark process on failure.
        let load: unsafe extern "C" fn(*const GameInfo) -> bool = symbol(lib, "retro_load_game");
        if !load(&gi) {
            eprintln!("Core rejected game; hardware rendering may be required");
            _exit(1)
        }
        let run: unsafe extern "C" fn() = symbol(lib, "retro_run");
        for _ in 0..warmup {
            run()
        }
        let cpu = cpu_time();
        let start = Instant::now();
        for _ in 0..frames {
            run()
        }
        let elapsed = start.elapsed().as_secs_f64();
        let cpu = cpu_time() - cpu;
        // The digest is calculated after timing. SHA-256 is computed externally from this file.
        let state_guard = STATE
            .lock()
            .unwrap_or_else(|poisoned| poisoned.into_inner());
        let state = state_guard
            .as_ref()
            .ok_or("Benchmark state is unavailable")?;
        fs::write(Path::new(&root).join("frame.raw"), &state.frame)?;
        println!("RESULT {{\"host\":\"rust\",\"frames\":{},\"seconds\":{},\"cpu_seconds\":{},\"fps\":{},\"video_callbacks\":{},\"frame_bytes\":{}}}",frames,elapsed,cpu,frames as f64/elapsed,state.count,state.frame.len());
        drop(state_guard);
        let unload: unsafe extern "C" fn() = symbol(lib, "retro_unload_game");
        unload();
        deinit();
        dlclose(lib);
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn callbacks_reject_unavailable_state_and_null_data() {
        assert!(!unsafe { environment(9, ptr::null_mut()) });
        unsafe { video(ptr::null(), 0, 0, 0) };

        *STATE.lock().unwrap() = Some(State {
            paths: [
                CString::new("/system").unwrap(),
                CString::new("/save").unwrap(),
                CString::new("/assets").unwrap(),
            ],
            options: HashMap::new(),
            frame: Vec::new(),
            count: 0,
            hw: false,
        });
        for cmd in [9, 30, 31, 10, 3, 4, 16, 15, 17] {
            assert!(!unsafe { environment(cmd, ptr::null_mut()) });
        }
        unsafe {
            video(usize::MAX as *const c_void, 1, 1, 2);
            video(1 as *const c_void, 1, 2, usize::MAX);
        }
        assert_eq!(STATE.lock().unwrap().as_ref().unwrap().count, 0);
        let pixel = [0u8; 2];
        unsafe { video(pixel.as_ptr().cast(), 1, 1, 2) };
        assert_eq!(STATE.lock().unwrap().as_ref().unwrap().frame, pixel);
        drop(StateReset);
        assert!(STATE.lock().unwrap().is_none());
    }
}
