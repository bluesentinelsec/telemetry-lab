//! TTP composite: scratch_read
//!
//! Rule under test
//!   Name:     Potential Defense Evasion Via Raw Disk Access By Uncommon Tools
//!   Rule ID:  f4ca1a32-116e-1b6b-6d74-233983928c00
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 9 (raw access read) where the reading process image
//!             is not on the allow-list of system, Defender and update paths
//!             and the device is not a floppy.
//!
//! Behavior
//!   1. Open the raw device \\.\TelemetryLabReadProbe for read.
//!   2. Read one 4096-byte sector and compare it to a reference page.
//!
//! Remarks
//!   The harness mounts a lab-owned read-only 8 MiB VHD exposed as
//!   \\.\TelemetryLabReadProbe and provides the reference page at C:\Program
//!   Files\TelemetryLabReadProbe\reference.bin.

use std::{
    env, fs,
    io::{self, Read},
    process,
};
#[repr(align(4096))]
struct Sector([u8; 4096]);
fn compare(active: bool) -> io::Result<()> {
    const REFERENCE: &str = r"C:\Program Files\TelemetryLabReadProbe\reference.bin";
    let expected = fs::read(REFERENCE)?;
    let mut sector = Sector([0; 4096]);
    fs::File::open(if active {
        r"\\.\TelemetryLabReadProbe"
    } else {
        REFERENCE
    })?
    .read_exact(&mut sector.0)?;
    if expected != sector.0 {
        return Err(io::Error::other("sector differs from reference"));
    }
    println!("matched");
    Ok(())
}
fn main() {
    let a: Vec<_> = env::args().skip(1).collect();
    if a == ["--id"] {
        println!("scratch_read");
        return;
    }
    if a.len() != 3 || !matches!(a[0].as_str(), "active" | "control") {
        process::exit(2)
    }
    if let Err(e) = compare(a[0] == "active") {
        eprintln!("{e}");
        process::exit(1)
    }
}
