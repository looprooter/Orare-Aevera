/*
 * Phase 20.6 — minimal Windows product launcher stub.
 * Compiles to OraeAevara.exe at package build time when gcc/clang/cl is available.
 * Falls back to OraeAevara.bat when no C compiler is present.
 */
#include <windows.h>
#include <stdio.h>

static int run_launcher(void) {
    char exe_path[MAX_PATH];
    char dir[MAX_PATH];
    char cmd[MAX_PATH * 3];
    STARTUPINFOA si;
    PROCESS_INFORMATION pi;
    DWORD wait_result;

    if (!GetModuleFileNameA(NULL, exe_path, MAX_PATH)) {
        return 1;
    }
    lstrcpynA(dir, exe_path, MAX_PATH);
    for (int i = (int)lstrlenA(dir) - 1; i >= 0; --i) {
        if (dir[i] == '\\' || dir[i] == '/') {
            dir[i] = '\0';
            break;
        }
    }

    _snprintf(
        cmd,
        sizeof(cmd),
        "cmd.exe /c \"\"%s\\runtime\\python\\python.exe\" \"%s\\launcher\\orae_aevara_launcher.py\" start\"",
        dir,
        dir
    );

    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    ZeroMemory(&pi, sizeof(pi));

    if (!CreateProcessA(NULL, cmd, NULL, NULL, FALSE, CREATE_NEW_CONSOLE, NULL, dir, &si, &pi)) {
        MessageBoxA(
            NULL,
            "Could not start Orae Aevara. Try OraeAevara.bat instead.",
            "Orae Aevara",
            MB_ICONERROR | MB_OK
        );
        return 1;
    }

    CloseHandle(pi.hThread);
    wait_result = WaitForSingleObject(pi.hProcess, INFINITE);
    CloseHandle(pi.hProcess);
    return wait_result == WAIT_OBJECT_0 ? 0 : 1;
}

int WINAPI WinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance, LPSTR lpCmdLine, int nShowCmd) {
    (void)hInstance;
    (void)hPrevInstance;
    (void)lpCmdLine;
    (void)nShowCmd;
    return run_launcher();
}
