// Suspicious Scripting in a WMI Consumer (56bbb635-99ed-e718-f300-582130579092)
#[path = "../log_consumer.rs"]
mod log_consumer;
fn main() {
    log_consumer::run("wmi_log_text", "WScript.Shell")
}
