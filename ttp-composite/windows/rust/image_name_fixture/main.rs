// DLL Sideloading Of ShellChromeAPI.DLL (48a951a7-a562-f985-7630-f8f242bf1f3c)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("image_name_fixture", "image_fixture"); }
