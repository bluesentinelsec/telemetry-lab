// Rundll32 UNC Path Execution (7c2fc809-0fe9-8c6c-f4fe-a91dbe65ad8d)
use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("unc_actor");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let mut options = [
        "--escaped-path",
        "\\\\\\\\localhost\\\\TelemetryLabMarkers\\\\marker.txt",
    ];
    if args[0] == "control" {
        options[1] = "C:\\\\lab\\\\fixtures\\\\command-actors\\\\share\\\\marker.txt";
    }
    match Command::new("C:\\lab\\fixtures\\command-actors\\rundll32.exe")
        .args(options)
        .status()
    {
        Ok(status) if status.success() => (),
        result => {
            eprintln!("fixture: {result:?}");
            process::exit(1);
        }
    }
}
