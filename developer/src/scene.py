"""The moving picture behind the pages, for a look that has one. The colour of the pages is made see-through and a second window with the picture
lies right under the program: cards and buttons stay as they are, the scene is seen between them. Drawn for this program, nothing of it is from the game.
A picture of the player's own may take its place; it stays on this computer."""
import ctypes
import math
import pathlib
import random
import time
import tkinter as tk
from ctypes import wintypes

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageTk

import prices
import theme

HERE = pathlib.Path(__file__).parent
FIRES = (.3535, .862), (.7773, .868)     # the torches in backdrop.jpg, as parts of it
SPARKS = 46
FAST, SLOW = 50, 110        # ms of a picture: while the program is used, and while something else is, as the game
CROWS = 5
OURS = '-'      # the setting that says: the picture of the program, whatever lies in the cache folder
GLASS = .86         # how much the cards cover what is behind them
STILL = 700                 # ms between looks at the window when nothing moves
FLAMES = 10


def flames(size, n=FLAMES):
    """Pictures of a small fire with its light, clear around it"""
    out = []
    w, h, s = size, round(size * 1.5), 3
    for i in range(n):
        turn = 2 * math.pi * i / n
        im = Image.new('RGBA', (w * s, h * s), (0, 0, 0, 0))
        for part, colour, soft in ((1, (196, 62, 16, 215), 5), (.68, (244, 132, 34, 235), 3.4), (.38, (255, 222, 140, 245), 2)):
            m = Image.new('L', im.size, 0)
            half, high = w * s * .27 * part, h * s * (.56 + .10 * math.sin(turn + part * 5)) * (.45 + .55 * part)
            foot, middle = h * s * .86, w * s / 2
            lean = lambda k: math.sin(turn * 1 + k * 3.2 + part) * w * s * .10 * k
            side = [k / 12 for k in range(13)]
            wide = lambda k: half * (1 - k) ** .75 * (1 + .55 * math.sin(math.pi * min(1, k * 1.6)))
            points = [(middle - wide(k) + lean(k), foot - high * k) for k in side] + [(middle + wide(k) + lean(k), foot - high * k) for k in reversed(side)]
            ImageDraw.Draw(m).polygon(points, fill=colour[3])
            m = m.filter(ImageFilter.GaussianBlur(soft * s * size / 60))
            im.alpha_composite(Image.merge('RGBA', [Image.new('L', im.size, c) for c in colour[:3]] + [m]))
        out.append(im.resize((w, h), Image.LANCZOS))
    return out


def spark(size, strength):
    s = 6
    n = size * 3
    im = Image.new('L', (n * s, n * s), 0)
    ImageDraw.Draw(im).ellipse((size * s, size * s, 2 * size * s, 2 * size * s), fill=255)
    glow = im.filter(ImageFilter.GaussianBlur(size * s * .55)).point(lambda v: min(255, round(v * 1.1)))
    a = ImageChops.lighter(glow, im.filter(ImageFilter.GaussianBlur(s * .7))).resize((n, n), Image.LANCZOS).point(lambda v: round(v * strength))
    return Image.merge('RGBA', (Image.new('L', (n, n), 255), Image.new('L', (n, n), round(120 + 70 * strength)), Image.new('L', (n, n), 46), a))


def crow(size, n=8):
    """Pictures of a small dark bird far away, one for each part of a beat of its wings"""
    out, s = [], 6
    w, h = size, round(size * .8)
    for i in range(n):
        beat = math.sin(2 * math.pi * i / n)
        im = Image.new('L', (w * s, h * s), 0)
        d = ImageDraw.Draw(im)
        for side, near in ((-1, 1), (1, .86)):      # it flies to the right and a little toward us: one wing looks longer
            at = lambda x, y: ((.5 + side * x * near) * w * s, (.52 + y) * h * s)
            bend, tip = -.20 * beat - .07, -.34 * beat + .05 * (1 - abs(beat))
            front = [(.0, -.035), (.10, bend * .55 - .02), (.20, bend - .02), (.33, (bend + tip) / 2 - .03), (.48, tip)]
            back = [(.42, tip * .8 + bend * .2 + .05), (.40, tip * .72 + bend * .28 + .045), (.34, (bend + tip) / 2 + .085), (.31, (bend + tip) / 2 + .075), (.24, bend + .125), (.12, bend * .5 + .12), (.0, .06)]
            d.polygon([at(*p) for p in front + back], fill=255)
        at = lambda x, y: (x * w * s, y * h * s)
        d.polygon([at(*p) for p in ((.70, .53), (.63, .485), (.56, .47), (.46, .49), (.36, .56), (.29, .60), (.31, .645), (.42, .62), (.54, .60), (.62, .555))], fill=255)     # beak, head, body, tail
        a = im.resize((w, h), Image.LANCZOS).point(lambda v: round(v * .88))
        out.append(Image.merge('RGBA', [Image.new('L', (w, h), c) for c in (7, 6, 10)] + [a]))
    return out


def picture(own):
    """The player's own picture: the chosen one, or one that lies in the cache folder as backdrop.png or backdrop.jpg. None: the one of the program."""
    if own == OURS:
        return None
    lies = [own] if own else [str(prices.DIR / f'backdrop.{e}') for e in ('png', 'jpg')]
    return next((p for p in lies if pathlib.Path(p).is_file()), None)


def cover(im, w, h):
    """(the picture so large that it fills the window, what is cut off at the left and top, how much larger)"""
    k = max(w / im.width, h / im.height)
    big = im.resize((max(w, round(im.width * k)), max(h, round(im.height * k))), Image.LANCZOS)
    x, y = (big.width - w) // 2, big.height - h if k * im.height > h else 0
    return big.crop((x, y, x + w, y + h)), x, y, k


class Scene:
    def __init__(self, root, own=None):
        """own: path of the player's picture, or None. Raises where the window cannot be made see-through."""
        self.root, self.size, self.moving, self.tick, self.cost = root, None, [], 0, 5
        own = picture(own)
        self.fires, self.own = FIRES, bool(own)
        try:
            self.source = Image.open(own or HERE / 'backdrop.jpg').convert('RGB')
        except (OSError, ValueError) as e:
            print('picture not opened:', e)
            self.source, self.own = Image.open(HERE / 'backdrop.jpg').convert('RGB'), False
        if self.own:        # quiet enough for the letters on it
            self.source.thumbnail((3840, 2160), Image.LANCZOS)
            self.source, self.fires = ImageEnhance.Brightness(self.source).enhance(.62), ()
        root.attributes('-transparentcolor', theme.BG, '-alpha', GLASS)
        theme.fader.kept.clear()
        theme.fader.behind = self.part
        w = self.win = tk.Toplevel(root, bg=theme.BG)
        w.withdraw()
        w.overrideredirect(True)
        self.page = tk.Canvas(w, bg=theme.BG, highlightthickness=0, bd=0)
        self.page.pack(fill='both', expand=True)
        w.update_idletasks()
        self.user = ctypes.windll.user32
        self.user.GetWindow.restype = self.user.GetAncestor.restype = self.user.GetForegroundWindow.restype = wintypes.HWND
        self.me, self.it = self.handle(w), None
        style = self.user.GetWindowLongW(wintypes.HWND(self.me), -20)
        self.user.SetWindowLongW(wintypes.HWND(self.me), -20, style | 0x08000000 | 0x80)     # never takes the focus, not in the taskbar
        root.bind('<Configure>', lambda e: e.widget is root and self.follow(), add='+')
        root.bind('<FocusIn>', lambda e: e.widget is root and self.follow(), add='+')
        self.sparks = [ImageTk.PhotoImage(spark(n, k), master=w) for n in (2, 3, 4) for k in (.45, .75, 1)]
        self.birds = [[ImageTk.PhotoImage(f, master=w) for f in crow(n)] for n in (20, 28, 38)]
        self.run()

    def handle(self, w):
        return self.user.GetAncestor(wintypes.HWND(w.winfo_id()), 2)

    def part(self, rect):
        """(what of the picture lies there on the screen, GLASS), for the soft changes of the pages"""
        x, y, w, h = rect
        x, y = x - self.root.winfo_rootx(), y - self.root.winfo_rooty()
        out = self.flat[max(0, y):y + h, max(0, x):x + w] if self.size else None
        return (out.copy(), GLASS) if out is not None and out.shape[:2] == (h, w) else None

    def follow(self):
        """Under the program, as large as its inside."""
        r, u = self.root, self.user
        if r.state() not in ('normal', 'zoomed') or not r.winfo_viewable():
            if self.win.state() != 'withdrawn':
                self.win.withdraw()
            return False
        x, y, w, h = r.winfo_rootx(), r.winfo_rooty(), r.winfo_width(), r.winfo_height()
        if w < 50 or h < 50:
            return False
        self.it = self.it or self.handle(r)
        if self.size != (w, h):
            self.size = w, h
            self.paint(w, h)
        if self.win.state() == 'withdrawn':
            self.win.deiconify()
            self.place = None
        under = u.GetWindow(wintypes.HWND(self.it), 2)      # the next one below
        if (x, y, w, h) != getattr(self, 'place', None) or under != self.me:
            self.place = x, y, w, h
            u.SetWindowPos(wintypes.HWND(self.me), wintypes.HWND(self.it), x, y, w, h, 0x10 | 0x200)      # not activated, its owner stays where it is
        return True

    def paint(self, w, h):
        c = self.page
        c.delete('all')
        im, left, top, k = cover(self.source, w, h)
        self.flat = np.asarray(im)[:, :, ::-1]
        self.back = ImageTk.PhotoImage(im, master=self.win)
        c.create_image(0, 0, image=self.back, anchor='nw')
        self.torches = []
        big = max(26, round(74 * k))
        self.fire = [ImageTk.PhotoImage(f, master=self.win) for f in flames(big)] if self.fires else []
        for i, (x, y) in enumerate(self.fires):
            at = x * self.source.width * k - left, y * self.source.height * k - top
            self.torches.append((c.create_image(at[0], at[1] + big * .16, image=self.fire[0], anchor='s'), i * 4))
        self.moving = [self.born(w, h, True) for _ in range(SPARKS)]
        self.flock = [self.bird(w, h, True) for _ in range(CROWS)]

    def bird(self, w, h, anywhere=False, item=None):
        """[canvas item, x, y, speed, size, phase, how long it glides] of a crow that comes from the left"""
        n = random.choice((0, 0, 1, 1, 2))
        x, y = random.uniform(0, w) if anywhere else -random.uniform(40, w * .9), random.uniform(.05, .42) * h
        item = item or self.page.create_image(x, y, image=self.birds[n][0])
        self.page.coords(item, x, y)
        return [item, x, y, 1.5 + n * .7 + random.uniform(0, .6), n, random.uniform(0, 60), random.uniform(18, 40)]

    def born(self, w, h, anywhere=False, spark=None):
        """[canvas item, x, y, speed up, sway, its phase, size] of a spark that starts low"""
        n = random.choices((0, 1, 2), (5, 3, 1))[0]
        x, y = random.uniform(0, w), random.uniform(0, h) if anywhere else h + random.uniform(4, 60)
        item = spark[0] if spark else self.page.create_image(x, y, image=self.sparks[n * 3])
        self.page.coords(item, x, y)
        return [item, x, y, random.uniform(.5, 1.5) * (1 + n * .35), random.uniform(.2, .9), random.uniform(0, 6.3), n]

    def step(self, part):
        """part: how much longer than FAST the last picture was seen"""
        c, (w, h) = self.page, self.size
        self.tick += 1
        for i, s in enumerate(self.moving):
            item, x, y, up, sway, phase, n = s
            y -= up * part * h / 620
            phase += .05 * part
            x += math.sin(phase) * sway * part + .22 * part
            if y < -20 or x > w + 20:
                s[:] = self.born(w, h, spark=s)
                continue
            s[1], s[2], s[5] = x, y, phase
            c.coords(item, x, y)
            if (self.tick + i) % 5 == 0:        # they glimmer, and fade while they rise
                bright = (y / h) * .8 + .35 * math.sin(phase * 3 + i)
                c.itemconfigure(item, image=self.sparks[n * 3 + (2 if bright > .62 else 1 if bright > .3 else 0)])
        for b in self.flock:
            item, x, y, speed, n, phase, glide = b
            x, phase = x + speed * part, phase + part
            if x > w + 60:
                b[:] = self.bird(w, h, item=item)
                continue
            b[1], b[5] = x, phase
            c.coords(item, x, y + math.sin(phase * .045) * 14)
            beats = phase % (glide + 48) < 48       # some beats of the wings, then it glides
            c.itemconfigure(item, image=self.birds[n][int(phase) % 8 if beats else 1])
        for item, first in self.torches:
            c.itemconfigure(item, image=self.fire[(self.tick * (2 if part > 1.5 else 1) // 2 + first) % FLAMES])

    def run(self):
        wait = STILL
        try:
            if self.follow() and theme.fader.on:
                front = self.user.GetForegroundWindow() == self.it
                wait = min(260, round(max(FAST, self.cost * 5) if front else max(SLOW, self.cost * 14)))     # a slow computer gets fewer pictures: never much of its time, least while the game is played
                t = time.perf_counter()
                self.step(wait / FAST)
                self.win.update_idletasks()
                self.cost += ((time.perf_counter() - t) * 1000 - self.cost) * .1
        except tk.TclError:
            return
        self.root.after(wait, self.run)
