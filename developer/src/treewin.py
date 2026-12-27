"""The passive tree, drawn from the points that a build has: drag to move, wheel to come closer. Data: tools/tree_data.py"""
import json
import math
import pathlib
import tkinter as tk

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageTk

import theme
from theme import FONT, GOLD, TEXT

HERE = pathlib.Path(__file__).parent
SIZE = (30, 52, 78, 52, 0, 0)       # radius in the tree of a small point, notable, keystone, jewel, (not used), start
NEAR = .42      # closest zoom, px for one unit of the tree
OFF, WIRE, WELL = (86, 74, 74), (58, 50, 50), (14, 11, 11)      # not taken: points, lines; the ground (BGR)


def bgr(colour):
    return tuple(int(colour[i:i + 2], 16) for i in (5, 3, 1))


class Tree:
    """The data, read once"""
    one = None

    def __init__(self):
        d = json.loads((HERE / 'tree.json').read_text(encoding='utf-8'))
        self.stats, self.nodes, self.lines = d['stats'], {int(k): v for k, v in d['nodes'].items()}, []
        for a, b, *mid in d['lines']:
            p, q = self.nodes[a][:2], self.nodes[b][:2]
            if mid:
                u, v = (math.atan2(o[1] - mid[1], o[0] - mid[0]) for o in (p, q))
                v = u + (v - u + math.pi) % (2 * math.pi) - math.pi       # the short way round
                r, n = math.dist(p, mid), max(3, round(abs(v - u) * 9))
                at = np.linspace(u, v, n)
                points = np.stack([mid[0] + r * np.cos(at), mid[1] + r * np.sin(at)], 1)
            else:
                points = np.array([p, q], float)
            self.lines.append((a, b, points))

    @classmethod
    def get(cls):
        cls.one = cls.one or cls()
        return cls.one


class View(tk.Canvas):
    """x, y: points of the two builds; colours: of what only the first has, only the second, and both. moved(at) is called with where it looks, to give back as `at`"""

    def __init__(self, parent, width, height, x, y, colours, at=None, moved=lambda at: None):
        super().__init__(parent, width=width, height=height, bg='#0b0b0e', highlightthickness=0, cursor='fleur')
        width, height = max(200, width), max(200, height)       # the page may not be on the screen yet
        self.configure(width=width, height=height)
        t = self.tree = Tree.get()
        self.touched = False        # by the player
        self.w, self.h, self.moved = width, height, moved
        x, y = ({int(n) for n in s if n.isdecimal()} & t.nodes.keys() for s in (x, y))
        kinds = {t.nodes[n][5] for n in x | y} | {''}       # ascendancies that one of them has
        shown = [n for n, v in t.nodes.items() if v[5] in kinds and (not v[6] or n in x or n in y)]
        shown.sort(key=lambda n: (n in x or n in y, t.nodes[n][2]))
        ink = lambda a, b=None: 3 if all(n in x and n in y for n in (a, b or a)) else 1 if all(n in x for n in (a, b or a)) else 2 if all(n in y for n in (a, b or a)) else 0
        self.ids, self.at_nodes = np.array(shown), np.array([t.nodes[n][:2] for n in shown], float)
        self.kind, self.ink = np.array([t.nodes[n][2] for n in shown]), np.array([ink(n) for n in shown])
        known = set(shown)
        lines = sorted(((ink(a, b), p) for a, b, p in t.lines if a in known and b in known), key=lambda l: l[0])
        self.points, self.cuts = np.concatenate([p for _, p in lines]), np.cumsum([len(p) for _, p in lines])[:-1]
        self.lines, self.box = np.array([i for i, _ in lines]), np.array([(*p.min(0), *p.max(0)) for _, p in lines])
        self.colours = OFF, *map(bgr, colours)
        self.taken = self.at_nodes[self.ink > 0]
        self.image, self.job, self.held, self.told = self.create_image(0, 0, anchor='nw'), None, None, None
        if at:
            self.cx, self.cy, self.zoom = at
        else:
            self.fit()
        self.bind('<ButtonPress-1>', self.press)
        self.bind('<B1-Motion>', self.drag)
        self.bind('<ButtonRelease-1>', lambda e: setattr(self, 'held', None))
        self.bind('<Motion>', self.hover)
        self.bind('<Leave>', lambda e: self.say(None))
        self.draw()

    at = property(lambda self: (self.cx, self.cy, self.zoom))

    def fit(self):
        """Everything that is taken fits in"""
        p = self.taken if len(self.taken) else self.at_nodes
        (x0, y0), (x1, y1) = p.min(0), p.max(0)
        self.cx, self.cy = (x0 + x1) / 2, (y0 + y1) / 2
        self.zoom = min(self.w / (x1 - x0 + 900), self.h / (y1 - y0 + 900), NEAR)

    def whole(self):
        self.fit()
        self.later()

    def go(self, name):
        """To the point with this name, close by"""
        at = [p for n, p, i in zip(self.ids, self.at_nodes, self.ink) if i and self.tree.nodes[int(n)][3] == name]
        if at:
            (self.cx, self.cy), self.zoom = at[0], max(self.zoom, .16)
            self.later()

    def later(self):
        self.touched = True
        if not self.job:
            self.job = self.after(8, self.draw)

    def press(self, e):
        self.held = e.x, e.y
        self.say(None)

    def drag(self, e):
        if self.held:
            self.cx -= (e.x - self.held[0]) / self.zoom
            self.cy -= (e.y - self.held[1]) / self.zoom
            self.held = e.x, e.y
            self.later()

    def on_wheel(self, e):
        """Closer or further, around the mouse. Called by theme.Stage."""
        x, y = e.x_root - self.winfo_rootx() - self.w / 2, e.y_root - self.winfo_rooty() - self.h / 2
        new = min(NEAR, max(min(self.w, self.h) / 52000, self.zoom * (1.25 if e.delta > 0 else .8)))
        self.cx += x / self.zoom - x / new
        self.cy += y / self.zoom - y / new
        self.zoom = new
        self.say(None)
        self.later()

    def spot(self, p):
        return (p - (self.cx, self.cy)) * self.zoom + (self.w / 2, self.h / 2)

    def draw(self):
        self.job = None
        im, z = np.full((self.h, self.w, 3), WELL, np.uint8), self.zoom
        x0, y0, x1, y1 = self.cx - self.w / 2 / z, self.cy - self.h / 2 / z, self.cx + self.w / 2 / z, self.cy + self.h / 2 / z
        b = self.box
        see = (b[:, 2] > x0) & (b[:, 0] < x1) & (b[:, 3] > y0) & (b[:, 1] < y1)
        parts = np.split((self.spot(self.points) * 8).astype(np.int32), self.cuts)
        for i in range(4):
            some = [parts[n] for n in np.flatnonzero(see & (self.lines == i))]
            if some:
                cv2.polylines(im, some, False, self.colours[i] if i else WIRE, max(1, round((14 if i else 8) * z)) if not i else max(2, round(18 * z)), cv2.LINE_AA, 3)
        p = self.spot(self.at_nodes)
        see = (p[:, 0] > -40) & (p[:, 0] < self.w + 40) & (p[:, 1] > -40) & (p[:, 1] < self.h + 40)
        names = []
        for n in np.flatnonzero(see):
            kind, ink = self.kind[n], self.ink[n]
            if kind == 5 and not ink:
                continue
            r = max(SIZE[kind] * z, ((1.2, 1.7, 2.4, 1.7, 1, 2)[kind] + (1.4 if ink else 0)))
            at, c = (int(p[n, 0] * 8), int(p[n, 1] * 8)), self.colours[ink]
            if ink and kind in (1, 2, 3):
                cv2.circle(im, at, int((r + max(2, 14 * z)) * 8), tuple(v // 3 for v in c), -1, cv2.LINE_AA, 3)
            cv2.circle(im, at, int(r * 8), c, -1, cv2.LINE_AA, 3)
            if r > 5:       # a ring, with the inside darker
                cv2.circle(im, at, int(r * 5.6), tuple(v // 2 for v in c) if ink else (34, 29, 29), -1, cv2.LINE_AA, 3)
            if ink and kind in (1, 2) and z > .055:
                names.append((p[n], r, ink, self.tree.nodes[int(self.ids[n])][3]))
        picture = Image.fromarray(im[:, :, ::-1])
        if names:
            d, f = ImageDraw.Draw(picture), ImageFont.truetype(str(HERE / 'font-bold.ttf'), max(11, min(17, round(110 * z))))
            full = []
            for (x, y), r, ink, name in sorted(names, key=lambda o: o[2] == 3):     # what differs goes first where names would lie over each other
                x0, y0, x1, y1 = d.textbbox((x, y + r + 3), name, font=f, anchor='mt')
                if any(x0 < o[2] and x1 > o[0] and y0 < o[3] and y1 > o[1] for o in full):
                    continue
                full.append((x0, y0, x1, y1))
                d.text((x, y + r + 3), name, font=f, fill=self.colours[ink][::-1], anchor='mt', stroke_width=2, stroke_fill='#0b0b0e')
        self.picture = ImageTk.PhotoImage(picture, master=self)
        self.itemconfigure(self.image, image=self.picture)
        if self.touched:
            self.moved(self.at)

    def hover(self, e):
        p = self.spot(self.at_nodes)
        d = np.hypot(p[:, 0] - e.x, p[:, 1] - e.y)
        n = int(np.argmin(d))
        self.say(n if d[n] < max(9, SIZE[self.kind[n]] * self.zoom + 3) and self.kind[n] != 5 else None, e)

    def say(self, n, e=None):
        """What a point gives, beside the mouse"""
        if n == self.told:
            return
        self.told = n
        self.delete('tip')
        if n is None:
            return
        v = self.tree.nodes[int(self.ids[n])]
        a = self.create_text(0, 0, text=v[3], fill=GOLD, font=(FONT, 12, 'bold'), anchor='nw', tags='tip')
        self.create_text(0, self.bbox(a)[3] + 2, text='\n'.join(self.tree.stats[s] for s in v[4]), fill=TEXT, font=(FONT, 11), anchor='nw', width=380, tags='tip')
        x0, y0, x1, y1 = self.bbox('tip')
        self.tag_lower(self.create_rectangle(x0 - 10, y0 - 6, x1 + 10, y1 + 6, fill=theme.RAISED, outline=theme.EDGE, tags='tip'), a)
        w, h = x1 - x0 + 20, y1 - y0 + 12
        x = e.x + 18 if e.x + 18 + w < self.w else e.x - 18 - w
        self.move('tip', max(0, x) + 10 - x0, max(0, min(e.y + 12, self.h - h)) + 6 - y0)
