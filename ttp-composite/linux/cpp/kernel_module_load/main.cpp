// Target rule: Linux Kernel Module Injection Detected
// Ruleset: Falco; exact rule name is the identifier in harness/manifest.json.
#include "../internal/common.hpp"

/* glibc and musl export the init_module wrapper but declare it in no header. */
extern "C" int init_module(void *image, unsigned long size, const char *params);

int main(int argc, char **argv) {
    if (!fixture_begin(argc,argv,"kernel_module_load")) return 0;
    /* With CAP_SYS_MODULE, load a benign in-tree kernel module (ts_kmp, a text-search
       library with no devices or hooks) from an image read into memory. The harness
       supplies the host kernel's own module read-only and unloads it after capture. */
    std::ifstream in("/opt/lab-kmod/ts_kmp.ko", std::ios::binary); CHECK(in.is_open());
    std::string image((std::istreambuf_iterator<char>(in)), {});
    CHECK(!in.bad() && !image.empty()); in.close(); CHECK(!in.fail());
    CHECK(init_module(image.data(), (unsigned long)image.size(), "") == 0);
    CHECK(fs::exists("/sys/module/ts_kmp"));
    std::cout << "CASE_OK kernel_module_load\n";
    return 0;
}
