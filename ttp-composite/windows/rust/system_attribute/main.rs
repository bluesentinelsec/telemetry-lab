// Set Suspicious Files as System Files Using Attrib.EXE (9aebfa0b-7720-db4a-6320-6eee3a652c3d)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("system_attribute", "attribute"); }
