mod system;
use std::{env, fs, io, process};

fn perform() -> io::Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() != 4 {
        return Err(io::Error::other(
            "expected mode, operation, source, destination",
        ));
    }
    if args[0] == "control" {
        return Ok(());
    }
    if args[0] != "active" {
        return Err(io::Error::other("unknown mode"));
    }
    if args[1] == "delete" {
        return fs::remove_file(&args[3]);
    }
    if args[1] == "copy" {
        let mut input = fs::File::open(&args[2])?;
        let mut output = fs::File::create_new(&args[3])?;
        io::copy(&mut input, &mut output)?;
        return output.sync_all();
    }
    system::perform(&args[1], &args[2], &args[3])
}

fn main() {
    if let Err(error) = perform() {
        eprintln!("{error}");
        process::exit(1);
    }
}
