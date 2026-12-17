/* Compiled once as C and once as C++. The CMake fixture has one numeric
 * subdirectory and one nonnumeric file, independent of the host's root. */
#include <stdio.h>
#include <string.h>

int count_entries(const char *path);
int resolve_host(const char *host);
#ifdef _WIN32
int count_processes(void);
#else
int count_processes(const char *path);
#endif

#define CHECK(expr) do { if (!(expr)) { fprintf(stderr, "Failed: %s\n", #expr); return 1; } } while (0)

int main(int argc, char **argv) {
    CHECK(argc == 2);
    if (strcmp(argv[1], "directory_enumeration") == 0) {
#ifdef __cplusplus
        CHECK(count_entries("fixture") == 2);
        CHECK(count_entries("fixture/missing") < 0);
#elif defined(_WIN32)
        /* Unlike directory_iterator, the C APIs also return . and .. */
        CHECK(count_entries("fixture\\*") == 4);
        CHECK(count_entries("fixture\\missing\\*") < 0);
#else
        CHECK(count_entries("fixture") == 4);
        CHECK(count_entries("fixture/missing") < 0);
#endif
    } else if (strcmp(argv[1], "process_enumeration") == 0) {
#ifdef _WIN32
        /* This process and CTest must both exist in the snapshot. */
        CHECK(count_processes() >= 2);
#else
        CHECK(count_processes("fixture") == 1);
        CHECK(count_processes("fixture/42") == 0);
        CHECK(count_processes("fixture/missing") < 0);
#endif
    } else if (strcmp(argv[1], "dns_lookup") == 0) {
        char invalid[257];
        memset(invalid, 'a', 256);
        invalid[256] = '\0';
        CHECK(resolve_host("localhost") == 0);
        CHECK(resolve_host(invalid) != 0);
    } else {
        return 1;
    }
    return 0;
}
