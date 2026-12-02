// Suspicious Rundll32 Invoking Inline VBScript (dae9779c-fe12-38e4-9c6f-efeca1022e9f)
use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("registry_actor");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let mut options = ["Execute", "RegRead", "window.close"];
    if args[0] == "control" {
        options[1] = "ReadValue";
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
