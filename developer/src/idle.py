"""How long the player has done nothing in the game: the time since the last key or movement of the mouse, as Windows tells it, and whether the game is in front.
Which key it was is not known here, and nothing of the game is read."""
import ctypes
import time
from ctypes import wintypes

NOW = 2.5       # s: that recent is now


class Last(ctypes.Structure):
    _fields_ = [('size', wintypes.UINT), ('at', wintypes.DWORD)]


class Pad(ctypes.Structure):
    _fields_ = [('packet', wintypes.DWORD), ('state', ctypes.c_byte * 12)]


class Hands:
    def __init__(self, in_front):
        """in_front(): whether the game is the window in front"""
        self.in_front, self.seen, self.pads = in_front, time.monotonic(), {}
        try:
            self.user, self.kernel = ctypes.windll.user32, ctypes.windll.kernel32
            self.kernel.GetTickCount.restype = wintypes.DWORD
        except AttributeError:
            self.user = None
        try:
            self.xinput = ctypes.windll.xinput1_4
        except (AttributeError, OSError):
            self.xinput = None

    def still(self):
        """s since the last key or mouse on this computer"""
        l = Last(ctypes.sizeof(Last), 0)
        return ((self.kernel.GetTickCount() - l.at) & 0xffffffff) / 1000 if self.user.GetLastInputInfo(ctypes.byref(l)) else 0

    def pad(self):
        """Something moved on a gamepad since the last look"""
        moved = False
        for i in range(4 if self.xinput else 0):
            p = Pad()
            if self.xinput.XInputGetState(i, ctypes.byref(p)) == 0:
                moved |= self.pads.get(i, p.packet) != p.packet
                self.pads[i] = p.packet
        return moved

    def away(self):
        """s since the player did something in the game"""
        t = time.monotonic()
        if not self.user or self.in_front() and (self.still() < NOW or self.pad()):
            self.seen = t
        return t - self.seen
