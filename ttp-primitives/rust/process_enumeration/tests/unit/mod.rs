#[test]
fn includes_at_least_cargo_and_the_test_process() {
    assert!(super::count_processes() >= 2);
}

#[cfg(not(windows))]
#[test]
fn counts_only_ascii_pid_names() {
    assert!(super::is_pid("123"));
    for other in ["", "self", "123a", "١"] {
        assert!(!super::is_pid(other));
    }
}
