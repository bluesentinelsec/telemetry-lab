"""Build and identify a standalone executable for every implemented selected rule."""
import argparse
import json
import os
import subprocess
from pathlib import Path

from bundle_runtime import bundle
from verify_programs import AMENDED_CASES, verify

ROOT = Path(__file__).resolve().parent.parent


# Both Rust configurations link their C runtime dynamically, like the C ucrt/msvcrt pair, so only
# the runtime differs: the MSVC target uses the UCRT (plus VCRUNTIME); the GNU target uses
# msvcrt.dll through the MSYS2 MINGW64 toolchain that also builds the C msvcrt configuration.
RUST = {
    "rust-msvc-dynamic": dict(target="x86_64-pc-windows-msvc", crt="dynamic", c_runtime="ucrt",
                              flags=["-C", "target-feature=-crt-static"]),
    "rust-gnu": dict(target="x86_64-pc-windows-gnu", crt="dynamic", c_runtime="msvcrt",
                     flags=["-C", "target-feature=-crt-static", "-C", "linker=gcc", "-C", "link-self-contained=no"]),
}
RUNTIMES = ["ucrt", "msvcrt", "libstdcxx", "libcxx", "go-cgo", "go-static", *RUST]


def compile_program(runtime, case, output):
    if runtime in RUST:
        build = RUST[runtime]
        subprocess.run(["rustc", "+1.98.1", "--edition=2021", "--target", build["target"], "-O", *build["flags"],
                        str(ROOT / "rust" / case / "main.rs"), "-o", str(output)], check=True)
        return "rustc"
    if runtime in ("go-cgo", "go-static"):
        enabled = runtime == "go-cgo"
        flags = ["-ldflags=-linkmode=external"] if enabled else []
        subprocess.run(["go", "build", "-trimpath", *flags, "-o", str(output), "./" + case],
                       env=dict(os.environ, CGO_ENABLED=str(int(enabled)), CC="gcc"),
                       cwd=ROOT / "go", check=True)
        return "gcc"
    if runtime in ("libstdcxx", "libcxx"):
        library = "libstdc++" if runtime == "libstdcxx" else "libc++"
        source = ROOT / "cpp" / case / "main.cpp"
        subprocess.run(["clang++", "-std=c++17", "-O2", "-stdlib=" + library, "-municode",
                        str(source), "-lws2_32", "-ladvapi32", "-o", str(output)], check=True)
        return "clang++"
    source = ROOT / "c" / case / "main.c"
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-municode",
                    str(source), "-lws2_32", "-ladvapi32", "-o", str(output)], check=True)
    return "gcc"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", choices=RUNTIMES)
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime-bin", type=Path, required=True)
    parser.add_argument("--supplemental", action="store_true", help="build only replacement programs outside the original draw")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    cases = json.loads((ROOT / "harness/selection.json").read_text())["candidates"]
    if args.supplemental:
        cases = [{"case_id": name} for name in AMENDED_CASES]
    for entry in cases:
        case = entry["case_id"]
        compiler = compile_program(args.runtime, case, output / (case + ".exe"))
    bundle(output, args.runtime_bin)
    if args.runtime in RUST:
        spec = RUST[args.runtime]
        build = dict(target=spec["target"], crt=spec["crt"], c_runtime=spec["c_runtime"],
                     rustflags=" ".join(spec["flags"]),
                     rustc_verbose=subprocess.check_output(["rustc", "+1.98.1", "-vV"], text=True))
        if args.runtime == "rust-gnu":
            build["linker_identity"] = subprocess.check_output(["gcc", "--version"], text=True).splitlines()[0]
        (output / "rust-build.json").write_text(json.dumps(build, indent=2) + "\n")
    verify(output, args.runtime, compiler=compiler, supplemental=args.supplemental)


if __name__ == "__main__":
    main()
