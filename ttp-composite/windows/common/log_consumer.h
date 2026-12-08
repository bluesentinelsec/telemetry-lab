#pragma once
#include <stdio.h>
#include <string.h>
#include <wchar.h>
#include <process.h>

/* Sysmon sometimes misreports this consumer's creation as a second filter event, and the
   attempt is then rejected and retried after a reboot. That is a sensor fault, not a defect
   here: see "Known sensor fault: misreported WMI events" in harness/README.md. */
/* Only the hexadecimal attempt ID and a fixed filename marker enter the log-only schema. */
static int register_log_consumer(const wchar_t *id, const char *marker) {
    char token[33];
    if (wcslen(id) != 32) return 2;
    for (size_t i = 0; i < 32; i++) {
        if (!wcschr(L"0123456789abcdef", id[i])) return 2;
        token[i] = (char)id[i];
    }
    token[32] = 0;
    FILE *source = fopen("C:\\lab\\study-probes\\log-consumer.mof", "rb");
    if (!source) return 1;
    FILE *output = fopen("consumer.mof", "wb");
    if (!output) { fclose(source); return 1; }
    char line[512];
    while (fgets(line, sizeof(line), source)) {
        for (const char *at = line; *at;) {
            if (strncmp(at, "TOKEN", 5) == 0) { fputs(token, output); at += 5; }
            else if (strncmp(at, "MARKER", 6) == 0) { fputs(marker, output); at += 6; }
            else { fputc(*at, output); at++; }
        }
    }
    int failed = ferror(source) || ferror(output);
    fclose(source);
    if (fclose(output) || failed) return 1;
    const wchar_t *compiler = L"C:\\Windows\\System32\\wbem\\mofcomp.exe";
    return _wspawnl(_P_WAIT, compiler, compiler, L"consumer.mof", (const wchar_t *)0) == 0 ? 0 : 1;
}
