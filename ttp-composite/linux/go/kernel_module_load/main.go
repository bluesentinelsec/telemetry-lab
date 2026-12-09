// TTP composite: kernel_module_load
//
// Rule under test
//   Name:     Linux Kernel Module Injection Detected
//   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
//   Fires on: A kernel module load (init_module/finit_module) by a process
//             inside a container whose effective capabilities include
//             CAP_SYS_MODULE.
//
// Behavior
//   1. Read /opt/lab-kmod/ts_kmp.ko into memory.
//   2. Call init_module to load it into the running kernel.
//   3. Check that /sys/module/ts_kmp exists.
//
// Remarks
//   Relies on CAP_SYS_MODULE and the harness-supplied in-tree ts_kmp module at
//   /opt/lab-kmod/ts_kmp.ko; the harness unloads the module after capture.

package main

import (
	"fmt"
	"github.com/michaellong/telemetry-lab/ttp-composite/linux/go/internal/fixture"
	"golang.org/x/sys/unix"
	"os"
)

func main() {
	if !fixture.Begin("kernel_module_load") {
		return
	}
	// With CAP_SYS_MODULE, load a benign in-tree kernel module (ts_kmp, a text-search
	// library with no devices or hooks) from an image read into memory. The harness
	// supplies the host kernel's own module read-only and unloads it after capture.
	// The standard library has no module loader, so the x/sys/unix wrapper is used.
	image, err := os.ReadFile("/opt/lab-kmod/ts_kmp.ko")
	fixture.Must(err)
	fixture.Check(len(image) > 0, "module image")
	fixture.Must(unix.InitModule(image, ""))
	_, err = os.Stat("/sys/module/ts_kmp")
	fixture.Must(err)
	fmt.Print("CASE_OK kernel_module_load\n")
}
