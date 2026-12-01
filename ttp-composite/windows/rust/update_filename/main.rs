// Goofy Guineapig Backdoor IOC (92eb9d11-401e-4a2c-9cf9-3caab548c9ba)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("update_filename", "copy"); }
