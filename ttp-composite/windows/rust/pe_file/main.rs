// Sysmon File Executable Creation Detected (637b003b-0264-fc60-1767-d6a688a5e302)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("pe_file", "copy"); }
