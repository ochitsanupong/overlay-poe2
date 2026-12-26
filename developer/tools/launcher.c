// Starts the program from its source in the folder "developer" beside this file, without a console window.
// The first time (no Python environment yet) it runs run.bat, which makes one.
#include <windows.h>
#include <wchar.h>
static wchar_t dir[2000], py[2100], ok[2100], app[2100], cmd[4400], dev[2100];
static int has(const wchar_t *p) { return GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES; }
int WINAPI wWinMain(HINSTANCE a, HINSTANCE b, LPWSTR c, int d) {
    DWORD n = GetModuleFileNameW(NULL, dir, 2000);
    if (!n || n >= 2000) return 1;
    *wcsrchr(dir, L'\\') = 0;
    swprintf(dev, 2100, L"%ls\\developer", dir);
    swprintf(py, 2100, L"%ls\\.venv\\Scripts\\pythonw.exe", dev);
    swprintf(ok, 2100, L"%ls\\.venv\\ok", dev);
    swprintf(app, 2100, L"%ls\\src\\app.py", dev);
    if (!has(app)) {
        MessageBoxW(NULL, L"ไม่พบโฟลเดอร์ developer\nไฟล์นี้ต้องอยู่ในโฟลเดอร์ priceoverlay-custom ข้าง run.bat", L"Price Overlay", MB_ICONERROR);
        return 1;
    }
    STARTUPINFOW s = {sizeof s};
    PROCESS_INFORMATION p;
    int ready = has(py) && has(ok);
    if (ready) swprintf(cmd, 4400, L"\"%ls\" \"%ls\"", py, app);
    else swprintf(cmd, 4400, L"cmd.exe /c \"\"%ls\\run.bat\"\"", dir);
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, ready ? dev : dir, &s, &p)) {
        MessageBoxW(NULL, L"เปิดไม่ได้ ลองดับเบิลคลิก run.bat", L"Price Overlay", MB_ICONERROR);
        return 1;
    }
    return 0;
}
