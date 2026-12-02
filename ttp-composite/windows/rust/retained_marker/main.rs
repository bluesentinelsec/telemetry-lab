// Process Deletion of Its Own Executable (766801b0-43ea-0fe5-ea5c-5a63415dceea)
use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("retained_marker");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let actor = if args[0] == "active" {
        r"C:\lab\study-probes\DailyMarker.exe"
    } else {
        r"C:\lab\study-probes\RetainedMarker.exe"
    };
    match Command::new(actor).status() {
        Ok(status) if status.success() => (),
        result => {
            eprintln!("fixture: {result:?}");
            process::exit(1);
        }
    }
}
