// DNS Server Discovery Via LDAP Query (2701ad60-af1a-a2fc-c2ff-fea10af75a0b)
#[path = "../operations.rs"]
mod operations;

fn main() { operations::run("dns_directory", "dns"); }
