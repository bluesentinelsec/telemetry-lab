"""Build and identify a standalone executable for every implemented selected rule."""
import argparse
import json
import subprocess
from pathlib import Path

from bundle_runtime import bundle
from verify_programs import verify

ROOT = Path(__file__).resolve().parent.parent


def compile_program(runtime, case, output):
    source = ROOT / "c" / case / "main.c"
    subprocess.run(["gcc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", "-municode",
                    str(source), "-lws2_32", "-ladvapi32", "-o", str(output)], check=True)
    return "gcc"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", choices=["ucrt", "msvcrt"])
    parser.add_argument("output", type=Path)
    parser.add_argument("--runtime-bin", type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True)
    cases = json.loads((ROOT / "harness/selection.json").read_text())["candidates"]
    for entry in cases:
        case = entry["case_id"]
        compiler = compile_program(args.runtime, case, output / (case + ".exe"))
    bundle(output, args.runtime_bin)
    verify(output, args.runtime, compiler=compiler)


if __name__ == "__main__":
    main()
