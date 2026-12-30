"""The small window for playing: always on top, as clear as the player likes, with only what is needed while a map runs:
what to do now, the profit of this map and of the round, and below it time, maps and the farm."""
import ctypes
import tkinter as tk
from ctypes import wintypes
from tkinter import font as tkfont

from PIL import Image, ImageDraw, ImageTk

import farm
import logo
import overlay
import runs
import theme
from journal import clock
from runwin import cut
from theme import FONT

ACCENT, CARD, DIM, EDGE, GOLD, GREEN, RED, SOFT, TEXT = (getattr(theme.night, k) for k in ('ACCENT', 'CARD', 'DIM', 'EDGE', 'GOLD', 'GREEN', 'RED', 'SOFT', 'TEXT'))      # dark in every look: it lies over the game

SIZES = (.75, .9, 1, 1.2, 1.45, 1.75)
CLEAR = .3, 1       # least and most of its strength
CTRL = 0x11
STEPS, EACH = 80, 60       # pictures of one turn of the logo; ms
WIDE, TOP, MIDDLE, LOW = 300, 34, 62, 32        # px at the usual size: width, and heights of the three parts
BACKS = {GOLD: '#3a2f14', GREEN: '#153d20'}     # behind the line on top


def icon(name, n, colour, back):
    """A small drawing, n px"""
    s = 8
    im = Image.new('RGB', (n * s, n * s), back)
    d, u = ImageDraw.Draw(im), n * s / 16
    line = lambda *p: d.line([v * u for v in p], fill=colour, width=round(1.6 * u), joint='curve')
    box = lambda f, *p, **k: f([v * u for v in p], **{'outline': colour, 'width': round(1.6 * u), **k})
    if name == 'time':
        box(d.ellipse, 1.5, 1.5, 14.5, 14.5)
        line(8, 4.5, 8, 8.4, 10.8, 10)
    elif name == 'maps':
        d.polygon([v * u for v in (1.5, 4, 6, 2, 10, 4, 14.5, 2, 14.5, 12, 10, 14, 6, 12, 1.5, 14)], outline=colour, width=round(1.5 * u))
        line(6, 2, 6, 12)
        line(10, 4, 10, 14)
    elif name == 'key':     # the key i
        box(d.rounded_rectangle, 1, 1, 15, 15, radius=3.4 * u, fill=colour)
        d.ellipse([v * u for v in (6.9, 3.4, 9.1, 5.6)], fill=back)
        d.rounded_rectangle([v * u for v in (7, 6.8, 9, 12.6)], radius=u * .6, fill=back)
    elif name == 'done':
        box(d.ellipse, 1, 1, 15, 15, fill=colour)
        d.line([v * u for v in (4.6, 8.3, 7, 10.7, 11.4, 5.7)], fill=back, width=round(2 * u), joint='curve')
    elif name == 'pause':
        for x in (4, 9.4):
            d.rounded_rectangle([v * u for v in (x, 3, x + 2.8, 13)], radius=u * .8, fill=colour)
    elif name == 'wait':
        for x in (2, 6.6, 11.2):
            d.ellipse([v * u for v in (x, 6.6, x + 2.8, 9.4)], fill=colour)
    elif name in ('fade', 'clear'):     # an empty or a full round
        box(d.ellipse, 2, 2, 14, 14, fill=colour if name == 'clear' else back)
        if name == 'fade':
            d.pieslice([v * u for v in (2, 2, 14, 14)], 90, 270, fill=colour)
    elif name in ('less', 'more'):
        line(3, 8, 13, 8)
        if name == 'more':
            line(8, 3, 8, 13)
    elif name in ('lock', 'open'):
        d.rounded_rectangle([v * u for v in (3, 7, 13, 14.4)], radius=1.6 * u, fill=colour)
        d.arc([v * u for v in ((5, 1.6, 11, 11) if name == 'lock' else (8.6, 1.6, 14.6, 11))], 180, 360, fill=colour, width=round(1.7 * u))
    elif name == 'home':
        line(8.6, 3.2, 4, 7.8, 8.6, 12.4)
        line(4.4, 7.8, 13.4, 7.8)
    elif name == 'large':
        line(9.4, 2.4, 13.6, 2.4, 13.6, 6.6)
        line(6.6, 13.6, 2.4, 13.6, 2.4, 9.4)
        line(13.4, 2.6, 9.2, 6.8)
        line(2.6, 13.4, 6.8, 9.2)
    elif name == 'close':
        line(3.6, 3.6, 12.4, 12.4)
        line(12.4, 3.6, 3.6, 12.4)
    return im.resize((n, n), Image.LANCZOS)


class Pip:
    def __init__(self, root, rounds, settings, save_settings, screens):
        """screens: () -> [(x, y, w, h, whether it is the first)]"""
        self.root, self.rounds, self.settings, self.save_settings, self.screens = root, rounds, settings, save_settings, screens
        self.win, self.grip, self.near, self.through, self.away = None, None, None, None, False
        self.kept = None
        self.whole = lambda: None       # opens the large view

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
        self.whole()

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
        self.k = SIZES[s['size']]
        w = self.win = tk.Toplevel(self.root, bg=EDGE)
        w.withdraw()
        w.overrideredirect(True)
        w.attributes('-topmost', True, '-alpha', s['alpha'])
        self.w, self.h = self.px(WIDE), self.px(TOP + MIDDLE + LOW)
        self.page = tk.Canvas(w, width=self.w, height=self.h, bg=CARD, highlightthickness=0, cursor='fleur')
        self.page.pack(padx=1, pady=1)
        self.icons, self.drawn, self.point = {}, None, None
        self.turned, self.back, self.ring = 0, SOFT, logo.ring(2 * self.px(21))
        self.page.bind('<ButtonPress-1>', self.press)
        self.page.bind('<B1-Motion>', self.drag)
        self.page.bind('<ButtonRelease-1>', self.drop)
        w.on_wheel = lambda e=None: e and self.fade(.1 if e.delta > 0 else -.1)
        w.bind('<MouseWheel>', w.on_wheel)
        self.near, self.through, self.hint = False, None, False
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
        if theme.fader.on:
            self.spin(w)

    def spin(self, win):
        """The O of the logo turns, for as long as it is open."""
        if win is self.win and win.winfo_exists():
            self.turned = (self.turned + 1) % STEPS
            self.page.itemconfigure('logo', image=self.sign())
            win.after(EACH, lambda: self.spin(win))

    def sign(self):
        key = 'logo', self.turned, self.back
        if key not in self.icons:
            n = self.px(21)
            o = self.ring.rotate(-360 * self.turned / STEPS, resample=Image.BICUBIC).resize((n, n), Image.LANCZOS)
            im = Image.new('RGBA', (n, n), self.back)
            im.alpha_composite(o)
            self.icons[key] = ImageTk.PhotoImage(im.convert('RGB'), master=self.page)
        return self.icons[key]

    def px(self, n):
        return round(n * self.k)

    def tools(self):
        """[(picture, what it does in words, call)] of the buttons that come up under the mouse"""
        lock = self.saved()['lock']
        return (('fade', 'จางลง', lambda: self.fade(-.1)), ('clear', 'เข้มขึ้น', lambda: self.fade(.1)), ('less', 'เล็กลง', lambda: self.grow(-1)), ('more', 'ใหญ่ขึ้น', lambda: self.grow(1)),
                ('open', 'ปลดล็อก', self.lock) if lock else ('lock', 'ล็อก ให้คลิกทะลุไปที่เกม', self.lock), ('large', 'กลับโหมดเล่นเต็ม', self.large), ('close', 'ปิดจอเล็ก', lambda: self.turn_on(False)))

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
        x, y = win.winfo_pointerx() - win.winfo_x(), win.winfo_pointery() - win.winfo_y()
        over = 0 <= x < win.winfo_width() and 0 <= y < win.winfo_height()
        locked = self.saved()['lock']
        free = not locked or over and overlay.down(CTRL)
        if free == self.through or self.through is None:        # locked: clicks go to the game under it, until Ctrl is held over it
            self.through = not free
            u, h = overlay.user32, self.handle
            style = u.GetWindowLongPtrW(h, -20) | 0x80000 | 0x80 | 0x08000000       # never takes the focus from the game
            u.SetWindowLongPtrW(h, -20, style & ~0x20 if free else style | 0x20)
        self.near, self.hint = bool(self.grip) or over and free, over and not free
        self.point = self.tool_at(x, y) if self.near and not self.grip else None
        self.fill()
        win.after(100, lambda: self.look(win))

    def tool_at(self, x, y):
        """Number of the button at this place, or None"""
        n = int((x - self.px(8)) // (self.px(WIDE - 16) / 7))
        return n if y >= self.px(TOP + MIDDLE) and 0 <= n < 7 else None

    def now(self):
        """What it shows: (picture, line, colour), this map, all, time, maps, farm, key of the farm's picture"""
        x, n = self.rounds, self.rounds.now
        r, got = x.store.live if n else None, x.store.session() if n else []
        t = runs.total(got) if got else None
        if not n:
            top = 'wait', 'รอเปิดเกม' if not x.playing() else 'ยังไม่ได้บันทึก', DIM
        elif not n['going']:
            top = 'pause', 'พักอยู่ ไม่นับของและเวลา', DIM
        else:
            text, colour = x.advice()
            colour = theme.dark(colour)
            text = ' '.join(text.split('→')[-1].split()).replace('กด i 1 ครั้ง ให้บันทึกกระเป๋าก่อนเข้าแมพ', 'กด i บันทึกกระเป๋าก่อนเข้าแมพ')
            top = ('wait', 'ยังไม่เห็นโซนในเกม', DIM) if text.startswith('ยังไม่เห็นโซน') else ('done' if colour == GREEN else 'key' if 'กด i' in text else 'wait', text, colour)
        ink = lambda v: GREEN if v >= 0 else RED
        return (top, (x.signed(r.net), ink(r.net)) if r else ('–', DIM), (x.signed(t.net), ink(t.net)) if t else ('–', DIM),
                clock(r.d['time']) if r else '–', str(t.d['count']) if t else '0', x.title(n) if n else '', n['farm'] if n else None)

    def fill(self):
        """Drawn again only when something is new."""
        what = self.now()
        key = what, self.near, self.point, self.hint, self.saved()['lock'], bool(self.picture(what[6]))
        if key == self.drawn:
            return
        self.drawn, c, px = key, self.page, self.px
        c.delete('all')
        (sign, line, colour), one, all, time, maps, name, farm_key = what
        if self.point is not None:
            sign, line, colour = None, self.tools()[self.point][1], ACCENT
        back = self.back = BACKS.get(colour, SOFT)
        c.create_rectangle(0, 0, self.w, px(TOP), fill=back, outline='')
        x = px(12)
        if sign:
            c.create_image(x, px(TOP) // 2, image=self.image(sign, 17, colour, back), anchor='w')
            x += px(25)
        self.text(x, px(TOP) // 2, line, 14, colour, self.w - x - px(40))
        c.create_image(self.w - px(9), px(TOP) // 2, image=self.sign(), anchor='e', tags='logo')
        # this map and the whole round, side by side
        middle, half = px(TOP), self.w // 2
        c.create_line(half, middle + px(12), half, middle + px(MIDDLE - 10), fill=EDGE)
        for left, label, (value, ink) in ((0, 'กำไรแมพนี้', one), (half, 'กำไรรวมรอบนี้', all)):
            self.text(left + px(14), middle + px(16), label, 12, DIM, half, False)
            self.text(left + px(14), middle + px(40), value, 25 if not left else 21, ink, half - px(22))
        # time, maps and farm; or the buttons
        low = px(TOP + MIDDLE)
        c.create_line(0, low, self.w, low, fill=EDGE)
        y = low + px(LOW) // 2
        if self.near:
            wide = px(WIDE - 16) / 7
            for i, (sign, _, _) in enumerate(self.tools()):
                on, x = i == self.point, px(8) + wide * i
                fill = theme.night.ON if on else SOFT
                c.create_polygon(overlay.rounded(x + px(2), low + px(4), x + wide - px(2), low + px(LOW - 4), px(8)), smooth=True, fill=fill, outline='')
                c.create_image(x + wide / 2, y, image=self.image(sign, 14, '#ffffff' if on else TEXT, fill))
            return
        x = px(14)
        if self.hint:
            c.create_image(x, y, image=self.image('lock', 14, ACCENT, CARD), anchor='w')
            self.text(x + px(22), y, 'ล็อกอยู่: กด Ctrl ค้างไว้เพื่อปรับ', 13, ACCENT, self.w - px(44), False)
            return
        for sign, value in (('time', time), ('maps', f'{maps} แมพ')):
            c.create_image(x, y, image=self.image(sign, 14, DIM, CARD), anchor='w')
            x = self.text(x + px(19), y, value, 13, TEXT, px(80), False) + px(14)
        if name:
            p = self.picture(farm_key)
            if p:
                c.create_image(x, y, image=p, anchor='w')
                x += px(24)
            self.text(x, y, name, 13, TEXT, self.w - x - px(24 if self.saved()['lock'] else 8), False)
        if self.saved()['lock']:
            c.create_image(self.w - px(10), y, image=self.image('lock', 12, DIM, CARD), anchor='e')

    def image(self, name, size, colour, back):
        key = name, size, colour, back
        if key not in self.icons:
            self.icons[key] = ImageTk.PhotoImage(icon(name, self.px(size), colour, back), master=self.page)
        return self.icons[key]

    def picture(self, key):
        """Of the farm, from the farm page"""
        page = self.rounds.page
        path = page.path(farm.ICON.get(key))[0] if key and not self.rounds.by_itself else None
        return page.art.get(path, self.px(20), self.px(20), CARD) if path and page.art else None

    def text(self, x, y, text, size, colour, room, bold=True):
        """In one line that fits: smaller letters first, then fewer. Gives back where it ends."""
        for n in range(size, max(9, size - 6), -1):
            f = tkfont.Font(root=self.page, family=FONT, size=-max(8, self.px(n)), weight='bold' if bold else 'normal')
            if f.measure(text) <= room:
                break
        while f.measure(text) > room and len(text) > 2:
            text = cut(text, len(text) - 1)
        self.page.create_text(x, y, text=text, fill=colour, font=f, anchor='w')
        return x + f.measure(text)

    # ---- what the player does with it

    def press(self, e):
        n = self.tool_at(e.x, e.y) if self.near else None
        if n is not None:
            self.win.after_idle(self.tools()[n][2])     # it may take this window away
            return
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
        self.fill()
