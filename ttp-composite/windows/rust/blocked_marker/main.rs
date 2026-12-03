// Sysmon Blocked File Shredding (68f30671-6137-9dd2-97aa-cc8958cbd7cc)
use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("blocked_marker");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let argument = if args[0] == "active" {
        r"C:\lab\blocking-probe\marker.txt"
    } else {
        "-?"
    };
    let status = Command::new(r"C:\lab\blocking-probe\sdelete64.exe")
        .args(["-accepteula", "-nobanner", argument])
        .status()
        .expect("start pinned vendor fixture");
    println!("\nvendor_exit={}", status.code().expect("vendor exit status") as u32);
}
