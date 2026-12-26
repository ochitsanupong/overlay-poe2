"""The small window for playing: always on top, as clear as the player likes, with only what is needed while a map runs."""
import ctypes
import tkinter as tk
from ctypes import wintypes

import overlay
import runs
import theme
from journal import clock
from runwin import cut, put
from theme import CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

SIZES = (.75, .9, 1, 1.2, 1.45, 1.75)
CLEAR = .3, 1       # least and most of its strength
CTRL = 0x11


class Pip:
    def __init__(self, root, rounds, settings, save_settings, screens):
        """screens: () -> [(x, y, w, h, whether it is the first)]"""
        self.root, self.rounds, self.settings, self.save_settings, self.screens = root, rounds, settings, save_settings, screens
        self.win, self.grip, self.near, self.through, self.away = None, None, None, None, False
        self.kept = None
        self.back = lambda: None        # opens the large view

    def turn_on(self, on=True):
        if on and not self.win:
            self.open()
            if len(self.screens()) < 2:     # the program would lie over the game
                self.away = True
                self.root.iconify()
        elif not on and self.win:
            self.close()
            if self.away and self.root.state() == 'iconic':
                self.root.deiconify()
            self.away = False

    def large(self):
        self.away = True
        self.turn_on(False)
        self.root.lift()
        self.back()

    def close(self):
        if self.win:
            self.win.destroy()
            self.win = None

    def saved(self):
        """How the player left it"""
        if self.kept:
            return self.kept
        s = self.settings().get('pip')
        s = s if isinstance(s, dict) else {}
        number = lambda k, usual: s[k] if isinstance(s.get(k), (int, float)) and not isinstance(s.get(k), bool) else usual
        self.kept = {'x': number('x', None), 'y': number('y', None), 'alpha': min(CLEAR[1], max(CLEAR[0], number('alpha', .85))), 'size': min(len(SIZES) - 1, max(0, int(number('size', 2)))), 'lock': s.get('lock') is True}
        return self.kept

    def keep(self, **new):
        self.kept = {**self.saved(), **new}
        self.save_settings(pip=self.kept)

    def open(self):
        self.close()
        s = self.saved()
        k = SIZES[s['size']]
        big, px = lambda n: max(6, round(n * k)), lambda n: round(n * k)
        w = self.win = tk.Toplevel(self.root, bg=theme.EDGE)
        w.withdraw()
        w.overrideredirect(True)
        w.attributes('-topmost', True, '-alpha', s['alpha'])
        f = tk.Frame(w, bg=CARD, padx=px(12), pady=px(7))
        f.pack(padx=1, pady=1)
        self.say = tk.Label(f, bg=CARD, fg=GOLD, font=(FONT, big(11), 'bold'), anchor='w')
        self.say.pack(fill='x')
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x')
        self.net = tk.Label(r, bg=CARD, fg=TEXT, font=(FONT, big(20), 'bold'))
        self.net.pack(side='left')
        self.sum = tk.Label(r, bg=CARD, fg=DIM, font=(FONT, big(11), 'bold'))
        self.sum.pack(side='right', padx=(px(16), 0))
        self.foot = tk.Frame(f, bg=CARD, width=px(250), height=px(26))
        self.foot.pack_propagate(False)
        self.foot.pack(fill='x')
        self.small = tk.Label(self.foot, bg=CARD, fg=DIM, font=(FONT, big(10)))
        self.small.pack(side='left')
        self.tools = tk.Frame(self.foot, bg=CARD)
        self.locker = None
        for text, call in (('จาง', lambda: self.fade(-.1)), ('เข้ม', lambda: self.fade(.1)), ('เล็ก', lambda: self.grow(-1)), ('ใหญ่', lambda: self.grow(1)), ('ปลดล็อก' if s['lock'] else 'ล็อก', self.lock), ('⤢', self.large), ('✕', lambda: self.turn_on(False))):
            b = theme.Button(self.tools, text=text, command=call, size=big(8), pady=px(3), padx=px(6), bg=SOFT, fg=TEXT, bold=False)
            b.pack(side='left', padx=(0, px(3)))
            self.locker = b if call == self.lock else self.locker
        theme.settle(f)
        for x in (w, f, self.say, r, self.net, self.sum, self.foot, self.small):
            x.bind('<ButtonPress-1>', self.press)
            x.bind('<B1-Motion>', self.drag)
            x.bind('<ButtonRelease-1>', self.drop)
        w.on_wheel = lambda e: self.fade(.1 if e.delta > 0 else -.1)
        w.bind('<MouseWheel>', w.on_wheel)
        self.near = self.through = None
        self.fill()
        w.update_idletasks()
        w.geometry('+%d+%d' % self.spot(s['x'], s['y'], w.winfo_reqwidth(), w.winfo_reqheight()))
        w.deiconify()
        w.update_idletasks()
        self.handle = overlay.user32.GetAncestor(w.winfo_id(), 2)
        overlay.user32.SetWindowDisplayAffinity(wintypes.HWND(self.handle), 0x11)       # the program looks at the screen: not at this
        try:        # round corners, on Windows 11
            ctypes.WinDLL('dwmapi').DwmSetWindowAttribute(wintypes.HWND(self.handle), 33, ctypes.byref(ctypes.c_int(2)), 4)
        except (AttributeError, OSError, TypeError):
            pass
        self.look(w)

    def spot(self, x, y, w, h):
        """Where it was left, moved onto a screen when that is gone; at first at the left of the game's screen."""
        found = [s[:4] for s in self.screens()] or [(0, 0, 1920, 1040)]
        first = next((s[:4] for s in self.screens() if s[4]), found[0])
        if x is None or y is None:
            return first[0] + 20, first[1] + round(first[3] * .3)
        a, b, c, d = next((s for s in found if s[0] <= x + w / 2 < s[0] + s[2] and s[1] <= y + h / 2 < s[1] + s[3]), first)
        return round(max(a, min(x, a + c - w))), round(max(b, min(y, b + d - h)))

    # ---- what it shows

    def look(self, win):
        """Five times a second, for as long as it is open."""
        if win is not self.win or not win.winfo_exists():
            return
        self.fill()
        x, y = win.winfo_pointerx() - win.winfo_x(), win.winfo_pointery() - win.winfo_y()
        over = 0 <= x < win.winfo_width() and 0 <= y < win.winfo_height()
        locked = self.saved()['lock']
        free = not locked or over and overlay.down(CTRL)
        if free == self.through or self.through is None:        # locked: clicks go to the game under it, until Ctrl is held over it
            self.through = not free
            u, h = overlay.user32, self.handle
            style = u.GetWindowLongPtrW(h, -20) | 0x80000 | 0x80 | 0x08000000       # never takes the focus from the game
            u.SetWindowLongPtrW(h, -20, style & ~0x20 if free else style | 0x20)
        near = bool(self.grip) or over and free
        if near != self.near:
            self.near = near
            (self.small if near else self.tools).pack_forget()
            (self.tools if near else self.small).pack(side='left')
        win.after(200, lambda: self.look(win))

    def fill(self):
        x, n = self.rounds, self.rounds.now
        text, colour = x.advice() if n else ('รอเปิดเกม' if not x.playing() else 'ยังไม่ได้บันทึก', DIM)
        if n and not n['going']:
            text = '❚❚ พักอยู่ ไม่นับของและเวลา'
        put(self.say, cut(' '.join(text.split()), 48), colour)
        r, got = x.store.live if n else None, x.store.session() if n else []
        t = runs.total(got) if got else None
        put(self.net, x.signed(r.net) if r else '–', DIM if not r else GREEN if r.net >= 0 else RED)
        put(self.sum, f'รวม {x.signed(t.net)}' if t else '', DIM)
        put(self.small, f'{clock(r.d["time"])} · {t.d["count"]} แมพ' + (' · ล็อกอยู่: กด Ctrl ค้างแล้วชี้' if self.saved()['lock'] else '' if x.by_itself else ' · ' + cut(x.title(n), 24)) if r and t else '' if not n or x.by_itself else cut(x.title(n), 34))

    # ---- what the player does with it

    def press(self, e):
        self.grip = e.x_root - self.win.winfo_x(), e.y_root - self.win.winfo_y()

    def drag(self, e):
        if self.grip:
            self.win.geometry(f'+{e.x_root - self.grip[0]}+{e.y_root - self.grip[1]}')

    def drop(self, _):
        if self.grip:
            self.grip = None
            self.keep(x=self.win.winfo_x(), y=self.win.winfo_y())

    def fade(self, by):
        a = round(min(CLEAR[1], max(CLEAR[0], self.saved()['alpha'] + by)), 2)
        self.win.attributes('-alpha', a)
        self.keep(alpha=a)

    def grow(self, by):
        n = min(len(SIZES) - 1, max(0, self.saved()['size'] + by))
        if n != self.saved()['size']:
            self.keep(size=n, x=self.win.winfo_x(), y=self.win.winfo_y())
            self.win.after_idle(self.open)

    def lock(self):
        self.keep(lock=not self.saved()['lock'])
        self.locker.configure(text='ปลดล็อก' if self.saved()['lock'] else 'ล็อก')
        self.fill()
