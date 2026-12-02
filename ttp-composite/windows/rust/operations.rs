#[path = "system.rs"]
mod system;
use std::{env, fs, io, process};

fn perform(case: &str, op: &str) -> io::Result<()> {
    let args: Vec<_> = env::args_os().skip(1).collect();
    if args.len() != 3 {
        return Err(io::Error::other("expected mode, source, destination"));
    }
    if args[0] == "control" {
        return Ok(());
    }
    if case == "management_child" && (args[1] != "invokeexe" || args[2] != "hostname") {
        return Err(io::Error::other("invalid fixture request"));
    }
    if case == "deployment_child" {
        if args[0] != "-verb:sync"
            || args[1] != "-source:RunCommand=hostname"
            || args[2] != "-dest:runCommand=local-fixture"
        {
            return Err(io::Error::other("invalid fixture request"));
        }
    } else if args[0] != "active" {
        return Err(io::Error::other("unknown mode"));
    }
    let classes_key;
    let fixture_child: Option<(&str, Vec<&str>)> = match op {
        "hostname" => Some(("hostname.exe", vec![])),
        "version" => Some(("cmd.exe", vec!["/d", "/c", "ver"])),
        "support_read" => Some((
            "cmd.exe",
            vec!["/d", "/c", "type", ".\\Temp\\ScreenConnect\\marker.txt"],
        )),
        "marker_read" => Some(("cmd.exe", vec!["/d", "/c", "type", "gthread-3.6.dll"])),
        "attribute" => Some(("attrib.exe", vec!["+s", ".\\Downloads\\fixture.bat"])),
        "service_marker" => {
            let key = args[1]
                .to_str()
                .filter(|s| s.starts_with("HKCU\\Software\\TelemetryLab-"))
                .ok_or_else(|| io::Error::other("invalid fixture key"))?;
            Some((
                "reg.exe",
                vec![
                    "add",
                    key,
                    "/v",
                    "ImagePath",
                    "/t",
                    "REG_SZ",
                    "/d",
                    "TelemetryFixture",
                    "/f",
                ],
            ))
        }
        "classes_marker" => {
            let token = args[1]
                .to_str()
                .filter(|s| {
                    s.len() == 32
                        && s.bytes()
                            .all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b))
                })
                .ok_or_else(|| io::Error::other("invalid registry fixture identifier"))?;
            classes_key = format!(r"HKCR\ms-msdt\TelemetryLab-{token}");
            Some((
                "reg.exe",
                vec![
                    "add",
                    &classes_key,
                    "/v",
                    "TelemetryMarker",
                    "/t",
                    "REG_SZ",
                    "/d",
                    "TelemetryFixture",
                    "/f",
                ],
            ))
        }
        "help_marker" => {
            let key = args[1]
                .to_str()
                .filter(|s| {
                    s.starts_with("HKLM\\SOFTWARE\\Microsoft\\HTMLHelp\\data-TelemetryLab-")
                })
                .ok_or_else(|| io::Error::other("invalid fixture key"))?;
            Some((
                "reg.exe",
                vec![
                    "add",
                    key,
                    "/v",
                    "TelemetryMarker",
                    "/t",
                    "REG_SZ",
                    "/d",
                    "TelemetryFixture",
                    "/f",
                ],
            ))
        }
        _ => None,
    };
    if let Some((image, arguments)) = fixture_child {
        let root =
            env::var_os("SystemRoot").ok_or_else(|| io::Error::other("missing SystemRoot"))?;
        let status =
            process::Command::new(std::path::PathBuf::from(root).join("System32").join(image))
                .args(arguments)
                .status()?;
        return if status.success() {
            Ok(())
        } else {
            Err(io::Error::other("fixture child failed"))
        };
    }
    if op == "defaultpack" {
        let status =
            process::Command::new(r"C:\lab\fixtures\defaultpack-mock\DefaultPack.exe").status()?;
        return if status.success() {
            Ok(())
        } else {
            Err(io::Error::other("DefaultPack fixture failed"))
        };
    }
    if op == "office_echo" {
        let status = process::Command::new(r"C:\lab\fixtures\excel-mock\Excel.exe")
            .arg(&args[2])
            .status()?;
        return if status.success() {
            Ok(())
        } else {
            Err(io::Error::other("shared Excel fixture failed"))
        };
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
    if op == "echo8080" {
        use std::io::{Read, Write};
        use std::net::{Ipv4Addr, SocketAddr, TcpStream};
        use std::time::Duration;
        let address: Ipv4Addr = args[1]
            .to_str()
            .and_then(|s| s.parse().ok())
            .ok_or_else(|| io::Error::other("invalid fixture address"))?;
        let nonce = args[2]
            .to_str()
            .filter(|s| s.len() == 24 && s.is_ascii())
            .ok_or_else(|| io::Error::other("invalid nonce"))?;
        let timeout = Duration::from_secs(5);
        let mut stream = TcpStream::connect_timeout(&SocketAddr::from((address, 8080)), timeout)?;
        stream.set_read_timeout(Some(timeout))?;
        stream.set_write_timeout(Some(timeout))?;
        stream.write_all(nonce.as_bytes())?;
        let mut response = [0u8; 24];
        stream.read_exact(&mut response)?;
        println!(
            "{}",
            std::str::from_utf8(&response).map_err(io::Error::other)?
        );
        return Ok(());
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
    if let Err(error) = perform(case, op) {
        eprintln!("{error}");
        process::exit(1);
    }
}
