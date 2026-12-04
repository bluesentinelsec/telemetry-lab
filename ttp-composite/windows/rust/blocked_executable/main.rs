// Sysmon Blocked Executable (5dd9120c-635f-ace4-6acf-d10a14229f19)
use std::{env, fs, path::PathBuf, process};

fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args.len() != 1 {
        process::exit(2);
    }
    let target = match args[0].as_str() {
        "--id" => {
            println!("blocked_executable");
            return;
        }
        "active" => "KnownRansomware.exe",
        "control" => "Allowed.exe",
        _ => process::exit(2),
    };
    let root = env::var_os("SystemRoot").expect("SystemRoot");
    let source = PathBuf::from(root).join("System32").join("hostname.exe");
    if let Err(error) = fs::copy(source, target) {
        eprintln!("copy: {error}");
        process::exit(1);
    }
}
