// Communication To Uncommon Destination Ports (77ba2a0c-c77c-84b2-e3f8-3a223ed04686)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("uncommon_port", "echo8080"); }
