use std::process::Command;

/// A primitive passes when its built binary runs to completion and exits 0.
#[test]
fn process_exec_exits_zero() {
    let mut command = Command::new(env!("CARGO_BIN_EXE_process_exec"));
    #[cfg(windows)]
    {
        assert_eq!(command.status().unwrap().code(), Some(1));
        let target = std::path::Path::new(env!("CARGO_BIN_EXE_process_exec"))
            .with_file_name("test empty.exe");
        assert!(Command::new("rustc")
            .arg("../empty/main.rs")
            .arg("-o")
            .arg(&target)
            .status()
            .unwrap()
            .success());
        command.arg(target);
    }
    let status = command
        .status()
        .expect("failed to execute process_exec primitive");

    assert_eq!(status.code(), Some(0), "expected exit code 0, got {status:?}");
}
