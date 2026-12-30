"""Looks of the program: violet on near black after www.co2dev.com, or dark blue with lines from violet to green and corners of metal."""
import colorsys
import ctypes
import pathlib
import tkinter as tk
import tkinter.font
import types
import weakref
from tkinter import ttk

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageTk

import looks
import tongue

LOOK = tongue.LOOK if tongue.LOOK in looks.SETS else 'violet'
LIGHT, LINED = LOOK in looks.LIGHT, LOOK != 'violet'        # LINED: cards have a line that changes its colour
its = looks.colours(LOOK)
BG, CARD, TEXT, DIM, ACCENT, GREEN, RED, BLUE, GOLD, EDGE, SOFT, ON = (its[k] for k in looks.KEYS[:12])
PILL = its['FROM'], its['TO']      # a main button, from left to right
WELL = its['WELL']          # boxes to type in
RAISED = its['RAISED']      # what lies on a card
MARKED = its['MARKED']      # a card that was picked
RIM = its['RIM']            # line around a button that is not on
GLOWS = 'flame', 'exile', 'neon'        # every card is like the main one
LEFT, RIGHT, METAL = its.get('LEFT'), its.get('RIGHT'), looks.CORNERS.get(LOOK, (196, 158, 92))     # of the line around a card, and of the corners
NAMES = 'BG', 'CARD', 'TEXT', 'DIM', 'ACCENT', 'GREEN', 'RED', 'BLUE', 'GOLD', 'EDGE', 'SOFT', 'ON', 'WELL', 'RAISED', 'MARKED'
night = types.SimpleNamespace(**looks.colours('violet' if LIGHT else LOOK))      # for what lies over the game: that is dark in every look


def fill(colour):
    """For large areas of a chart: softer than the same colour in letters"""
    return looks.mix(colour, CARD, .45) if LIGHT else colour


def dark(colour):
    """A colour of this look as it is over the game"""
    return next((getattr(night, k) for k in NAMES if globals()[k] == colour), colour) if LIGHT else colour


def ink(colour):
    """A light colour for letters, dark enough to be read where the page is light"""
    if not LIGHT:
        return colour
    h, l, s = colorsys.rgb_to_hls(*(int(colour[i:i + 2], 16) / 255 for i in (1, 3, 5)))
    return '#%02x%02x%02x' % tuple(round(v * 255) for v in colorsys.hls_to_rgb(h, min(l, .36 if s > .5 else .42), min(s, .62)))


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


MOVING = LOOK in looks.MOVING
cards, pills = weakref.WeakSet(), weakref.WeakSet()      # for glow.py: what is there to light up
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
        im = im.resize((w, h), Image.LANCZOS)
        out = ImageTk.PhotoImage(im)
        out.im = im
        return out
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


def red_u(size):
    """The sign of a unique item: a red round with a U"""
    s = 4
    im = Image.new('RGBA', (size * s, size * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse((0, 0, size * s - 1, size * s - 1), fill='#c4203c', outline='#ffb3c2', width=max(2, round(size * s * .05)))
    d.text((size * s / 2, size * s / 2), 'U', fill='#ffffff', anchor='mm', font=ImageFont.truetype(str(pathlib.Path(__file__).parent / 'font-bold.ttf'), round(size * s * .62)))
    return im.resize((size, size), Image.LANCZOS)


def unique(size, back):
    """The same by itself, where there is no picture of the item"""
    key = 'unique', size, back
    if key not in drawn:
        im, n = Image.new('RGBA', (size, size), back), round(size * .72)
        im.alpha_composite(red_u(n), ((size - n) // 2, (size - n) // 2))
        drawn[key] = ImageTk.PhotoImage(im.convert('RGB'))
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
        if getattr(c, 'corner', False) and c is not getattr(w, 'under', None):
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


SIDE = 44       # a card is drawn small and stretched between corners of this size


def frame_masks(w, h, r, glow):
    """(line, its glow, inside) of a round box as masks"""
    s = 3
    line, inside = Image.new('L', (w * s, h * s), 0), Image.new('L', (w * s, h * s), 0)
    box = s, s, w * s - s - 1, h * s - s - 1
    ImageDraw.Draw(line).rounded_rectangle(box, r * s, outline=255, width=round(1.4 * s))
    ImageDraw.Draw(inside).rounded_rectangle(box, r * s, fill=255)
    line, inside = (m.resize((w, h), Image.LANCZOS) for m in (line, inside))
    shine = line.filter(ImageFilter.GaussianBlur(3)) if glow else None
    if glow and MOVING:     # brighter, and it reaches farther in
        shine = ImageChops.add(shine, line.filter(ImageFilter.GaussianBlur(3.6)).point(lambda v: min(255, round(v * 1.25))))
    return line, ImageChops.multiply(shine, inside) if glow else None, inside


def stretch(m, w, h):
    """A mask of 2 SIDE by 2 SIDE at another size, its corners as they are"""
    n, out = SIDE, Image.new('L', (w, h), m.getpixel((SIDE, SIDE)))
    for x, at, wide in ((0, 0, n), (n - 1, n, w - 2 * n), (n, w - n, n)):
        for y, down, high in ((0, 0, n), (n - 1, n, h - 2 * n), (n, h - n, n)):
            if (wide, high) != (w - 2 * n, h - 2 * n) and wide > 0 and high > 0:
                part = m.crop((x, y, x + (1 if at == n else n), y + (1 if down == n else n)))
                out.paste(part if part.size == (wide, high) else part.resize((wide, high)), (at, down))
    return out


def panel(w, h, r, back, fill, glow, metal):
    """Picture of a card with a line from violet to green"""
    small = w <= 2 * SIDE or h <= 2 * SIDE
    key = ('masks', r, glow) + ((w, h) if small else ())
    if key not in drawn:
        drawn[key] = frame_masks(*((w, h) if small else (2 * SIDE, 2 * SIDE)), r, glow)
    line, shine, inside = drawn[key] if small else (m and stretch(m, w, h) for m in drawn[key])
    ink = Image.composite(Image.new('RGB', (w, h), RIGHT), Image.new('RGB', (w, h), LEFT), Image.linear_gradient('L').rotate(90).resize((w, h)))
    im = Image.new('RGB', (w, h), back)
    im.paste(fill, (0, 0, w, h), inside)
    if shine:
        im.paste(ink, (0, 0), shine)
    im.paste(ink, (0, 0), line)
    if metal and w > 330 and h > 130:
        n = 34
        if 'metal' not in drawn:
            c = Image.new('L', (n * 4, n * 4), 0)
            d = ImageDraw.Draw(c)
            d.line([(2, n * 4), (2, 56), (56, 2), (n * 4, 2)], fill=255, width=6)
            d.line([(24, 84), (24, 66), (66, 24), (84, 24)], fill=170, width=4)
            drawn['metal'] = c.resize((n, n), Image.LANCZOS)
        c = drawn['metal']
        for x, y, m in ((0, 0, c), (w - n, 0, c.transpose(Image.FLIP_LEFT_RIGHT)), (0, h - n, c.transpose(Image.FLIP_TOP_BOTTOM)), (w - n, h - n, c.transpose(Image.ROTATE_180))):
            im.paste(METAL, (x, y, x + n, y + n), m)
    out = ImageTk.PhotoImage(im)
    if MOVING:
        out.im = im
    return out


class Card(tk.Frame):
    """A round box. Its corners do not count as children, so a page can clear or bind what is in it. main: the one of a page that may stand out"""

    def __init__(self, parent, r=20 if LIGHT else 15, edge=EDGE, main=False, **k):
        super().__init__(parent, **{'bg': CARD, 'highlightthickness': 1, 'highlightbackground': edge, 'highlightcolor': edge, **k})
        self.r, self.main, self.under, self.drawn = r, main, None, None
        round_off(self, r)
        if MOVING:
            cards.add(self)
        if LINED:
            self.under = tk.Label(self, bd=0, padx=0, pady=0, highlightthickness=0, bg=self['bg'])
            self.under.corner = True
            self.under.place(x=0, y=0, relwidth=1, relheight=1, bordermode='outside')
            self.under.bind('<Button-1>', lambda e: self.event_generate('<Button-1>'))
            self.bind('<Configure>', lambda e: self.paint(), add='+')

    def paint(self):
        """The line around it; one that is marked with a colour keeps that"""
        w, h = self.winfo_width(), self.winfo_height()
        if not self.under or w < 20 or h < 20:
            return
        plain = str(self['highlightbackground']) == EDGE
        key = w, h, self['bg'], plain
        if key != self.drawn:
            self.drawn = key
            if plain:
                for c in super().winfo_children():
                    if getattr(c, 'picture', None) and c is not self.under and getattr(c, 'corner', False):
                        c.place_forget()
                self.under.picture = panel(w, h, self.r, self.master['bg'], self['bg'], LOOK in GLOWS or self.main, LOOK in looks.METAL and (LOOK in GLOWS or self.main))
                self.under.configure(image=self.under.picture)
                self.under.place(x=0, y=0, relwidth=1, relheight=1, bordermode='outside')
                self.under.lower()
            else:
                self.under.place_forget()
                round_off(self, self.r)

    def configure(self, cnf=None, **k):
        out = super().configure(cnf, **k)
        if getattr(self, 'under', None) and k:
            self.paint()
        return out

    def winfo_children(self):
        return [c for c in super().winfo_children() if not getattr(c, 'corner', False)]


class Combobox(ttk.Combobox):
    def __init__(self, parent, **k):
        super().__init__(parent, **k)
        round_off(self, 7, edge=EDGE)


class Banner(tk.Frame):
    """One large line that says what to do now, and a small one under it. Green all over when all is well."""
    WELL, BIG, SMALL = (looks.mix(CARD, GREEN, .17), GREEN, looks.mix(GREEN, DIM, .5)) if LIGHT else ('#153d20', '#8df5a2', '#bfe8c8')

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
        self.big.configure(text=text, fg=self.BIG if colour == GREEN else colour, bg=back)
        self.little.configure(text=small, fg=self.SMALL if colour == GREEN else DIM, bg=back)
        if bool(small) != bool(self.little.winfo_manager()):
            self.little.pack() if small else self.little.pack_forget()
        if not old or back != self['bg']:
            self.configure(bg=back)
            round_off(self, self.r, edge='')


def entry(parent, size, **k):
    e = tk.Entry(parent, **{'bg': WELL, 'fg': GOLD, 'insertbackground': GOLD, 'relief': 'flat', 'font': (FONT, size), 'justify': 'center', 'highlightthickness': 1, 'highlightbackground': EDGE, 'highlightcolor': EDGE, **k})
    return round_off(e, 7)


def thai_keys(root):
    """Ctrl with V, C, X and A in every box, also while the keyboard types Thai: Tk goes by the letter, and that is another one then."""
    does = {86: '<<Paste>>', 67: '<<Copy>>', 88: '<<Cut>>', 65: '<<SelectAll>>'}

    def press(e):
        if e.keycode in does and not e.state & 0x20000 and e.keysym.lower() not in ('v', 'c', 'x'):       # these Tk does by itself; 0x20000: Alt
            e.widget.event_generate(does[e.keycode])
            return 'break'
    for kind in ('Entry', 'TEntry', 'TCombobox', 'Text'):
        root.bind_class(kind, '<Control-KeyPress>', press)
        root.bind_class(kind, '<Control-a>', press)


class Button(tk.Label):
    """A round button. Takes text, bg, fg, state, command and the rest of tk.Label; `bg` is the colour of the button itself."""

    def __init__(self, parent, text='', command=None, bg=ON, fg='#ffffff', size=10, bold=True, pady=6, padx=14, edge=None, **k):
        self.fill, self.command, self.enabled, self.over, self.edge = bg, command, True, False, edge
        self.back, self.ink, self.drawn = parent['bg'], fg, None
        super().__init__(parent, text=text, bg=self.back, fg=fg, font=(FONT, size, 'bold' if bold else 'normal'), compound='center', padx=0, pady=0, bd=0, cursor='hand2', **k)
        self.pad = padx, pady
        if MOVING:
            pills.add(self)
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
        lit = lambda c: '#%02x%02x%02x' % tuple(min(255, int(v // 256 * (.95 if LIGHT else 1.18)) + 6 * (not LIGHT)) for v in self.winfo_rgb(c)) if self.over and self.enabled else c
        fill = tuple(lit(c) for c in PILL) if fill == ON else lit(fill)
        key = w, self.need[1], fill
        if key != self.drawn:
            self.drawn = key
            self.picture = rounded(w, self.need[1], self.need[1] // 2, fill, self.back, self.edge or (RIM if self.fill == SOFT else None))
            tk.Label.configure(self, image=self.picture, width=self.need[0], height=self.need[1])      # asks for what the text needs, however wide it is drawn
        ink = self.ink
        if LIGHT:       # white letters on a colour, dark ones on what is pale, whatever was asked for
            pale = sum(self.winfo_rgb(self.fill)) > 3 * 45000
            ink = TEXT if pale and ink == '#ffffff' else '#ffffff' if not pale and ink == TEXT else ink
        tk.Label.configure(self, fg=ink if self.enabled else DIM)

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


def shade(root):
    """Covers the window with a darker picture of itself, for a sheet on top"""
    root.update_idletasks()
    w = tk.Label(root, bg=BG, bd=0, anchor='nw')
    try:
        import soft     # the window's own picture, not the screen's
        got = soft.Win().snap(root.winfo_rootx(), root.winfo_rooty(), root.winfo_width(), root.winfo_height(), window=int(root.wm_frame(), 16))
        im = Image.fromarray(got[:, :, [2, 1, 0]])
        w.im = ImageTk.PhotoImage(im.point([v * 7 // 10 for v in range(256)] * 3 if LIGHT else [v * 3 // 10 for v in range(256)] * 3))
        w.configure(image=w.im)
    except (AttributeError, OSError, ValueError, TypeError, MemoryError):      # then it is just dark
        pass
    w.place(x=0, y=0, relwidth=1, relheight=1)
    w.lift()
    return w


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
        t = b.tip = tk.Label(top, text=text() if callable(text) else text, bg=RAISED, fg=TEXT, font=(FONT, 12), justify='left', wraplength=460, padx=16, pady=12, highlightthickness=1, highlightbackground=ACCENT)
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
        if isinstance(x, (Button, Card)):
            x.paint()
        for c in x.winfo_children():
            every(c)
    every(w)


class NoFader:
    """In place of soft.Fader until the program puts that here: changes just happen."""
    on = busy = False
    over = staticmethod(lambda area, change, **k: change())
    cover = staticmethod(lambda *a, **k: False)
    park = staticmethod(lambda: None)


fader = NoFader()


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
                fader.uncover()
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
        over = self.winfo_containing(e.x_root, e.y_root)
        if hasattr(over, 'on_wheel') and str(over).startswith(str(self) + '.'):       # has its own use for it
            return over.on_wheel(e)
        if self.now and self.winfo_ismapped() and self.now.winfo_reqheight() > self.winfo_height():
            x, y = e.x_root - self.winfo_rootx(), e.y_root - self.winfo_rooty()
            if 0 <= x < self.winfo_width() and 0 <= y < self.winfo_height():
                self.up = max(0, self.up + (-60 if e.delta > 0 else 60))
                self.fit()


def tick(size, full, back):
    s = 8
    im = Image.new('RGB', (size * s, size * s), back)
    d, n = ImageDraw.Draw(im), size * s
    d.rounded_rectangle((s, s, n - s - 1, n - s - 1), 4 * s, fill=ON if full else SOFT, outline=ACCENT if full else '#c3b1cd' if LIGHT else '#55525f', width=s)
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
        for what, value in ((20, int(not LIGHT)), (35, c(BG)), (36, c(TEXT)), (34, c(EDGE))):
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
