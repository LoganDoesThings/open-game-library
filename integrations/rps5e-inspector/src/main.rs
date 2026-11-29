// SPDX-License-Identifier: GPL-2.0-only
// Uses RustPS5Emu's ps5elf to inspect public SELF headers only.
use std::{env, fs::File, io::Read};

fn run() -> Result<(), Box<dyn std::error::Error>> {
    let path = env::args_os().nth(1).ok_or("missing file argument")?;
    // Only headers are needed; limit memory and I/O for untrusted or very large images.
    let mut bytes = Vec::new();
    File::open(path)?.take(4 * 1024 * 1024).read_to_end(&mut bytes)?;
    let headers = ps5elf::parse_self_headers(&bytes)?;
    println!("SELF headers parsed by RPS5E ps5elf");
    println!("Signed form: {}", if headers.signed { "yes" } else { "no" });
    println!("SELF segment entries: {}", headers.segments.len());
    println!("Encrypted blocks declared: {}", headers.encrypted_blocks());
    println!("Embedded ELF program headers: {}", headers.phdrs.len());
    println!("Executable type: {}", if headers.is_executable() { "yes" } else { "no or unknown" });
    if let Some(ext) = &headers.ext {
        if let Some(version) = ext.fw_version_string() { println!("Declared firmware version: {version}"); }
    }
    println!("Headers alone do not establish authenticity, compatibility, or playability.");
    Ok(())
}
fn main() {
    let result = std::panic::catch_unwind(run);
    match result {
        Ok(Ok(())) => (),
        Ok(Err(e)) => { eprintln!("Could not parse SELF headers: {e}"); std::process::exit(1); },
        Err(_) => { eprintln!("Could not parse malformed SELF headers"); std::process::exit(1); }
    }
}
