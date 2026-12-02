// Registry Hive File Staged Outside Standard User Profile Path (e1d639f3-4c34-c242-084c-e65391d5888a)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("hive_filename", "copy"); }
