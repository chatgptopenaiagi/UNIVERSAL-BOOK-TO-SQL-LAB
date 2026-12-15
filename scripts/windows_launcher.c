#define UNICODE
#define _UNICODE
#include <windows.h>
#include <wchar.h>

/* Python and the application live beside this relocatable Windows launcher. */
int WINAPI wWinMain(HINSTANCE instance, HINSTANCE previous, PWSTR args, int show) {
    wchar_t exe[32768], cmd[32768];
    DWORD size = GetModuleFileNameW(NULL, exe, ARRAYSIZE(exe));
    if (!size || size >= ARRAYSIZE(exe)) return 1;
    wchar_t *slash = wcsrchr(exe, L'\\');
    if (!slash) return 1;
    slash[1] = L'\0';
    if (wcscat_s(exe, ARRAYSIZE(exe), L"runtime\\pythonw.exe") ||
        swprintf_s(cmd, ARRAYSIZE(cmd), L"\"%ls\" -I -m booklab gui", exe) < 0) return 1;
    STARTUPINFOW startup = { sizeof(startup) };
    PROCESS_INFORMATION process = { 0 };
    if (!CreateProcessW(exe, cmd, NULL, NULL, FALSE, 0, NULL, NULL, &startup, &process)) {
        MessageBoxW(NULL, L"Extract the complete portable ZIP before opening the laboratory.",
                    L"Universal Book to SQL Lab", MB_ICONERROR);
        return 2;
    }
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return 0;
}
