"""Cards over the game that the player can put anywhere, like the small window for playing: drag them, and under the mouse buttons come up to make them
clearer, larger, to lock them, to put them back and to turn them off. What is on a card is drawn by who shows it."""
import ctypes
import time
import tkinter as tk
from ctypes import wintypes

from PIL import ImageTk

import overlay
import theme
from pipwin import CLEAR, CTRL, SIZES, icon

ACCENT, CARD, DIM, EDGE, SOFT, TEXT = (getattr(theme.night, k) for k in ('ACCENT', 'CARD', 'DIM', 'EDGE', 'SOFT', 'TEXT'))      # dark in every look: it lies over the game

LOW, WIDE, ROOM = 34, 250, 185      # px: height of the buttons, the least width that has room for them, and room for words beside them
SNAP = 18       # px: a bar that is let go this near to the edge of a screen goes to the edge
SEEN = .6       # s: the game may copy just after a short press of its keys, then the card is still seen


class Panel:
    def __init__(self, root, name, settings, save_settings, screens, off):
        """name: what it is kept under; screens: () -> [(x, y, w, h, whether it is the first)]; off: called when the player turns it off"""
        self.root, self.name, self.settings, self.save_settings, self.screens, self.off = root, name, settings, save_settings, screens, off
        self.win, self.key, self.pinned = None, None, False
        self.grip, self.near, self.held, self.since = None, False, (), 0
        self.at, self.top, self.edge, self.snap = (0, 0), 0, None, False       # at: place of the card; top: height of the buttons while they are above it; edge: its screen; snap: a bar

    # ---- how the player left it

    def saved(self):
        all_ = self.settings().get('panels')
        s = all_.get(self.name) if isinstance(all_, dict) else None
        s = s if isinstance(s, dict) else {}
        number = lambda k, usual: s[k] if isinstance(s.get(k), (int, float)) and not isinstance(s.get(k), bool) else usual
        return {'x': number('x', None), 'y': number('y', None), 'alpha': min(CLEAR[1], max(CLEAR[0], number('alpha', .95))), 'size': min(len(SIZES) - 1, max(0, int(number('size', 2)))), 'lock': s.get('lock') is True}

    def keep(self, **new):
        self.now = {**self.now, **new}
        all_ = self.settings().get('panels')
        self.save_settings(panels={**(all_ if isinstance(all_, dict) else {}), self.name: self.now})

    # ---- shown and gone

    def show(self, key, draw, home, base=1, held=()):
        """key: tells whether something is new; draw: (canvas, scale) -> (w, h), draws it from the top left; home: (w, h) -> place on the screen while the
        player has not moved it; base: scale for this screen; held: codes of keys, it goes when none is down any more"""
        if self.pinned and key != 'sample':
            return
        self.held, self.since = tuple(held), time.monotonic()
        if self.win and (key, base) == self.key:
            self.home = home
            if not self.grip and self.now['x'] is None:
                self.place()
            return
        self.key, self.draw, self.home, self.base = (key, base), draw, home, base
        if not self.win:
            self.open()
        self.fill(True)
        self.place()
        self.win.deiconify()
        self.win.lift()

    def hide(self):
        """Not while the player is busy with it."""
        if self.win and not self.pinned and not self.grip and not self.near:
            self.close()

    def close(self):
        if self.win:
            self.win.destroy()
        self.win, self.key, self.grip, self.near, self.top = None, None, None, False, 0

    def pin(self, on, *a, **k):
        """Shows an example until it is told to go, for the player to put it in its place."""
        if on:
            self.close()
            self.pinned = True
            self.show('sample', *a, **k)
        else:
            self.pinned = False
            self.close()

    def open(self):
        self.now = self.saved()
        w = self.win = tk.Toplevel(self.root, bg=EDGE)
        w.withdraw()
        w.overrideredirect(True)
        w.attributes('-topmost', True, '-alpha', self.now['alpha'])
        self.page = tk.Canvas(w, bg=CARD, highlightthickness=0, cursor='fleur')
        self.page.pack(padx=1, pady=1)
        self.page.bind('<ButtonPress-1>', self.press)
        self.page.bind('<B1-Motion>', self.drag)
        self.page.bind('<ButtonRelease-1>', self.drop)
        w.on_wheel = lambda e=None: e and self.fade(.1 if e.delta > 0 else -.1)
        w.bind('<MouseWheel>', w.on_wheel)
        self.icons, self.drawn, self.point, self.through, self.hint = {}, None, None, None, False
        w.update_idletasks()
        self.handle = overlay.user32.GetAncestor(w.winfo_id(), 2)
        overlay.user32.SetWindowDisplayAffinity(wintypes.HWND(self.handle), 0x11)       # the program looks at the screen: not at this
        try:        # round corners, on Windows 11
            ctypes.WinDLL('dwmapi').DwmSetWindowAttribute(wintypes.HWND(self.handle), 33, ctypes.byref(ctypes.c_int(2)), 4)
        except (AttributeError, OSError, TypeError):
            pass
        self.look(w)

    # ---- how it looks

    @property
    def k(self):
        return self.base * SIZES[self.now['size']]

    def px(self, n):
        return round(n * self.k)

    def tools(self):
        """[(picture, what it does in words, call)]"""
        return (('fade', 'จางลง', lambda: self.fade(-.1)), ('clear', 'เข้มขึ้น', lambda: self.fade(.1)), ('less', 'เล็กลง', lambda: self.grow(-1)), ('more', 'ใหญ่ขึ้น', lambda: self.grow(1)),
                ('open', 'ปลดล็อก', self.lock) if self.now['lock'] else ('lock', 'ล็อก ให้คลิกทะลุไปที่เกม', self.lock), ('home', 'กลับที่เดิม', self.back), ('close', 'ปิดการ์ดนี้ เปิดใหม่ได้ใน ⚙', self.turn_off))

    def fill(self, fresh=False):
        """Drawn again only when something is new. The buttons come below what the card says."""
        bar = self.near or self.hint or self.pinned
        key = bar, self.near, self.point, self.now['lock'], self.now['size']
        if key == self.drawn and not fresh:
            return
        self.drawn, c, px = key, self.page, self.px
        c.delete('all')
        c.spots = []        # what is drawn may put its own buttons there: (x0, y0, x1, y1, call)
        w, h = self.draw(c, self.k)
        self.w, self.h = max(w, px(WIDE + ROOM * bar)), h
        if bar:
            c.create_rectangle(0, h, self.w, h + px(LOW), fill=CARD, outline='')
            c.create_line(0, h, self.w, h, fill=EDGE)
            y = h + px(LOW) / 2
            words = self.tools()[self.point][1] if self.point is not None else None
            if self.hint and not self.near:
                c.create_text(px(12), y, text='ล็อกอยู่: กด Ctrl ค้างไว้เพื่อปรับ', fill=ACCENT, anchor='w', font=(theme.FONT, -max(9, px(13))))
            else:
                n = px(WIDE - 12) / 7
                for i, (sign, _, _) in enumerate(self.tools()):
                    on, x = i == self.point, px(6) + n * i
                    fill = theme.night.ON if on else SOFT
                    c.create_polygon(overlay.rounded(x + px(2), h + px(5), x + n - px(2), h + px(LOW - 5), px(8)), smooth=True, fill=fill, outline='')
                    c.create_image(x + n / 2, y, image=self.image(sign, 14, '#ffffff' if on else TEXT, fill))
                room = self.w - px(WIDE)
                say = words or 'ลากไปวางตรงไหนก็ได้'
                if room > px(150):
                    c.create_text(px(WIDE + 6), y, text=say, fill=ACCENT if words else DIM, anchor='w', font=(theme.FONT, -max(9, px(12))))
        top = px(LOW) if bar and self.edge and self.at[1] + h + px(LOW) > self.edge[1] + self.edge[3] else 0      # no room below: above
        if top:
            c.addtag_all('all_')
            c.addtag_enclosed('tools', -9999, h - 1, 9999, h + px(LOW) + 2)
            c.move('all_', 0, top)
            c.move('tools', 0, -h - top)
            c.create_rectangle(0, 0, self.w, top, fill=CARD, outline='', tags='under')
            c.tag_lower('under')
            c.create_line(0, top, self.w, top, fill=EDGE)
        c.configure(width=self.w, height=h + (px(LOW) if bar else 0))
        if top != self.top:
            self.top = top
            self.put()

    def image(self, name, size, colour, back):
        key = name, self.px(size), colour, back
        if key not in self.icons:
            self.icons[key] = ImageTk.PhotoImage(icon(name, self.px(size), colour, back), master=self.page)
        return self.icons[key]

    def put(self):
        self.win.geometry(f'+{round(self.at[0])}+{round(self.at[1] - self.top)}')

    def screen_at(self, x, y):
        found = [s[:4] for s in self.screens()] or [(0, 0, 1920, 1040)]
        return next((s for s in found if s[0] <= x < s[0] + s[2] and s[1] <= y < s[1] + s[3]), found[0])

    def screen_of(self, x, y):
        return self.screen_at(x + self.w / 2, y + self.h / 2)

    def place(self):
        """Where the player left it, moved onto a screen when that is gone; else where it belongs."""
        x, y = self.now['x'], self.now['y']
        if x is None or y is None:
            x, y = self.home(self.w, self.h)
        a, b, c, d = self.edge = self.screen_of(x, y)
        self.at = max(a, min(x, a + c - self.w - 2)), max(b, min(y, b + d - self.h - 2))       # 2: its border
        self.put()

    # ---- the mouse

    def look(self, win):
        """Ten times a second, for as long as it is open."""
        if win is not self.win or not win.winfo_exists():
            return
        x, y = win.winfo_pointerx() - win.winfo_x(), win.winfo_pointery() - win.winfo_y()
        over = 0 <= x < win.winfo_width() and 0 <= y < win.winfo_height()
        free = not self.now['lock'] or over and overlay.down(CTRL)
        if free == self.through or self.through is None:        # locked: clicks go to the game under it, until Ctrl is held over it
            self.through = not free
            u, h = overlay.user32, self.handle
            style = u.GetWindowLongPtrW(h, -20) | 0x80000 | 0x80 | 0x08000000       # never takes the focus from the game
            u.SetWindowLongPtrW(h, -20, style & ~0x20 if free else style | 0x20)
        if self.drawn:
            self.near, self.hint = bool(self.grip) or over and free, over and not free
            self.point = self.tool_at(x, y) if self.near and not self.grip else None
            self.fill()
        if self.held and not self.near and not self.pinned and time.monotonic() - self.since > SEEN and not any(overlay.down(c) for c in self.held):
            return self.close()
        win.after(100 if not self.held else 40, lambda: self.look(win))

    def tool_at(self, x, y):
        n = int((x - self.px(6)) // (self.px(WIDE - 12) / 7))
        return n if (y < self.top if self.top else y >= self.h) and 0 <= n < 7 else None

    def press(self, e):
        n = self.tool_at(e.x, e.y) if self.near else None
        if n is not None:
            self.win.after_idle(self.tools()[n][2])     # it may take this window away
            return
        for x0, y0, x1, y1, call in self.page.spots:
            if x0 <= e.x < x1 and y0 <= e.y - self.top < y1:
                self.win.after_idle(call)
                return
        self.grip = e.x_root - self.at[0], e.y_root - self.at[1]

    def drag(self, e):
        if self.grip:
            self.at = e.x_root - self.grip[0], e.y_root - self.grip[1]
            self.put()

    def drop(self, _):
        if self.grip:
            self.grip = None
            (x, y), (a, b, c, d) = self.at, self.screen_of(*self.at)
            if self.snap:
                x, y = (near if abs(v - near) < SNAP else far if abs(v - far) < SNAP else v for v, near, far in ((x, a, a + c - self.w - 2), (y, b, b + d - self.h - 2)))
            self.at, self.edge = (x, y), (a, b, c, d)
            self.put()
            self.keep(x=round(x), y=round(y))
            self.fill(True)

    # ---- the buttons

    def fade(self, by):
        a = round(min(CLEAR[1], max(CLEAR[0], self.now['alpha'] + by)), 2)
        self.win.attributes('-alpha', a)
        self.keep(alpha=a)

    def grow(self, by):
        n = min(len(SIZES) - 1, max(0, self.now['size'] + by))
        if n != self.now['size']:
            self.keep(size=n)
            self.fill(True)
            if self.now['x'] is None:
                self.place()

    def lock(self):
        self.keep(lock=not self.now['lock'])
        self.fill(True)

    def back(self):
        self.keep(x=None, y=None)
        self.place()

    def turn_off(self):
        self.pinned = False
        self.close()
        self.off()


def lines(what):
    """draw for Panel.show() of lines of [(text, colour, bold)], the first one larger"""
    def draw(c, k):
        px, wide, y = lambda n: round(n * k), 0, round(14 * k)
        for i, line in enumerate(what):
            size, x = px(22 if not i else 16), px(18)
            y += size * .75
            for text, colour, bold in line:
                x = c.bbox(c.create_text(x, y, text=text, anchor='w', fill=theme.dark(colour), font=(theme.FONT, -max(9, size), 'bold' if bold else 'normal')))[2]
            y += size * .75 + px(3)
            wide = max(wide, x)
        return wide + px(18), round(y + px(10))
    return draw
