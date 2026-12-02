// Raspberry Robin Initial Execution From External Drive (86be35b0-e5e9-6514-3c8e-c58517919433)
use std::{
    env,
    process::{self, Command},
};
fn main() {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("package_actor");
        return;
    }
    if args.len() != 3 || !matches!(args[0].as_str(), "active" | "control") {
        process::exit(2);
    }
    let mut options = ["/r", "package.usb"];
    if args[0] == "control" {
        options[1] = "package.txt";
    }
    match Command::new("C:\\lab\\fixtures\\command-actors\\cmd.exe")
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
