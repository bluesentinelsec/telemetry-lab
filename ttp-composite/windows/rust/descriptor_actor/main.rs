// Deny Service Access Using Security Descriptor Tampering Via Sc.EXE (6cf82df3-3be9-1771-479c-ba6808f6cc96)
use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("descriptor_actor");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let mut options = ["sdset", "TelemetryMock", "D:(D;;RP;;;IU)"];
    if args[0] == "control" {
        options[2] = "D:(A;;RP;;;IU)";
    }
    match Command::new("C:\\lab\\fixtures\\command-actors\\sc.exe")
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
