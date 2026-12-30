"""Soft changes of a part of the window. A window of its own lies over that part and goes from the old picture to the new one, while the program changes what
is under it. It is drawn by a thread of its own, so it stays smooth however long the program takes. Where anything of this does not work, the change just happens."""
import ctypes
import threading
import time

import cv2
import numpy as np

import logo
import theme

FADE, LAST, LATE = .16, .1, .12       # s: to a picture that was kept; to the page as it is now; until the logo comes up
P, U32 = ctypes.c_void_p, ctypes.c_uint32


def GROUND():
    return [int(theme.BG[i:i + 2], 16) for i in (5, 3, 1)]


class Win:
    """The few calls into Windows"""

    def __init__(self):
        u, g = self.u, self.g = ctypes.WinDLL('user32'), ctypes.WinDLL('gdi32')
        self.dwm = ctypes.WinDLL('dwmapi')
        for f in (u.GetWindowDC, u.CreateWindowExW, u.GetWindow, g.CreateCompatibleDC, g.CreateDIBSection, g.SelectObject):
            f.restype = P

    def picture(self, w, h):
        """(dc, its bitmap, the pixels of it as an array: rows, columns, BGRX)"""
        head = (U32 * 11)(40, w, U32(-h).value, 1 | 32 << 16)
        at = P()
        bmp = P(self.g.CreateDIBSection(None, head, 0, ctypes.byref(at), None, 0))
        if not at.value:
            raise OSError('no memory for a picture')
        dc = P(self.g.CreateCompatibleDC(None))
        self.g.SelectObject(dc, bmp)
        return dc, bmp, np.frombuffer((ctypes.c_ubyte * (w * h * 4)).from_address(at.value), np.uint8).reshape(h, w, 4)

    def snap(self, x, y, w, h, window):
        """How a part of this program's own window looks, also where another one lies over it. Never of the screen: GGG allows one look at that for a key press."""
        r = (ctypes.c_long * 4)()
        self.u.GetWindowRect(P(window), r)
        x, y = x - r[0], y - r[1]
        src = P(self.u.GetWindowDC(P(window)))
        dc, bmp, pixels = self.picture(w, h)
        try:
            self.g.BitBlt(dc, 0, 0, w, h, src, x, y, 0x00CC0020)
            self.g.GdiFlush()
            out = pixels.copy()
        finally:
            self.g.DeleteDC(dc)
            self.g.DeleteObject(bmp)
            self.u.ReleaseDC(P(window), src)
        out[:, :, 3] = 255
        return out


class Curtain(threading.Thread):
    """The window over it. Main thread: up(), to(), away()."""

    def __init__(self, win):
        super().__init__(daemon=True)
        self.win, self.id, self.job, self.ready, self.failed = win, None, None, threading.Event(), False
        o = np.asarray(logo.ring(72))[:, :, [2, 1, 0, 3]].copy()
        self.o = np.zeros((76, 76, 4), np.uint8)
        self.o[2:74, 2:74] = o
        self.start()
        self.ready.wait(1)

    def up(self, rect, old, hold, over, bare=None):
        """Lies there, looking like `old`, when this returns True."""
        job = self.job = type('Job', (), {})()
        job.rect, job.old, job.goal, job.wait, job.shown, job.off, job.began = rect, old, None, False, threading.Event(), False, time.perf_counter()
        job.till, job.over, job.bare = job.began + hold, over, bare
        self.win.u.PostThreadMessageW(self.id, 0x8000, None, None)
        return job.shown.wait(.15) and not self.failed

    def run(self):
        u, msg = self.win.u, (ctypes.c_ubyte * 64)()
        self.id = ctypes.WinDLL('kernel32').GetCurrentThreadId()
        # layered, click-through, not on the taskbar, never takes the focus
        self.h = P(u.CreateWindowExW(0x80000 | 0x20 | 0x80 | 0x08000000, 'STATIC', None, 0x80000000, 0, 0, 1, 1, None, None, None, None))
        u.PeekMessageW(msg, None, 0, 0, 0)      # makes the queue of this thread
        self.ready.set()
        while u.GetMessageW(msg, None, 0, 0) > 0:
            job = self.job
            if job and not job.shown.is_set():
                try:
                    self.play(job)
                except Exception as e:
                    print('no soft change:', repr(e))
                    self.failed = True
                    job.shown.set()
                u.ShowWindow(self.h, 0)
            u.DispatchMessageW(msg)

    def play(self, job):
        x, y, w, h = job.rect
        dc, bmp, seen = self.win.picture(w, h)
        spot = (ctypes.c_long * 2)(x, y), (ctypes.c_long * 2)(w, h), (ctypes.c_long * 2)(0, 0)

        def show():
            if not self.win.u.UpdateLayeredWindow(self.h, None, spot[0], spot[1], dc, spot[2], 0, None, 4):
                raise OSError('not drawn')
        try:
            now = job.old.copy()
            np.copyto(seen, now)
            show()
            u = self.win.u
            u.ShowWindow(self.h, 4)
            u.SetWindowPos(self.h, P(u.GetWindow(P(job.over), 3)), 0, 0, 0, 0, 0x1 | 0x2 | 0x10 | 0x40)
            job.shown.set()
            goal, src, began, dark = None, now, 0, None
            while not job.off and (t := time.perf_counter()) < job.till:
                before = u.GetWindow(P(job.over), 3)        # the program came up over it: back to right on top of that, and under all else
                if before != self.h.value:
                    u.SetWindowPos(self.h, P(before), 0, 0, 0, 0, 0x1 | 0x2 | 0x10)
                if job.goal is not goal:
                    goal, src, began, dark = job.goal, seen.copy(), t, None
                elif not goal and job.wait and dark is None and t - job.began > LATE:
                    dark, src, began = np.full_like(now, 255), seen.copy(), t
                    dark[:, :, :3] = job.bare if job.bare is not None else GROUND()
                if goal or dark is not None:
                    k = min(1, (t - began) / (goal[1] if goal else .1))
                    soft = k * k * (3 - 2 * k)
                    cv2.addWeighted(src, 1 - soft, goal[0] if goal else dark, soft, 0, dst=now)
                    np.copyto(seen, now)
                    if not goal:
                        self.spin(seen, t - began, soft)
                    show()
                    if k >= 1 and goal and goal[2]:
                        return
                if self.win.dwm.DwmFlush() or time.perf_counter() - t < .002:
                    time.sleep(.006)
        finally:
            job.off = True
            self.win.u.ShowWindow(self.h, 0)
            self.win.g.DeleteDC(dc)
            self.win.g.DeleteObject(bmp)

    def spin(self, on, t, soft):
        """The O of the logo, turning"""
        h, w = on.shape[:2]
        y, x = h // 2 - 38, w // 2 - 38
        if y < 0 or x < 0:
            return
        o = cv2.warpAffine(self.o, cv2.getRotationMatrix2D((37.5, 37.5), -t * 400, 1), (76, 76), flags=cv2.INTER_LINEAR)
        a = o[:, :, 3:].astype(np.float32) * (soft / 255)
        part = on[y:y + 76, x:x + 76]
        part[:, :, :3] = part[:, :, :3] * (1 - a) + o[:, :, :3] * a


class Fader:
    def __init__(self):
        self.on, self.job, self.curtain, self.win, self.root, self.kept, self.true = True, None, None, None, None, {}, False
        self.behind = None      # for a look with a picture under the pages: gives (that part of it, how much the pages cover it)

    busy = property(lambda self: self.job is not None)

    @staticmethod
    def place(area):
        return area.winfo_rootx(), area.winfo_rooty(), area.winfo_width(), area.winfo_height()

    def seen(self, rect):
        """That part of the program as the player sees it, with the picture that lies under it"""
        out = self.win.snap(*rect, window=int(self.root.wm_frame(), 16))
        self.bare = None
        under = self.behind and self.behind(rect)
        if under and out[:, :, :3].any():
            self.bare, thick = under
            see = np.all(out[:, :, :3] == GROUND(), axis=2)
            page = cv2.addWeighted(out[:, :, :3], thick, self.bare, 1 - thick, 0)
            page[see] = self.bare[see]
            out[:, :, :3] = page
        return out

    def over(self, area, change, key=None, was=None):
        """change() is what changes it. key: its name, to keep a picture of it for the next time; was: the name of what is there now."""
        up = self.cover(area, key=key, was=was)
        try:
            return change()
        finally:
            if up:
                self.uncover()

    def cover(self, area, picture=None, key=None, was=None, hold=3):
        """picture: what it is to look like at first, a PIL image, in place of how it looks. Lies there until uncover(), or `hold` s."""
        if not self.on or self.job or not area.winfo_viewable():
            return False
        self.root = area.winfo_toplevel()
        try:
            if picture is None and not self.root.focus_displayof():      # not what the player looks at
                return False
            if not self.curtain:
                self.win = Win()
                self.curtain = Curtain(self.win)
            rect = self.place(area)
            old = self.seen(rect)
            self.true = bool(old[:, :, :3].any())       # all black: Windows gives no picture of it
            if not self.true and picture is None:
                return False
            if picture is not None:
                old = np.dstack([np.asarray(picture.convert('RGB'))[:, :, ::-1], np.full(picture.size[::-1], 255, np.uint8)]).copy()
            if was:
                self.kept[was] = old
            if self.curtain.failed or not self.curtain.up(rect, old, hold, int(self.root.wm_frame(), 16), self.bare):
                return False
        except (AttributeError, KeyError, OSError, TypeError, ValueError):
            return False
        self.job, self.area, self.rect, self.key = self.curtain.job, area, rect, key
        new = self.kept.get(key)
        if new is not None and new.shape == old.shape:
            self.job.goal = new, FADE, False
        else:
            self.job.wait = bool(key)
        return True

    def uncover(self, last=LAST):
        self.last = last
        self.root.after(1, self.reveal)

    def reveal(self):
        """Lets everything be painted under it first."""
        job = self.job
        if not job:
            return
        try:
            self.root.update()
            self.root.update()
            if self.place(self.area) == self.rect and self.true:
                new = self.seen(self.rect)
                if self.key:
                    self.kept[self.key] = new
                rest = FADE - (time.perf_counter() - job.began) if job.goal else 0
                same = job.goal and float(np.mean(cv2.absdiff(new[::4, ::4], job.goal[0][::4, ::4]))) < .01
                job.goal = new, max(.03, rest) if same else self.last, True
            else:
                job.off = True
        except Exception as e:
            print('no soft change:', repr(e))
            job.off = True
        self.job = None

    def park(self):
        if self.job:
            self.job.off = True
            self.job = None
