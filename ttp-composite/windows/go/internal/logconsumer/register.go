package logconsumer

import (
	"fmt"
	"os"
	"os/exec"
	"strings"
)

// Sysmon sometimes misreports this consumer's creation as a second filter event, and the
// attempt is then rejected and retried after a reboot. That is a sensor fault, not a defect
// here: see "Known sensor fault: misreported WMI events" in harness/README.md.
func Run(id, activeMarker string) int {
	a := os.Args[1:]
	if len(a) == 1 && a[0] == "--id" {
		fmt.Println(id)
		return 0
	}
	if len(a) != 3 || (a[0] != "active" && a[0] != "control") || len(a[1]) != 32 || strings.Trim(a[1], "0123456789abcdef") != "" {
		return 2
	}
	marker := "neutral"
	if a[0] == "active" {
		marker = activeMarker
	}
	source, err := os.ReadFile(`C:\lab\study-probes\log-consumer.mof`)
	if err != nil {
		return 1
	}
	schema := strings.NewReplacer("TOKEN", a[1], "MARKER", marker).Replace(string(source))
	if err := os.WriteFile("consumer.mof", []byte(schema), 0600); err != nil {
		return 1
	}
	compiler := exec.Command(`C:\Windows\System32\wbem\mofcomp.exe`, "consumer.mof")
	compiler.Stdout, compiler.Stderr = os.Stdout, os.Stderr
	if err := compiler.Run(); err != nil {
		fmt.Fprintln(os.Stderr, err)
		return 1
	}
	return 0
}
