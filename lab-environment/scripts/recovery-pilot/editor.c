#define _WIN32_WINNT 0x0600
#include <windows.h>
#include <stdio.h>
#include <string.h>

/* The two launches have separate, newly created working directories. */
static int write_marker(const char *path, const char *message) {
    FILE *file = fopen(path, "w");
    if (!file) return 0;
    int ok = fprintf(file, "%lu %s\n", (unsigned long)GetCurrentProcessId(), message) > 0;
    return fclose(file) == 0 && ok;
}

static DWORD CALLBACK save_document(void *unused) {
    BOOL cancelled = FALSE;
    (void)unused;
    BOOL saved = SUCCEEDED(ApplicationRecoveryInProgress(&cancelled)) && !cancelled &&
                 write_marker("document.txt", "recovered");
    ApplicationRecoveryFinished(saved);
    return 0;
}

int main(void) {
    if (FAILED(RegisterApplicationRecoveryCallback(save_document, NULL, 5000, 0))) return 2;
    if (!write_marker("ready.txt", "registered")) return 3;
    for (unsigned i = 0; i < 1200; ++i) {
        FILE *request = fopen("request.txt", "r");
        if (request) {
            char action[20] = {0};
            int read = fscanf(request, "%19s", action);
            fclose(request);
            if (read == 1 && strcmp(action, "close") == 0)
                return write_marker("document.txt", "closed") ? 0 : 4;
            if (read == 1 && strcmp(action, "recover") == 0) {
                /* A software exception in this process, after registration. */
                RaiseException(0xE0000103u, EXCEPTION_NONCONTINUABLE, 0, NULL);
                return 5;
            }
        }
        Sleep(100);
    }
    return 6;
}
