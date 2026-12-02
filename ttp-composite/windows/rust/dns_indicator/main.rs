// DNS Query To Katz Stealer Domains (f6e9bad0-ca90-6f1c-c07d-c1b7b0e71d6c)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("dns_indicator", "dns"); }
