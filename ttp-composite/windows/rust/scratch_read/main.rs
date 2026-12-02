// Potential Defense Evasion Via Raw Disk Access By Uncommon Tools (f4ca1a32-116e-1b6b-6d74-233983928c00)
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
