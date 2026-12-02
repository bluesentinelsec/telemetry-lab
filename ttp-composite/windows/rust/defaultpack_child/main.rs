// Uncommon Child Process Of Defaultpack.EXE (fd71efff-f3f2-de5e-dfea-ac3e2b457c35)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("defaultpack_child", "defaultpack"); }
