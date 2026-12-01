// Service Startup Type Change Via Wmic.EXE (22af60d5-e1a2-bc7d-0217-f1b824c64cd4)
use std::{env, fs, process};

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("service_mode_fixture");
        return;
    }
    if args.len() == 3 && args[0] == "control" {
        return;
    }
    if args
        != [
            "service",
            "where",
            "Name='TelemetryLabFixture'",
            "call",
            "ChangeStartMode",
            "Manual",
        ]
    {
        process::exit(2);
    }
    if let Err(error) = fs::write("TelemetryLabFixture.start-mode", b"Manual\n") {
        eprintln!("{error}");
        process::exit(1);
    }
}
