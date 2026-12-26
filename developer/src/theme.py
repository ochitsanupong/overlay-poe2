"""Looks of the program, after www.co2dev.com: violet on near black, buttons like pills, round cards."""
import ctypes
import pathlib
import time
import tkinter as tk
import tkinter.font
from tkinter import ttk

from PIL import Image, ImageDraw, ImageFont, ImageTk

BG, CARD, TEXT, DIM = '#0e0e11', '#1a1a20', '#f1eff5', '#a59fb4'
ACCENT, GREEN, RED, BLUE, GOLD = '#cdbdff', '#5fe07a', '#ff7a7a', '#9bb4ff', '#ffc857'
EDGE, SOFT, ON = '#2d2a38', '#272631', '#7a26d6'
PILL = '#8e2de2', '#6900b3'      # a main button, from left to right
WELL = '#0b0b0e'        # boxes to type in


def own_font():
    """Thai and Latin letters made for each other (Noto Sans Thai, two weights of it, see font-OFL.txt), only for this program; not installed."""
    try:
        here = pathlib.Path(__file__).parent
        if all(ctypes.windll.gdi32.AddFontResourceExW(ctypes.c_wchar_p(str(here / f)), 0x10, None) for f in ('font.ttf', 'font-bold.ttf')):
            return 'Overlay Thai'
    except (AttributeError, OSError):
        pass
    return 'Segoe UI'


FONT = own_font()


drawn = {}      # pictures of buttons and sizes of texts are made once
texts = {}


def rounded(*key):
    if key not in drawn:
        if len(drawn) > 1500:
            drawn.clear()
        drawn[key] = draw_rounded(*key)
    return drawn[key]


def draw_rounded(w, h, r, fill, back, edge=None):
    """Picture of a box with round corners, drawn large and shrunk for smooth edges."""
    s = 3
    im = Image.new('RGB', (w * s, h * s), back)
    if isinstance(fill, tuple):     # from one colour to the other
        mask = Image.new('L', im.size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((s, s, w * s - s - 1, h * s - s - 1), r * s, fill=255)
        across = Image.linear_gradient('L').rotate(90).resize(im.size)
        im.paste(Image.composite(Image.new('RGB', im.size, fill[1]), Image.new('RGB', im.size, fill[0]), across), (0, 0), mask)
        return ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS))
    ImageDraw.Draw(im).rounded_rectangle((s, s, w * s - s - 1, h * s - s - 1), r * s, fill=fill, outline=edge or fill, width=2 * s if edge else 0)
    return ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS))


def badge(size, back):
    """The sign of what was recorded without being told: the word AUTO in a pill"""
    key = 'badge', size, back
    if key not in drawn:
        s = 4
        w, h = size * s, round(size * .56) * s
        im = Image.new('RGB', (w, size * s), back)
        d, y = ImageDraw.Draw(im), (size * s - h) // 2
        d.rounded_rectangle((0, y, w - 1, y + h - 1), h // 2, fill='#2c4a6e', outline='#7fc4ff', width=s)
        d.text((w // 2, size * s // 2), 'AUTO', fill='#d8edff', anchor='mm', font=ImageFont.truetype(str(pathlib.Path(__file__).parent / 'font-bold.ttf'), round(size * .29 * s)))
        drawn[key] = ImageTk.PhotoImage(im.resize((size, size), Image.LANCZOS))
    return drawn[key]


def corner(r, back, fill, edge, wide, spot):
    """Picture of one corner of a box: outside it the colour behind, then the edge, then the box. spot: 0 to 3 from the top left, clockwise"""
    key = 'corner', r, back, fill, edge, wide, spot
    if key not in drawn:
        s = 4
        im = Image.new('RGB', (2 * r * s, 2 * r * s), back)
        ImageDraw.Draw(im).ellipse((0, 0, 2 * r * s - 1, 2 * r * s - 1), fill=fill, outline=edge, width=wide * s)
        x, y = ((0, 0), (1, 0), (1, 1), (0, 1))[spot]
        im = im.crop((x * r * s, y * r * s, (x + 1) * r * s, (y + 1) * r * s))
        drawn[key] = ImageTk.PhotoImage(im.resize((r, r), Image.LANCZOS))
    return drawn[key]


def round_off(w, r=12, back=None, edge=None, ends=None):
    """Gives any widget round corners: a small picture on each of the four. back: colour around it; edge: of its line, None: as its highlight, '' for no line; ends: (left, right) colours where the box has other ones there"""
    for c in tk.Misc.winfo_children(w):     # from before, in another colour
        if getattr(c, 'corner', False):
            c.destroy()
    back, fill = back or w.master['bg'], w['bg'] if 'bg' in w.keys() else CARD
    wide = int(str(w['highlightthickness'])) if 'highlightthickness' in w.keys() else 1
    line = fill if edge == '' or not wide and not edge else edge or str(w['highlightbackground'])
    for i, (x, y, a) in enumerate(((0, 0, 'nw'), (1, 0, 'ne'), (1, 1, 'se'), (0, 1, 'sw'))):
        if ends:
            fill = line = ends[i in (1, 2)]
        p = corner(r, back, fill, line, max(1, wide), i)
        c = tk.Label(w, image=p, bd=0, padx=0, pady=0, highlightthickness=0, bg=fill)
        c.picture, c.corner = p, True
        c.place(relx=x, rely=y, anchor=a, bordermode='outside')
        c.bind('<Button-1>', lambda e: w.event_generate('<Button-1>'))
    return w


class Card(tk.Frame):
    """A round box. Its corners do not count as children, so a page can clear or bind what is in it."""

    def __init__(self, parent, r=15, edge=EDGE, **k):
        super().__init__(parent, **{'bg': CARD, 'highlightthickness': 1, 'highlightbackground': edge, 'highlightcolor': edge, **k})
        round_off(self, r)

    def winfo_children(self):
        return [c for c in super().winfo_children() if not getattr(c, 'corner', False)]


class Combobox(ttk.Combobox):
    def __init__(self, parent, **k):
        super().__init__(parent, **k)
        round_off(self, 7, edge=EDGE)


class Banner(tk.Frame):
    """One large line that says what to do now, and a small one under it. Green all over when all is well."""
    WELL = '#153d20'

    def __init__(self, parent, size, small, r=12, pady=8):
        super().__init__(parent, bg=SOFT, pady=pady)
        self.r, self.said = r, None
        self.big, self.little = tk.Label(self, font=(FONT, size, 'bold')), tk.Label(self, font=(FONT, small))
        self.big.pack()
        self.little.pack()

    def set(self, text, colour, small=''):
        if (text, colour, small) == self.said:
            return
        old, self.said = self.said, (text, colour, small)
        back = self.WELL if colour == GREEN else SOFT
        self.big.configure(text=text, fg='#8df5a2' if colour == GREEN else colour, bg=back)
        self.little.configure(text=small, fg='#bfe8c8' if colour == GREEN else DIM, bg=back)
        if bool(small) != bool(self.little.winfo_manager()):
            self.little.pack() if small else self.little.pack_forget()
        if not old or back != self['bg']:
            self.configure(bg=back)
            round_off(self, self.r, edge='')


def entry(parent, size, **k):
    e = tk.Entry(parent, **{'bg': WELL, 'fg': GOLD, 'insertbackground': GOLD, 'relief': 'flat', 'font': (FONT, size), 'justify': 'center', 'highlightthickness': 1, 'highlightbackground': EDGE, 'highlightcolor': EDGE, **k})
    return round_off(e, 7)


class Button(tk.Label):
    """A round button. Takes text, bg, fg, state, command and the rest of tk.Label; `bg` is the colour of the button itself."""

    def __init__(self, parent, text='', command=None, bg=ON, fg='#ffffff', size=10, bold=True, pady=6, padx=14, edge=None, **k):
        self.fill, self.command, self.enabled, self.over, self.edge = bg, command, True, False, edge
        self.back, self.ink, self.drawn = parent['bg'], fg, None
        super().__init__(parent, text=text, bg=self.back, fg=fg, font=(FONT, size, 'bold' if bold else 'normal'), compound='center', padx=0, pady=0, bd=0, cursor='hand2', **k)
        self.pad = padx, pady
        self.fit()
        self.bind('<Configure>', lambda e: self.paint())
        self.bind('<Enter>', lambda e: self.hover(True))
        self.bind('<Leave>', lambda e: self.hover(False))
        self.bind('<ButtonRelease-1>', self.click)

    def fit(self):
        """Room for the text: the picture gives the label its size."""
        key = str(self['font']), self['text']
        if key not in texts:
            f = tk.font.Font(font=self['font'])
            texts[key] = f.measure(self['text']), f.metrics('linespace')
        self.need = texts[key][0] + 2 * self.pad[0], texts[key][1] + 2 * self.pad[1]
        self.paint(True)

    def paint(self, fresh=False):
        w = self.need[0] if fresh or self.winfo_width() <= 1 else max(self.winfo_width(), 8)
        fill = self.fill if self.enabled else SOFT
        lit = lambda c: '#%02x%02x%02x' % tuple(min(255, int(v // 256 * 1.18) + 6) for v in self.winfo_rgb(c)) if self.over and self.enabled else c
        fill = tuple(lit(c) for c in PILL) if fill == ON else lit(fill)
        key = w, self.need[1], fill
        if key != self.drawn:
            self.drawn = key
            self.picture = rounded(w, self.need[1], self.need[1] // 2, fill, self.back, self.edge)
            tk.Label.configure(self, image=self.picture, width=self.need[0], height=self.need[1])      # asks for what the text needs, however wide it is drawn
        tk.Label.configure(self, fg=self.ink if self.enabled else DIM)

    def hover(self, on):
        self.over = on
        self.paint()

    def click(self, e):
        if self.enabled and self.command and 0 <= e.x < self.winfo_width() and 0 <= e.y < self.winfo_height():
            self.command()

    def configure(self, cnf=None, **k):
        k = {**(cnf or {}), **k}
        k.pop('activebackground', None)
        if 'state' in k:
            self.enabled = k.pop('state') != 'disabled'
        self.fill, self.ink = k.pop('bg', self.fill), k.pop('fg', self.ink)
        old = self['text']
        if k:
            tk.Label.configure(self, **k)
        if k.get('text', old) != old:
            self.fit()
        else:
            self.paint()

    def __getitem__(self, key):
        """What was asked for, not what the label under it uses."""
        mine = {'bg': 'fill', 'activebackground': 'fill', 'fg': 'ink'}
        if key in mine:
            return getattr(self, mine[key])
        if key == 'state':
            return 'normal' if self.enabled else 'disabled'
        return tk.Label.__getitem__(self, key)


def help(parent, text, side='left', **pack):
    """A small "?" that tells more while the mouse is on it. text: words, or what gives them"""
    b, top = Button(parent, text='?', size=10, pady=2, padx=8, bg=SOFT, fg=DIM), parent.winfo_toplevel()
    b.tip = None

    def hide(_=None):
        if b.tip:
            b.tip.destroy()
            b.tip = None

    def show(_=None):
        hide()
        t = b.tip = tk.Label(top, text=text() if callable(text) else text, bg='#22212b', fg=TEXT, font=(FONT, 12), justify='left', wraplength=460, padx=16, pady=12, highlightthickness=1, highlightbackground=ACCENT)
        round_off(t, 12, BG)
        t.update_idletasks()
        w, h = t.winfo_reqwidth(), t.winfo_reqheight()
        x, y = b.winfo_rootx() - top.winfo_rootx(), b.winfo_rooty() - top.winfo_rooty()
        below = y + b.winfo_height() + 6
        t.place(x=max(8, min(x, top.winfo_width() - w - 8)), y=below if below + h < top.winfo_height() else max(8, y - h - 6))
        t.lift()
    b.command = show
    b.bind('<Enter>', show, add='+')
    b.bind('<Leave>', hide, add='+')
    b.bind('<Destroy>', hide, add='+')
    b.pack(side=side, **pack)
    return b


def settle(w):
    """Give everything its place and buttons their width before it is seen."""
    w.update_idletasks()

    def every(x):
        if isinstance(x, Button):
            x.paint()
        for c in x.winfo_children():
            every(c)
    every(w)


class Fader:
    """Changes a part of the window softly: it goes dark, changes behind the dark, and comes up when it is all drawn. The dark is a window of its own,
    which Windows blends; it waits outside the screen in between. Where anything of this does not work, the change just happens."""
    OUT, LAST = .09, .2      # s
    FULL = .999     # at 1 the window would stop being a blended one, and flash

    def __init__(self):
        self.on, self.busy, self.win, self.job, self.alpha = True, False, None, None, 0

    def over(self, area, change):
        if not self.cover(area):
            return change()
        try:
            return change()
        finally:
            self.uncover(area)

    def cover(self, area, picture=None):
        """picture: what to lay over it at once, in place of the dark"""
        if not self.on or self.busy or not area.winfo_viewable():
            return False
        root = area.winfo_toplevel()
        try:
            if not picture and not root.focus_displayof():      # not what the player looks at
                return False
            x, y, w, h = area.winfo_rootx(), area.winfo_rooty(), area.winfo_width(), area.winfo_height()
            self.ready(root)
            if self.job:
                self.win.after_cancel(self.job)
                self.job = None
            self.picture = ImageTk.PhotoImage(picture, master=root) if picture else ''
            self.label.configure(image=self.picture)
            self.label.place(x=0, y=0, width=w, height=h)
            if self.place != (x, y, w, h):      # may still lie there from the last change
                self.show(0)
                self.place = x, y, w, h
                self.win.geometry(f'{w}x{h}+{x}+{y}')
            self.win.lift()
            self.win.update_idletasks()
            self.label.configure(bg=BG)
            self.win.update_idletasks()
            self.busy = True
            began, start = time.perf_counter(), self.alpha
            while not picture and (t := (time.perf_counter() - began) / self.OUT) < 1:
                self.show(start + (self.FULL - start) * t)
                self.beat()
            self.show(self.FULL)
        except (AttributeError, KeyError, OSError, TypeError, ValueError, tk.TclError):
            self.park()
            return False
        return True

    def uncover(self, area, last=LAST):
        area.update_idletasks()
        self.last, self.t = last, 0
        self.wait(3)

    def wait(self, n):
        """Lets everything be painted behind the dark first; that takes some turns of the event loop."""
        self.job = None
        try:
            if n:
                self.win.update_idletasks()
                self.job = self.win.after(10, self.wait, n - 1)
                return
        except tk.TclError:
            pass
        self.busy, self.seen = False, time.perf_counter()
        self.step()

    def step(self):
        self.job = None
        now = time.perf_counter()
        self.t += min(now - self.seen, .02) / self.last     # when the program was held up it goes on from there, it does not jump
        self.seen = now
        if self.t >= 1:
            return self.park()
        try:
            self.show(self.FULL * (1 - self.t * self.t * (3 - 2 * self.t)))
            self.beat()
            self.job = self.win.after(1, self.step)
        except tk.TclError:
            pass

    def show(self, alpha):
        self.alpha = alpha
        self.win.attributes('-alpha', alpha)

    @staticmethod
    def beat():
        """Waits for the next picture of the screen, so that the steps are even."""
        began = time.perf_counter()
        try:
            ctypes.WinDLL('dwmapi').DwmFlush()
        except (AttributeError, OSError, TypeError):
            pass
        if time.perf_counter() - began < .002:
            time.sleep(.006)

    def ready(self, root):
        if self.win and self.win.winfo_exists():
            return
        w = self.win = tk.Toplevel(root, bg=BG)
        self.place = None
        w.overrideredirect(True)
        w.geometry('+-20000+-20000')
        self.show(0)
        self.label = tk.Label(w, bg=BG, bd=0, highlightthickness=0)
        w.update_idletasks()
        try:        # never in the way of the mouse or the keyboard, nor on the taskbar
            u, h = ctypes.WinDLL('user32'), ctypes.c_void_p(int(w.wm_frame(), 16))
            u.SetWindowLongW(h, -20, u.GetWindowLongW(h, -20) | 0x20 | 0x80 | 0x08000000)
        except (AttributeError, OSError, ValueError):
            pass

    def park(self):
        self.busy, self.place = False, None
        try:
            self.show(0)
            self.win.geometry('+-20000+-20000')
        except (AttributeError, tk.TclError):
            pass


fader = Fader()


class Stage(tk.Frame):
    """Shows one thing at a time. The next one is built under it and comes up when it is finished, so nothing is seen half drawn.
    What is taller than the window can be scrolled with the wheel."""

    def __init__(self, parent):
        super().__init__(parent, bg=BG)
        self.now, self.next, self.up = None, None, 0
        self.bind('<Configure>', lambda e: self.fit())
        self.winfo_toplevel().bind('<MouseWheel>', self.wheel, add='+')

    def fresh(self):
        """An empty frame to build on."""
        if self.next:
            self.next.destroy()
        self.next = tk.Frame(self, bg=BG)
        self.next.place(x=0, y=0, relwidth=1, relheight=1)
        self.next.lower()
        return self.next

    def done(self, same=False, soft=None):
        """same: another drawing of what was there, so it stays scrolled; soft: another view, to change over to softly. Usually one is not the other."""
        if (not same if soft is None else soft) and self.now and fader.cover(self):
            try:
                return self.done(same, False)
            finally:
                fader.uncover(self)
        old, self.now, self.next = self.now, self.next, None
        settle(self.now)
        self.up = self.up if same else 0
        self.fit()
        self.now.lift()
        if old:
            old.destroy()

    def fit(self):
        if self.now:
            more = max(0, self.now.winfo_reqheight() - self.winfo_height()) if self.winfo_height() > 1 else 0
            self.up = min(self.up, more)
            self.now.place(x=0, y=-self.up, relwidth=1, relheight=1, height=more)

    def wheel(self, e):
        if self.now and self.winfo_ismapped() and self.now.winfo_reqheight() > self.winfo_height():
            x, y = e.x_root - self.winfo_rootx(), e.y_root - self.winfo_rooty()
            if 0 <= x < self.winfo_width() and 0 <= y < self.winfo_height():
                self.up = max(0, self.up + (-60 if e.delta > 0 else 60))
                self.fit()


def tick(size, full, back):
    s = 8
    im = Image.new('RGB', (size * s, size * s), back)
    d, n = ImageDraw.Draw(im), size * s
    d.rounded_rectangle((s, s, n - s - 1, n - s - 1), 4 * s, fill=ON if full else SOFT, outline=ACCENT if full else '#55525f', width=s)
    if full:
        d.line([(n * .28, n * .52), (n * .44, n * .68), (n * .73, n * .34)], fill='#ffffff', width=round(1.9 * s), joint='curve')
    return ImageTk.PhotoImage(im.resize((size, size), Image.LANCZOS))


def check(parent, text, variable, command, size=10, fg=TEXT, **k):
    root = parent.winfo_toplevel()
    key = parent['bg']
    if not hasattr(root, 'ticks'):
        root.ticks = {}
    off, on = root.ticks.setdefault(key, (tick(17, False, key), tick(17, True, key)))
    return tk.Checkbutton(parent, text='  ' + text, variable=variable, command=command, image=off, selectimage=on, compound='left', indicatoron=False, font=(FONT, size), anchor='w',
                          bg=key, fg=fg, selectcolor=key, activebackground=key, activeforeground=ACCENT, disabledforeground=DIM, relief='flat', offrelief='flat', overrelief='flat', bd=0,
                          highlightthickness=0, cursor='hand2', **k)


def card(parent, **k):
    return Card(parent, **k)


def dark_title(root):
    """The title bar in the colours of the program (Windows 11; older ones only make it dark, or leave it)."""
    try:
        root.update_idletasks()
        h, c = ctypes.c_void_p(int(root.wm_frame(), 16)), lambda x: int(x[5:7] + x[3:5] + x[1:3], 16)
        for what, value in ((20, 1), (35, c(BG)), (36, c(TEXT)), (34, c(EDGE))):
            ctypes.windll.dwmapi.DwmSetWindowAttribute(h, what, ctypes.byref(ctypes.c_int(value)), 4)
    except (AttributeError, OSError, ValueError, tk.TclError):
        pass


def combo_style(root, ttk):
    s = ttk.Style(root)
    s.theme_use('clam')
    s.configure('TCombobox', fieldbackground=CARD, background=CARD, foreground=TEXT, arrowcolor=ACCENT, bordercolor=EDGE, lightcolor=CARD, darkcolor=CARD, padding=5)
    s.map('TCombobox', fieldbackground=[('readonly', CARD)], foreground=[('disabled', DIM), ('readonly', TEXT)], bordercolor=[('focus', EDGE)], lightcolor=[('focus', CARD)],
          selectbackground=[('readonly', CARD)], selectforeground=[('readonly', TEXT)], background=[('active', EDGE)])
    s.layout('Vertical.TScrollbar', [('Vertical.Scrollbar.trough', {'sticky': 'ns', 'children': [('Vertical.Scrollbar.thumb', {'expand': '1', 'sticky': 'nswe'})]})])     # no arrows
    s.configure('Vertical.TScrollbar', width=10, gripcount=0, background=EDGE, troughcolor=BG, bordercolor=BG, arrowcolor=ACCENT, lightcolor=EDGE, darkcolor=EDGE)
    s.map('Vertical.TScrollbar', background=[('active', ACCENT)])
    for k, v in (('background', CARD), ('foreground', TEXT), ('selectBackground', ACCENT), ('selectForeground', BG), ('font', (FONT, 10))):
        root.option_add('*TCombobox*Listbox.' + k, v)
