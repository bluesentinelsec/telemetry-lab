//! TTP composite: visible_pe_zone
//!
//! Rule under test
//!   Name:     Hidden Executable In NTFS Alternate Data Stream
//!   Rule ID:  e5cca2eb-74d0-c45b-ec14-3c09f568f8c0
//!   Ruleset:  Sigma, Hayabusa 4.1.0 rules (commit fffbdd17)
//!   Fires on: Sysmon Event 15 (alternate data stream created) where the Hash
//!             field contains a non-zero IMPHASH, i.e. the file carrying the
//!             new stream is a real PE with a computable import hash.
//!
//! Behavior
//!   1. Write the fixed text [ZoneTransfer]\r\nZoneId=3\r\n into the
//!      carrier.exe:Zone.Identifier alternate data stream.
//!
//! Remarks
//!   The harness first copies the Windows System32\hostname.exe to carrier.exe
//!   so the stream lands on a genuine PE, producing the non-zero IMPHASH the
//!   rule needs; the program writes only the Zone.Identifier stream and never
//!   alters the executable's primary data.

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
