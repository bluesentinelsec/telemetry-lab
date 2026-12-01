#[path = "system.rs"]
mod system;
use std::{env, fs, io, process};

fn perform(op: &str) -> io::Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() != 3 {
        return Err(io::Error::other("expected mode, source, destination"));
    }
    if args[0] == "control" {
        return Ok(());
    }
    if args[0] != "active" {
        return Err(io::Error::other("unknown mode"));
    }
    if op == "identity" || op == "mof" {
        let system = std::path::PathBuf::from(
            env::var_os("SystemRoot").ok_or_else(|| io::Error::other("missing SystemRoot"))?,
        )
        .join("System32");
        let status = if op == "identity" {
            process::Command::new(system.join("cmd.exe"))
                .args(["/C", "whoami"])
                .status()?
        } else {
            process::Command::new(system.join("wbem/mofcomp.exe"))
                .arg("-check")
                .arg(&args[1])
                .status()?
        };
        return if status.success() {
            Ok(())
        } else {
            Err(io::Error::other("child process failed"))
        };
    }
    if op == "calendar" {
        use std::os::windows::fs::FileTimesExt;
        use std::time::{Duration, UNIX_EPOCH};
        let file = fs::File::create_new("calendar-fixture.txt")?;
        let created = UNIX_EPOCH + Duration::from_secs(1_924_992_000);
        return file.set_times(fs::FileTimes::new().set_created(created));
    }
    if op == "delete" {
        return fs::remove_file(&args[2]);
    }
    if op == "copy" {
        let mut input = fs::File::open(&args[1])?;
        let mut output = fs::File::create_new(&args[2])?;
        io::copy(&mut input, &mut output)?;
        return output.sync_all();
    }
    system::perform(std::ffi::OsStr::new(op), &args[1], &args[2])
}

pub fn run(case: &str, op: &str) {
    if env::args_os()
        .skip(1)
        .eq([std::ffi::OsString::from("--id")])
    {
        println!("{case}");
        return;
    }
    if let Err(error) = perform(op) {
        eprintln!("{error}");
        process::exit(1);
    }
}
