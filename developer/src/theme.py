"""Looks of the program: purple on black, round buttons and round ticks."""
import ctypes
import pathlib
import tkinter as tk
import tkinter.font

from PIL import Image, ImageDraw, ImageTk

BG, CARD, TEXT, DIM = '#0f0b17', '#1a1427', '#ebe5f7', '#9086a8'
ACCENT, GREEN, RED, BLUE, GOLD = '#a879ff', '#5fd6a5', '#ff6f8f', '#8fb0ff', '#ffd27a'
EDGE, SOFT, ON = '#34284f', '#2a2040', '#6d3fd6'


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
    ImageDraw.Draw(im).rounded_rectangle((s, s, w * s - s - 1, h * s - s - 1), r * s, fill=fill, outline=edge or fill, width=2 * s if edge else 0)
    return ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS))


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
        if self.over and self.enabled:
            r, g, b = (v // 256 for v in self.winfo_rgb(fill))
            fill = '#%02x%02x%02x' % tuple(min(255, int(v * 1.18) + 6) for v in (r, g, b))
        key = w, self.need[1], fill
        if key != self.drawn:
            self.drawn = key
            self.picture = rounded(w, self.need[1], min(self.need[1] // 2, 8), fill, self.back, self.edge)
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


def settle(w):
    """Give everything its place and buttons their width before it is seen."""
    w.update_idletasks()

    def every(x):
        if isinstance(x, Button):
            x.paint()
        for c in x.winfo_children():
            every(c)
    every(w)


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

    def done(self, same=False):
        """same: another drawing of what was there, so it stays scrolled"""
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
    d.rounded_rectangle((s, s, n - s - 1, n - s - 1), 4 * s, fill=ON if full else SOFT, outline=ACCENT if full else '#5a4a7d', width=s)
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
    return tk.Frame(parent, **{'bg': CARD, 'highlightthickness': 1, 'highlightbackground': EDGE, 'highlightcolor': EDGE, **k})


def combo_style(root, ttk):
    s = ttk.Style(root)
    s.theme_use('clam')
    s.configure('TCombobox', fieldbackground=CARD, background=SOFT, foreground=TEXT, arrowcolor=ACCENT, bordercolor=EDGE, lightcolor=CARD, darkcolor=CARD, padding=5)
    s.map('TCombobox', fieldbackground=[('readonly', CARD)], foreground=[('disabled', DIM), ('readonly', TEXT)], bordercolor=[('focus', ACCENT)],
          selectbackground=[('readonly', CARD)], selectforeground=[('readonly', TEXT)], background=[('active', EDGE)])
    s.configure('Vertical.TScrollbar', background=EDGE, troughcolor=BG, bordercolor=BG, arrowcolor=ACCENT, lightcolor=EDGE, darkcolor=EDGE)
    s.map('Vertical.TScrollbar', background=[('active', ACCENT)])
    for k, v in (('background', CARD), ('foreground', TEXT), ('selectBackground', ACCENT), ('selectForeground', BG), ('font', (FONT, 10))):
        root.option_add('*TCombobox*Listbox.' + k, v)
