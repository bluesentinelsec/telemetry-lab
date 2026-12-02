// Execute Files with Msdeploy.exe (8942a0b9-1353-b295-02ed-3660caeae9fe)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("deployment_child", "hostname"); }
