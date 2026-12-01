// Changing Existing Service ImagePath Value Via Reg.EXE (8cb0a7eb-beeb-75ce-8f2f-5ca2409b0050)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("fixture_service_value", "service_marker"); }
