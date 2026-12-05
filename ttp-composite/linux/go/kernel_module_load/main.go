// Target rule: Linux Kernel Module Injection Detected
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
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
