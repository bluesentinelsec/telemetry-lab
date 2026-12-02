// WMI Backdoor Exchange Transport Agent (f437101a-c305-4280-4062-c0a4301377c0)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("exchange_parent", "hostname"); }
