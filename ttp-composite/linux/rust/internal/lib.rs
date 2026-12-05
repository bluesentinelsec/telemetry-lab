//! Shared helpers, not a runtime dispatcher. Each binary has one behavior.
use std::fs::{self, File, OpenOptions};
use std::io::{Read, Write};
use std::net::{Shutdown, TcpListener, TcpStream, UdpSocket};
use std::os::fd::{AsRawFd, FromRawFd, OwnedFd};
use std::os::unix::fs::{DirBuilderExt, OpenOptionsExt, PermissionsExt};
use std::os::unix::net::UnixStream;
use std::os::unix::process::CommandExt;
use std::process::{Command, Stdio};
use std::time::Duration;

pub const PAYLOAD: &[u8] = b"telemetry-lab-fixture\n";
#[cfg(target_env = "gnu")]
const TARGET: &str = "RUNTIME_TARGET x86_64-unknown-linux-gnu\0";
#[cfg(target_env = "musl")]
const TARGET: &str = "RUNTIME_TARGET x86_64-unknown-linux-musl\0";

pub fn begin(id: &str) -> bool {
    std::hint::black_box(TARGET);
    assert!(
        std::path::Path::new("/.dockerenv").exists(),
        "disposable container required"
    );
    assert_eq!(std::env::var("TELEMETRY_LAB_FIXTURE").as_deref(), Ok("1"));
    let args: Vec<_> = std::env::args().collect();
    assert!(args.len() == 1 || (args.len() == 2 && args[1] == "--control"));
    // No watchdog thread: the ptrace fixtures fork a single-threaded process.
    unsafe {
        libc::alarm(10);
    }
    if std::env::var_os("GATEWAY_INTERFACE").is_some() { print!("Content-Type: text/plain\r\n\r\n"); std::io::stdout().flush().unwrap(); }
    if args.len() == 2 {
        println!("CONTROL_OK {id}");
        false
    } else {
        true
    }
}
pub fn write_file(path: &str) {
    let mut f = OpenOptions::new()
        .write(true)
        .create(true)
        .truncate(true)
        .mode(0o600)
        .open(path)
        .unwrap();
    f.write_all(PAYLOAD).unwrap();
    drop(f);
    assert_eq!(fs::metadata(path).unwrap().len(), PAYLOAD.len() as u64);
}
pub fn read_file(path: &str) {
    assert_eq!(fs::read(path).unwrap(), PAYLOAD);
}
pub fn truncate_file(path: &str) {
    drop(
        OpenOptions::new()
            .write(true)
            .truncate(true)
            .open(path)
            .unwrap(),
    );
    assert_eq!(fs::metadata(path).unwrap().len(), 0);
}
pub fn directory(path: &str) {
    match fs::DirBuilder::new().mode(0o700).create(path) {
        Ok(()) => (),
        Err(e) if e.kind() == std::io::ErrorKind::AlreadyExists => {
            assert!(fs::metadata(path).unwrap().is_dir())
        }
        Err(e) => panic!("{e}"),
    }
}
pub fn prepare() {
    for p in [
        "/tmp/lab",
        "/root/.ssh",
        "/etc/cron.d",
        "/etc/apt",
        "/etc/apt/sources.list.d",
        "/boot",
    ] {
        directory(p);
    }
    for p in [
        "/etc/shadow",
        "/var/log/lab.log",
        "/root/.bash_history",
        "/root/.ssh/lab_key",
        "/usr/bin/lab_old",
    ] {
        write_file(p);
    }
}
pub fn metadata_exchange() {
    let ln = TcpListener::bind("169.254.169.254:80").unwrap();
    let mut conn =
        TcpStream::connect_timeout(&ln.local_addr().unwrap(), Duration::from_secs(3)).unwrap();
    let (mut peer, _) = ln.accept().unwrap();
    for s in [&conn, &peer] {
        s.set_read_timeout(Some(Duration::from_secs(3))).unwrap();
        s.set_write_timeout(Some(Duration::from_secs(3))).unwrap();
    }
    conn.write_all(PAYLOAD).unwrap();
    let mut buf = vec![0; PAYLOAD.len()];
    peer.read_exact(&mut buf).unwrap();
    assert_eq!(buf, PAYLOAD);
    peer.write_all(&buf).unwrap();
    conn.read_exact(&mut buf).unwrap();
    assert_eq!(buf, PAYLOAD);
}
pub fn udp_exchange() {
    let peer = UdpSocket::bind("198.18.0.1:44445").unwrap();
    peer.set_read_timeout(Some(Duration::from_secs(3))).unwrap();
    let conn = UdpSocket::bind("0.0.0.0:0").unwrap();
    conn.connect(peer.local_addr().unwrap()).unwrap();
    assert_eq!(conn.send(PAYLOAD).unwrap(), PAYLOAD.len());
    let mut buf = [0; 64];
    let (n, _) = peer.recv_from(&mut buf).unwrap();
    assert_eq!(&buf[..n], PAYLOAD);
}
pub fn reverse_shell() {
    let listener = TcpListener::bind("127.0.0.1:4444").unwrap();
    let handle = std::thread::spawn(move || {
        let (mut peer, _) = listener.accept().unwrap();
        peer.set_read_timeout(Some(Duration::from_secs(5))).unwrap();
        peer.set_write_timeout(Some(Duration::from_secs(5)))
            .unwrap();
        peer.write_all(b"printf 'SHELL_OK\\n'; exit\n").unwrap();
        peer.shutdown(Shutdown::Write).unwrap();
        let mut reply = Vec::new();
        peer.read_to_end(&mut reply).unwrap();
        assert_eq!(reply, b"SHELL_OK\n");
    });
    let sock =
        TcpStream::connect_timeout(&"127.0.0.1:4444".parse().unwrap(), Duration::from_secs(3))
            .unwrap();
    // The existing Rust pilot uses std's socket-to-stdio conversions directly.
    let status = Command::new("/bin/sh")
        .arg0("sh")
        .stdin(Stdio::from(OwnedFd::from(sock.try_clone().unwrap())))
        .stdout(Stdio::from(OwnedFd::from(sock.try_clone().unwrap())))
        .stderr(Stdio::from(OwnedFd::from(sock)))
        .status()
        .unwrap();
    assert!(status.success());
    handle.join().unwrap();
}
pub fn packet_socket() {
    // std has no AF_PACKET interface. htons(ETH_P_ALL) on the frozen target.
    let fd = unsafe {
        libc::socket(
            libc::AF_PACKET,
            libc::SOCK_RAW,
            (libc::ETH_P_ALL as u16).to_be() as i32,
        )
    };
    assert!(fd >= 0, "{}", std::io::Error::last_os_error());
    assert_eq!(unsafe { libc::close(fd) }, 0);
}
pub fn execute_helper(path: &str, memory: bool) {
    let mut dst = if memory {
        let fd = unsafe { libc::memfd_create(c"lab-helper".as_ptr(), 0) };
        assert!(fd >= 0, "{}", std::io::Error::last_os_error());
        unsafe { File::from_raw_fd(fd) }
    } else {
        OpenOptions::new()
            .write(true)
            .create(true)
            .truncate(true)
            .mode(0o700)
            .open(path)
            .unwrap()
    };
    std::io::copy(&mut File::open("/opt/coverage/helper").unwrap(), &mut dst).unwrap();
    dst.set_permissions(fs::Permissions::from_mode(0o700))
        .unwrap();
    let out = if memory {
        // std has no fexecve interface; retain the memfd across exec and use procfs.
        let result = Command::new(format!("/proc/self/fd/{}", dst.as_raw_fd()))
            .arg0("lab-helper")
            .output()
            .unwrap();
        drop(dst);
        result
    } else {
        drop(dst); // avoid ETXTBSY when executing a writable file
        let result = Command::new(path).output().unwrap();
        fs::remove_file(path).unwrap();
        result
    };
    assert!(out.status.success());
    assert_eq!(out.stdout, b"HELPER_OK\n");
}
fn wait_child(pid: libc::pid_t) -> i32 {
    let mut status = 0;
    loop {
        let got = unsafe { libc::waitpid(pid, &mut status, 0) };
        if got == -1 && std::io::Error::last_os_error().raw_os_error() == Some(libc::EINTR) {
            continue;
        }
        assert_eq!(got, pid);
        return status;
    }
}
pub fn ptrace_attach() {
    // No other threads are started in this binary. The child only calls pause.
    let pid = unsafe { libc::fork() };
    assert!(pid >= 0);
    if pid == 0 {
        loop {
            unsafe {
                libc::pause();
            }
        }
    }
    let null = std::ptr::null_mut::<libc::c_void>();
    assert_eq!(
        unsafe { libc::ptrace(libc::PTRACE_ATTACH, pid, null, null) },
        0
    );
    let status = wait_child(pid);
    assert!(libc::WIFSTOPPED(status) && libc::WSTOPSIG(status) == libc::SIGSTOP);
    assert_eq!(
        unsafe { libc::ptrace(libc::PTRACE_DETACH, pid, null, null) },
        0
    );
    assert_eq!(unsafe { libc::kill(pid, libc::SIGTERM) }, 0);
    let status = wait_child(pid);
    assert!(libc::WIFSIGNALED(status) && libc::WTERMSIG(status) == libc::SIGTERM);
}
pub fn ptrace_traceme() {
    let pid = unsafe { libc::fork() };
    assert!(pid >= 0);
    if pid == 0 {
        let null = std::ptr::null_mut::<libc::c_void>();
        // Only native calls after fork; the parent checks the request via exit status.
        unsafe {
            let rc = libc::ptrace(libc::PTRACE_TRACEME, 0, null, null);
            libc::_exit(if rc == 0 { 0 } else { 1 });
        }
    }
    let status = wait_child(pid);
    assert!(libc::WIFEXITED(status) && libc::WEXITSTATUS(status) == 0);
}
/// Start a program as a child, optionally under another user and group ID. `argv[0]` is
/// the child's program name. stdin is /dev/null and stderr is inherited; stdout is
/// captured. std reports a failed exec through its own close-on-exec pipe, so a successful
/// spawn proves the program image was executed. std's uid path also clears supplementary
/// groups when dropping from root. Termination by a signal fails the case.
pub fn spawn_program(path: &str, argv: &[&str], id: Option<u32>) -> (i32, Vec<u8>) {
    let mut cmd = Command::new(path);
    cmd.arg0(argv[0])
        .args(&argv[1..])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::inherit());
    if let Some(id) = id {
        cmd.gid(id).uid(id);
    }
    let out = cmd.output().unwrap();
    let code = out.status.code().expect("child terminated by a signal");
    (code, out.stdout)
}
/// Run the fixed benign helper (or a runtime-staged copy of it) and require its output.
pub fn run_helper(path: &str, argv: &[&str]) {
    let (code, out) = spawn_program(path, argv, None);
    assert_eq!(code, 0);
    assert_eq!(out, b"HELPER_OK\n");
}
/// Execute a program with an empty argument vector under another user and group ID.
/// std always supplies argv[0], so this forks and calls execve through libc, mirroring
/// spawn_program: stdin is /dev/null, stdout is captured, and a close-on-exec pipe
/// reports a failed exec. Returns the child's exit status.
pub fn spawn_empty_argv(path: &std::ffi::CStr, id: u32) -> i32 {
    use std::os::unix::ffi::OsStrExt;
    // Everything the child touches is prepared before fork; no other threads exist.
    let env: Vec<std::ffi::CString> = std::env::vars_os()
        .map(|(k, v)| {
            let mut kv = k.as_bytes().to_vec();
            kv.push(b'=');
            kv.extend_from_slice(v.as_bytes());
            std::ffi::CString::new(kv).unwrap()
        })
        .collect();
    let mut envp: Vec<*const libc::c_char> = env.iter().map(|e| e.as_ptr()).collect();
    envp.push(std::ptr::null());
    let argv: [*const libc::c_char; 1] = [std::ptr::null()];
    let (mut err_r, err_w) = std::io::pipe().unwrap();
    let (mut out_r, out_w) = std::io::pipe().unwrap();
    let pid = unsafe { libc::fork() };
    assert!(pid >= 0, "{}", std::io::Error::last_os_error());
    if pid == 0 {
        unsafe {
            libc::close(err_r.as_raw_fd());
            libc::close(out_r.as_raw_fd());
            // Report errno to the parent, then leave without running Rust cleanup.
            let fail = |code: i32| {
                let e = std::io::Error::last_os_error().raw_os_error().unwrap_or(0);
                libc::write(err_w.as_raw_fd(), (&e as *const i32).cast(), 4);
                libc::_exit(code)
            };
            let null = libc::open(c"/dev/null".as_ptr(), libc::O_RDONLY);
            if null < 0
                || libc::dup2(null, libc::STDIN_FILENO) < 0
                || libc::dup2(out_w.as_raw_fd(), libc::STDOUT_FILENO) < 0
            {
                libc::_exit(126);
            }
            if libc::setgid(id) != 0 || libc::setuid(id) != 0 {
                fail(126);
            }
            libc::execve(path.as_ptr(), argv.as_ptr(), envp.as_ptr());
            fail(127);
        }
    }
    drop(err_w);
    drop(out_w);
    let mut err = Vec::new();
    err_r.read_to_end(&mut err).unwrap();
    assert!(err.is_empty(), "exec failed");
    let mut out = Vec::new();
    out_r.read_to_end(&mut out).unwrap();
    let status = wait_child(pid);
    assert!(libc::WIFEXITED(status), "child terminated by a signal");
    libc::WEXITSTATUS(status)
}
/// One HTTP/1.1 request to the Docker Engine API over its Unix socket; returns the status
/// code and the raw response body (any chunked framing is left in place).
pub fn docker_request(method: &str, path: &str, json: Option<&str>) -> (u32, String) {
    let mut sock = UnixStream::connect("/var/run/docker.sock").unwrap();
    let json = json.unwrap_or("");
    let request = format!(
        "{method} {path} HTTP/1.1\r\nHost: docker\r\nConnection: close\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n{json}",
        json.len()
    );
    sock.write_all(request.as_bytes()).unwrap();
    let mut response = String::new();
    sock.read_to_string(&mut response).unwrap();
    drop(sock);
    let rest = response.strip_prefix("HTTP/1.1 ").expect("HTTP/1.1 status line");
    let digits: String = rest.chars().take_while(|c| c.is_ascii_digit()).collect();
    let status = digits.parse().expect("HTTP status code");
    let (_, body) = response.split_once("\r\n\r\n").expect("end of HTTP headers");
    (status, body.to_string())
}
/// Deploy a short-lived container from the given create request, wait for it to exit
/// successfully, and remove it: the shape of an attacker with Docker socket access.
pub fn docker_deploy(create_json: &str) {
    let (status, body) = docker_request("POST", "/containers/create", Some(create_json));
    assert_eq!(status, 201, "{body}");
    let start = body.find("\"Id\":\"").expect("container Id") + 6;
    let id = body.get(start..start + 64).expect("64-character container Id");
    assert!(id.bytes().all(|b| b.is_ascii_digit() || (b'a'..=b'f').contains(&b)));
    let (status, body) = docker_request("POST", &format!("/containers/{id}/start"), None);
    assert_eq!(status, 204, "{body}");
    let (status, body) = docker_request("POST", &format!("/containers/{id}/wait"), None);
    assert_eq!(status, 200, "{body}");
    assert!(body.contains("\"StatusCode\":0"), "{body}");
    let (status, body) = docker_request("DELETE", &format!("/containers/{id}?force=true"), None);
    assert_eq!(status, 204, "{body}");
}
