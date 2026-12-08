use std::{
    env, fs,
    process::{self, Command},
};
// Sysmon sometimes misreports this consumer's creation as a second filter event, and the
// attempt is then rejected and retried after a reboot. That is a sensor fault, not a defect
// here: see "Known sensor fault: misreported WMI events" in harness/README.md.
pub fn run(id: &str, active_marker: &str) {
    let args: Vec<_> = env::args().skip(1).collect();
    if args == ["--id"] {
        println!("{id}");
        return;
    }
    if args.len() != 3
        || !matches!(args[0].as_str(), "active" | "control")
        || args[1].len() != 32
        || !args[1].bytes().all(|c| b"0123456789abcdef".contains(&c))
    {
        process::exit(2)
    }
    let marker = if args[0] == "active" {
        active_marker
    } else {
        "neutral"
    };
    let source =
        fs::read_to_string(r"C:\lab\study-probes\log-consumer.mof").expect("read log schema");
    fs::write(
        "consumer.mof",
        source.replace("TOKEN", &args[1]).replace("MARKER", marker),
    )
    .expect("stage log schema");
    let status = Command::new(r"C:\Windows\System32\wbem\mofcomp.exe")
        .arg("consumer.mof")
        .status()
        .expect("start WMI compiler");
    if !status.success() {
        process::exit(1)
    }
}
