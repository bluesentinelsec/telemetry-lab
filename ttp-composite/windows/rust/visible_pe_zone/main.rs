// Hidden Executable In NTFS Alternate Data Stream (e5cca2eb-74d0-c45b-ec14-3c09f568f8c0)
use std::{env, fs, process};

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("visible_pe_zone");
        return;
    }
    if args.len() != 3 {
        process::exit(2);
    }
    if args[0] == "control" {
        return;
    }
    if args[0] != "active" {
        process::exit(2);
    }
    if let Err(e) = fs::write(
        "carrier.exe:Zone.Identifier",
        b"[ZoneTransfer]\r\nZoneId=3\r\n",
    ) {
        eprintln!("{e}");
        process::exit(1);
    }
}
