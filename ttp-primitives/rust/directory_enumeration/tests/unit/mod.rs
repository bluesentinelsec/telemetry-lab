use super::{count_entries, fs};

#[test]
fn counts_files_and_subdirectories() -> std::io::Result<()> {
    let dir = std::env::temp_dir().join(format!("primitive-test-{}", std::process::id()));
    fs::create_dir(&dir)?;
    let empty = count_entries(&dir);
    fs::create_dir(dir.join("subdir"))?;
    fs::write(dir.join("file"), b"")?;
    let populated = count_entries(&dir);
    fs::remove_dir_all(&dir)?;
    assert_eq!(empty?, 0);
    assert_eq!(populated?, 2);
    assert_eq!(count_entries(&dir).unwrap_err().kind(), std::io::ErrorKind::NotFound);
    Ok(())
}
