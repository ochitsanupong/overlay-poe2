"""The sign of the program: a big O, alone as the icon and with "verlay" as the name; and the short opening with it."""
import math
import pathlib
import time
import tkinter as tk

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageTk

import theme

HERE = pathlib.Path(__file__).parent
BY = 'By CO2 Dev'
ROOM = 56      # px around the name in the opening, for the glow
S = 3       # drawn larger and made smaller, for smooth edges


def font(size):
    return ImageFont.truetype(str(HERE / 'font-bold.ttf'), size)


def ring(size):
    """The O, clear around it: light at the top left, deep purple below, and a spark of gold."""
    n = size * S
    wide = n * .19
    light = Image.linear_gradient('L').resize((n, n)).rotate(-35, resample=Image.BICUBIC, expand=False, fillcolor=255)
    im = Image.composite(Image.new('RGB', (n, n), '#8f63d8' if theme.LOOK in ('cute', 'dusk', 'dream') else '#5a1fe0'), Image.new('RGB', (n, n), '#f7a8c9' if theme.LOOK in ('cute', 'dusk', 'dream') else '#d9ccff'), light).convert('RGBA')
    mask = Image.new('L', (n, n), 0)
    d = ImageDraw.Draw(mask)
    edge = n * .03
    d.ellipse((edge, edge, n - edge, n - edge), fill=255)
    d.ellipse((edge + wide * .92, edge + wide, n - edge - wide * .92, n - edge - wide), fill=0)
    im.putalpha(mask)
    # the spark, with a gap to the ring
    x, y, r = n * .815, n * .205, n * .155
    star = lambda r: [(x + math.cos(math.pi / 4 * i) * (r if i % 2 == 0 else r * .3), y + math.sin(math.pi / 4 * i) * (r if i % 2 == 0 else r * .3)) for i in range(8)]
    hole = Image.new('L', (n, n), 255)
    ImageDraw.Draw(hole).polygon(star(r * 1.42), fill=0)
    im.putalpha(ImageChops.multiply(im.getchannel('A'), hole))
    ImageDraw.Draw(im).polygon(star(r), fill='#ffc857')
    return im.resize((size, size), Image.LANCZOS)


def icon(size):
    """The O on a dark tile, for the window, the taskbar and the exe"""
    n = size * S
    im = Image.new('RGBA', (n, n), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle((0, 0, n - 1, n - 1), round(n * .23), fill='#131316', outline='#6e39f7' if size > 24 else None, width=round(n * .02))
    im = im.resize((size, size), Image.LANCZOS)
    o = ring(round(size * (.82 if size > 24 else 1)))
    im.alpha_composite(o, ((size - o.width) // 2, (size - o.height) // 2))
    return im


def letters(text, size, colour):
    f = font(size)
    x0, y0, x1, y1 = f.getbbox(text)
    im = Image.new('RGBA', (x1 - x0 + 2, y1 - y0 + 2), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((1 - x0, 1 - y0), text, font=f, fill=colour)
    return im, f.getbbox('x')[3] - y0       # and where the line is that the letters stand on


def parts(high):
    """(the O, the rest of the name, where the rest goes, size of both together)"""
    o = ring(high)
    rest, foot = letters('verlay', round(high * .8), theme.TEXT)
    at = round(high * 1.06), round(high * .96) - foot
    return o, rest, at, (at[0] + rest.width, max(high, at[1] + rest.height))


def wordmark(high, back):
    """Overlay, the O larger than the rest, on one colour; small behind it, on the same line, who made it"""
    o, rest, at, size = parts(high)
    by, foot = letters(BY, round(high * .37), theme.DIM)
    im = Image.new('RGBA', (size[0] + round(high * .3) + by.width, size[1]), back)
    im.alpha_composite(o)
    im.alpha_composite(rest, (at[0], max(0, at[1])))
    im.alpha_composite(by, (size[0] + round(high * .3), round(high * .96) - foot))
    return im.convert('RGB')


class Turning(tk.Frame):
    """The name with an O that turns slowly, for as long as it is seen"""
    STEPS, EACH = 100, 45      # pictures of one turn; ms

    def __init__(self, parent, high, still=False):
        super().__init__(parent, bg=parent['bg'])
        rest, foot = letters('verlay', round(high * .8), theme.TEXT)
        self.at, self.shown = 0, {}
        self.big = ring(2 * high)
        self.o = tk.Label(self, bg=self['bg'], bd=0)
        self.o.pack(side='left', anchor='n')
        im = Image.new('RGBA', (rest.width, max(high, round(high * .96) - foot + rest.height)), self['bg'])
        im.alpha_composite(rest, (0, max(0, round(high * .96) - foot)))
        self.rest = ImageTk.PhotoImage(im.convert('RGB'), master=self)
        tk.Label(self, image=self.rest, bg=self['bg'], bd=0).pack(side='left', anchor='n', padx=(round(high * .05), 0))
        self.high, self.still = high, still
        self.turn()

    def turn(self):
        if self.at not in self.shown:
            o = self.big.rotate(-360 * self.at / self.STEPS, resample=Image.BICUBIC).resize((self.high, self.high), Image.LANCZOS)
            im = Image.new('RGBA', o.size, self['bg'])
            im.alpha_composite(o)
            self.shown[self.at] = ImageTk.PhotoImage(im.convert('RGB'), master=self)
        self.o.configure(image=self.shown[self.at])
        self.at = (self.at + 1) % self.STEPS
        if not self.still:
            self.after(self.EACH, self.turn)


class Intro:
    """The O draws itself, the name follows, then who made it. Lies in the window until the pages are there."""
    LAST = 1.15

    def __init__(self, root):
        self.root = root
        root.update()
        self.w, self.h = root.winfo_width(), root.winfo_height()
        high = max(60, min(170, self.w // 9))
        self.o, self.rest, at, (wide, tall) = parts(high)
        self.by, _ = letters(BY, max(12, round(high * .14)), theme.DIM)
        self.high, self.at = high, (at[0], at[1])
        self.size = wide + 2 * ROOM, tall + self.by.height + high // 3 + 2 * ROOM
        glow = Image.new('RGBA', self.size, (110, 57, 247, 0))
        mask = Image.new('L', self.size, 0)
        ImageDraw.Draw(mask).ellipse((ROOM, ROOM, ROOM + high, ROOM + high), outline=120, width=high // 5)
        glow.putalpha(mask.filter(ImageFilter.GaussianBlur(high / 9)))
        self.glow = glow
        self.label = tk.Label(root, bg=theme.BG, bd=0)
        self.label.place(relx=.5, rely=.47, anchor='center')

    def frame(self, t):
        """How it looks t of the way, 0 to 1"""
        soft = lambda a, b: 1 - (1 - min(1, max(0, (t - a) / (b - a)))) ** 3
        im = Image.new('RGBA', self.size, theme.BG)
        n, turn = self.high, soft(0, .55)
        if turn > 0:
            o = self.o
            if turn < 1:
                part = Image.new('L', o.size, 0)
                ImageDraw.Draw(part).pieslice((-n, -n, 2 * n, 2 * n), -90, -90 + 360 * turn, fill=255)
                o = o.copy()
                o.putalpha(ImageChops.multiply(o.getchannel('A'), part))
            im.alpha_composite(self.dim(self.glow, soft(.4, 1)))
            im.alpha_composite(o, (ROOM, ROOM))
        for what, x, y, a, b, way in ((self.rest, ROOM + self.at[0], ROOM + self.at[1], .35, .75, -n // 6), (self.by, (self.size[0] - self.by.width) // 2, self.size[1] - self.by.height - ROOM, .6, 1, 0)):
            k = soft(a, b)
            if k > 0:
                im.alpha_composite(self.dim(what, k), (round(x + way * (1 - k)), max(0, y)))
        return im.convert('RGB')

    @staticmethod
    def dim(im, k):
        if k >= 1:
            return im
        im = im.copy()
        im.putalpha(im.getchannel('A').point(lambda v: round(v * k)))
        return im

    def play(self):
        start = time.perf_counter()
        while True:
            t = min(1, (time.perf_counter() - start) / self.LAST)
            self.picture = ImageTk.PhotoImage(self.frame(t), master=self.root)
            self.label.configure(image=self.picture)
            self.root.update()
            if t >= 1:
                break
            time.sleep(.008)
        # the same as one picture over the whole window: what is made under it is not seen
        whole = Image.new('RGB', (self.w, self.h), theme.BG)
        last = self.frame(1)
        whole.paste(last, (self.label.winfo_x(), self.label.winfo_y()))
        self.covered = (self.root.winfo_width(), self.root.winfo_height()) == (self.w, self.h) and theme.fader.cover(self.root, whole, hold=30)

    def leave(self):
        """The program is there: the name fades away over it."""
        self.label.destroy()
        if self.covered:
            theme.fader.uncover(last=.45)
