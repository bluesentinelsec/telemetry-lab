// PsExec Default Named Pipe (0c8c3136-fdc8-792c-0323-898d9ad7ea40)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("pipe_service", "pipe"); }
