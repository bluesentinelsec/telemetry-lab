/*
 * TTP composite: kernel_module_load
 *
 * Rule under test
 *   Name:     Linux Kernel Module Injection Detected
 *   Ruleset:  Falco rules, commit e822409d (falco_rules.yaml)
 *   Fires on: A kernel module load (init_module/finit_module) by a process
 *             inside a container whose effective capabilities include
 *             CAP_SYS_MODULE.
 *
 * Behavior
 *   1. Read /opt/lab-kmod/ts_kmp.ko into memory.
 *   2. Call init_module to load it into the running kernel.
 *   3. Check that /sys/module/ts_kmp exists.
 *
 * Remarks
 *   Relies on CAP_SYS_MODULE and the harness-supplied in-tree ts_kmp module at
 *   /opt/lab-kmod/ts_kmp.ko; the harness unloads the module after capture.
 */

#include "../internal/common.h"

/* glibc and musl export the init_module wrapper but declare it in no header. */
extern int init_module(void *image, unsigned long size, const char *params);

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"kernel_module_load")) return 0;
    /* With CAP_SYS_MODULE, load a benign in-tree kernel module (ts_kmp, a text-search
       library with no devices or hooks) from an image read into memory. The harness
       supplies the host kernel's own module read-only and unloads it after capture. */
    FILE *f = fopen("/opt/lab-kmod/ts_kmp.ko", "rb"); CHECK(f != NULL);
    CHECK(fseek(f, 0, SEEK_END) == 0); long size = ftell(f); CHECK(size > 0); rewind(f);
    void *image = malloc((size_t)size); CHECK(image != NULL);
    CHECK(fread(image, 1, (size_t)size, f) == (size_t)size); CHECK(fclose(f) == 0);
    CHECK(init_module(image, (unsigned long)size, "") == 0); free(image);
    CHECK(access("/sys/module/ts_kmp", F_OK) == 0);
    printf("CASE_OK kernel_module_load\n");
    return 0;
}
