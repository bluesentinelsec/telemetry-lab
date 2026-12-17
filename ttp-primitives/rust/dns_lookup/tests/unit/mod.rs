#[test]
fn distinguishes_localhost_from_an_invalid_name() {
    assert!(super::resolve_host("localhost"));
    assert!(!super::resolve_host(&"a".repeat(256)));
}
