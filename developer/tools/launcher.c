// Starts the program from its source in the folder "developer" beside this file, without a console window.
// The first time it runs developer\tools\setup.bat, which puts Python in developer\python, and shows how far that is.
// Built with: zig cc -target x86_64-windows-gnu -municode -Os -s launcher.c l.res -lgdi32 -Wl,--subsystem,windows
#include <windows.h>
#include <wchar.h>
#include <stdio.h>
#include <string.h>
#define NAME L"Overlay POE2 By CO2 Dev"
#define T(th, en) (thai() ? th : en)
#define P 2400
/* the same choice as usual() of tongue.py */
static int thai(void) {
    return (GetUserDefaultUILanguage() & 0xffff) == 0x41E || (GetUserDefaultLCID() & 0xffff) == 0x41E;
}

static wchar_t dir[2000], dev[P], app[P], step_file[P], log_file[P], cmd[2 * P + 200];
static HANDLE work;
static HWND win;
static int step, tick, wide, high, failed;
static double dpi = 1;

static int has(const wchar_t *p) { return GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES; }

static int in_dev(const wchar_t *name) {
    static wchar_t p[P];
    swprintf(p, P, L"%ls\\%ls", dev, name);
    return has(p);
}

// the Python that an environment was made from may be gone
static int alive(void) {
    static wchar_t p[P], home[P];
    char text[4000] = {0}, *h, *e;
    swprintf(p, P, L"%ls\\.venv\\pyvenv.cfg", dev);
    FILE *f = _wfopen(p, L"rb");
    if (!f) return 0;
    fread(text, 1, sizeof text - 1, f);
    fclose(f);
    if (!(h = strstr(text, "home = "))) return 1;
    h += 7;
    if ((e = strpbrk(h, "\r\n"))) *e = 0;
    MultiByteToWideChar(CP_UTF8, 0, h, -1, home, P - 20);
    wcscat(home, L"\\python.exe");
    return has(home);
}

static int start(void) {
    const wchar_t *py = in_dev(L".venv\\ok") && in_dev(L".venv\\Scripts\\pythonw.exe") && alive() ? L".venv\\Scripts\\pythonw.exe"
                      : in_dev(L"python\\ok") && in_dev(L"python\\pythonw.exe") ? L"python\\pythonw.exe" : NULL;
    if (!py) return 0;
    STARTUPINFOW s = {sizeof s};
    PROCESS_INFORMATION p;
    swprintf(cmd, 2 * P + 200, L"\"%ls\\%ls\" \"%ls\"", dev, py, app);
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, 0, NULL, dev, &s, &p)) return 0;
    return 1;
}

static int setup(void) {
    STARTUPINFOW s = {sizeof s};
    PROCESS_INFORMATION p;
    DeleteFileW(step_file);
    step = failed = 0;
    swprintf(cmd, 2 * P + 200, L"cmd.exe /c \"\"%ls\\tools\\setup.bat\" > \"%ls\" 2>&1\"", dev, log_file);
    if (!CreateProcessW(NULL, cmd, NULL, NULL, FALSE, CREATE_NO_WINDOW, NULL, dev, &s, &p)) return 0;
    CloseHandle(p.hThread);
    work = p.hProcess;
    return 1;
}

static void text(HDC dc, int y, int size, int bold, COLORREF c, const wchar_t *t) {
    HFONT f = CreateFontW(-(int)(size * dpi), 0, 0, 0, bold ? 700 : 400, 0, 0, 0, DEFAULT_CHARSET, 0, 0, CLEARTYPE_QUALITY, 0, L"Leelawadee UI");
    HGDIOBJ old = SelectObject(dc, f);
    RECT r = {(int)(32 * dpi), (int)(y * dpi), wide - (int)(32 * dpi), high};
    SetTextColor(dc, c);
    DrawTextW(dc, t, -1, &r, DT_LEFT | DT_WORDBREAK | DT_NOPREFIX);
    DeleteObject(SelectObject(dc, old));
}

static void bar(HDC dc, int x, int w, COLORREF c) {
    HBRUSH b = CreateSolidBrush(c);
    HGDIOBJ ob = SelectObject(dc, b), op = SelectObject(dc, GetStockObject(NULL_PEN));
    int h = (int)(12 * dpi), y = (int)(122 * dpi);
    RoundRect(dc, x, y, x + w + 1, y + h + 1, h, h);
    SelectObject(dc, op);
    DeleteObject(SelectObject(dc, ob));
}

static void paint(void) {
    const wchar_t *say[] = {T(L"กำลังเตรียม…", L"Preparing…"), T(L"1/3  กำลังดาวน์โหลด Python จาก python.org", L"1/3  Downloading Python from python.org"), T(L"2/3  กำลังตรวจและแตกไฟล์", L"2/3  Checking and unpacking"), T(L"3/3  กำลังติดตั้งส่วนประกอบ", L"3/3  Installing the parts"), T(L"เสร็จแล้ว กำลังเปิดโปรแกรม", L"Done, opening the program")};
    PAINTSTRUCT ps;
    HDC real = BeginPaint(win, &ps), dc = CreateCompatibleDC(real);
    HBITMAP bmp = CreateCompatibleBitmap(real, wide, high);
    HGDIOBJ old = SelectObject(dc, bmp);
    RECT r = {0, 0, wide, high};
    HBRUSH back = CreateSolidBrush(RGB(14, 14, 17));
    FillRect(dc, &r, back);
    DeleteObject(back);
    SetBkMode(dc, TRANSPARENT);
    text(dc, 26, 24, 1, RGB(255, 200, 87), NAME);
    text(dc, 76, 18, 0, RGB(235, 229, 247), say[step]);
    int x = (int)(32 * dpi), w = wide - 2 * x, part = w / 3;
    bar(dc, x, w, RGB(39, 38, 49));
    if (step > 1) bar(dc, x, part * (step > 3 ? 3 : step - 1), RGB(155, 109, 255));
    if (step < 4) {     // moves while it works
        int from = x + (step ? step - 1 : 0) * part, go = part - w / 9;
        int at = tick * 4 % (2 * go);
        bar(dc, from + (at < go ? at : 2 * go - at), w / 9, RGB(110, 57, 247));
    }
    text(dc, 150, 15, 0, RGB(165, 159, 180), T(L"ทำครั้งแรกครั้งเดียว อาจใช้เวลาหลายนาที แล้วแต่ความเร็วเน็ต\nทุกอย่างอยู่ในโฟลเดอร์นี้ ไม่ลงอะไรเพิ่มใน Windows", L"Only the first time. It may take some minutes, depending on your internet\nEverything stays in this folder, nothing is added to Windows"));
    BitBlt(real, 0, 0, wide, high, dc, 0, 0, SRCCOPY);
    DeleteObject(SelectObject(dc, old));
    DeleteDC(dc);
    EndPaint(win, &ps);
}

static void look(void) {
    FILE *f = _wfopen(step_file, L"rb");
    if (f) {
        int c = fgetc(f);
        fclose(f);
        if (c >= '1' && c <= '4') step = c - '0';
    }
    if (work && WaitForSingleObject(work, 0) == WAIT_OBJECT_0) {
        CloseHandle(work);
        work = NULL;
        DeleteFileW(step_file);
        if (start()) {
            DeleteFileW(log_file);
            DestroyWindow(win);
            return;
        }
        KillTimer(win, 1);
        if (MessageBoxW(win, T(L"ติดตั้งไม่สำเร็จ\n\nเช็กอินเทอร์เน็ต แล้วกด Retry เพื่อลองใหม่\nถ้ายังไม่ได้ ส่งไฟล์ developer\\setup.log ให้คนที่ให้โปรแกรมนี้มา", L"The setup did not finish\n\nCheck the internet and press Retry\nIf it still fails, send the file developer\\setup.log to the person who gave you this program"), NAME, MB_RETRYCANCEL | MB_ICONWARNING) == IDRETRY && setup())
            SetTimer(win, 1, 40, NULL);
        else
            DestroyWindow(win);
    }
}

static LRESULT CALLBACK proc(HWND h, UINT m, WPARAM a, LPARAM b) {
    if (m == WM_PAINT) { paint(); return 0; }
    if (m == WM_ERASEBKGND) return 1;
    if (m == WM_TIMER) {
        tick++;
        if (tick % 5 == 0) look();
        if (IsWindow(h)) InvalidateRect(h, NULL, FALSE);
        return 0;
    }
    if (m == WM_CLOSE && work && MessageBoxW(h, T(L"ยังติดตั้งไม่เสร็จ จะซ่อนหน้าต่างนี้ไหม\nการติดตั้งทำต่อจนเสร็จ แล้วเปิดโปรแกรมนี้อีกครั้ง", L"The setup is not finished. Hide this window?\nIt goes on by itself; open the program again afterwards"), NAME, MB_YESNO) != IDYES) return 0;
    if (m == WM_DESTROY) { PostQuitMessage(0); return 0; }
    return DefWindowProcW(h, m, a, b);
}

int WINAPI wWinMain(HINSTANCE a, HINSTANCE b, LPWSTR c, int d) {
    DWORD n = GetModuleFileNameW(NULL, dir, 2000);
    if (!n || n >= 2000) return 1;
    *wcsrchr(dir, L'\\') = 0;
    swprintf(dev, P, L"%ls\\developer", dir);
    swprintf(app, P, L"%ls\\src\\app.py", dev);
    swprintf(step_file, P, L"%ls\\setup.step", dev);
    swprintf(log_file, P, L"%ls\\setup.log", dev);
    if (!has(app)) {
        MessageBoxW(NULL, T(L"ไม่พบโฟลเดอร์ developer\n\nถ้าเปิดจากในไฟล์ zip ให้แตกไฟล์ออกมาทั้งหมดก่อน (คลิกขวา > Extract All)", L"The developer folder is missing\n\nIf you opened this inside the zip file, unpack everything first (right-click > Extract All)"), NAME, MB_ICONERROR);
        return 1;
    }
    if (start()) return 0;
    CreateMutexW(NULL, FALSE, L"OverlayPOE2Setup");
    if (GetLastError() == ERROR_ALREADY_EXISTS) return 0;
    if (MessageBoxW(NULL, T(L"เปิดครั้งแรก ต้องเตรียมของก่อน\n\nจะดาวน์โหลด Python จาก python.org และส่วนประกอบมาไว้ในโฟลเดอร์นี้ ไม่ต้องลงอะไรเอง\n\nกด OK เพื่อเริ่ม", L"First start: some things are needed\n\nPython from python.org and its parts will be downloaded into this folder. You do not have to install anything\n\nPress OK to begin"), NAME, MB_OKCANCEL | MB_ICONINFORMATION) != IDOK) return 0;
    SetProcessDPIAware();
    HDC dc = GetDC(NULL);
    dpi = GetDeviceCaps(dc, LOGPIXELSX) / 96.0;
    ReleaseDC(NULL, dc);
    WNDCLASSW k = {0};
    k.lpfnWndProc = proc, k.hInstance = a, k.lpszClassName = L"OverlaySetup", k.hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW), k.hIcon = LoadIconW(a, MAKEINTRESOURCEW(1));
    RegisterClassW(&k);
    wide = (int)(560 * dpi), high = (int)(250 * dpi);
    RECT r = {0, 0, wide, high};
    DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU | WS_MINIMIZEBOX;
    AdjustWindowRect(&r, style, FALSE);
    int w = r.right - r.left, h = r.bottom - r.top;
    if (!setup()) {
        MessageBoxW(NULL, T(L"เริ่มติดตั้งไม่ได้ ลองดับเบิลคลิก run.bat", L"Could not start the setup. Try a double-click on run.bat"), NAME, MB_ICONERROR);
        return 1;
    }
    win = CreateWindowW(L"OverlaySetup", NAME, style | WS_VISIBLE, (GetSystemMetrics(SM_CXSCREEN) - w) / 2, (GetSystemMetrics(SM_CYSCREEN) - h) / 2, w, h, NULL, NULL, a, NULL);
    SetTimer(win, 1, 40, NULL);
    MSG m;
    while (GetMessageW(&m, NULL, 0, 0) > 0) {
        TranslateMessage(&m);
        DispatchMessageW(&m);
    }
    return 0;
}
