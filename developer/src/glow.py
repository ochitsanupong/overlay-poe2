"""A light that runs along the lines of the cards, and a glint over the main buttons now and then, for a look that has them.
Each side of a card gets a narrow canvas with the line on it; only the light on it moves, so little is painted again. It lies under all that is in the card."""
import ctypes
import time
import tkinter as tk

import numpy as np
from PIL import Image, ImageTk

import theme

DEEP, LONG = 10, 190          # px: how far a light reaches into the card, and its length with the tail
IN, METAL = 16, 35              # px at each corner that are left out; where it has metal on it
PARTS = 10              # the line changes its colour from left to right: pictures of the light for so many parts of it
TWO = 1500              # px around a card that has two lights
SPEED = 230             # px in a second
MOST, LEAST = 14, 4     # cards with a light at the same time, the largest: as many as the computer draws with ease
EASY, HARD = 6, 13      # ms of a picture: more cards below, fewer above
FAST, SLOW, STILL = 40, 80, 500         # ms of a picture: while the program is used, while something else is, and when nothing moves
EVERY, SWEEP, STEPS = 5, .75, 14          # s between two glints and s that one takes; its pictures


def light():
    """The light on the upper side, running to the right"""
    along = np.linspace(0, 1, LONG) ** 2.2
    along[-14:] *= np.linspace(1, 0, 14) ** .7
    deep = np.array([.5, 1, .85, .46, .32, .23, .16, .1, .06, .03])[:DEEP]
    a = along[None, :] * deep[:, None]
    out = np.empty((DEEP, LONG, 4), np.uint8)
    for i, (tail, head) in enumerate(((168, 250), (84, 236), (255, 255))):
        out[:, :, i] = tail + (head - tail) * along ** 1.5
    out[:, :, 3] = a * 255
    return Image.fromarray(out)


TURN = None, Image.ROTATE_270, Image.ROTATE_180, Image.ROTATE_90       # for the upper, right, lower and left side


def glint(im):
    """The pictures of a button while a band of light goes over it"""
    a = np.asarray(im).astype(np.float32)
    h, w = a.shape[:2]
    inside = np.clip((a.max(2) - 60) / 60, 0, 1)        # not what is around it
    x = np.arange(w)[None, :] + np.arange(h)[::-1, None] * .6
    wide = max(16, w * .09)
    out = []
    for i in range(STEPS):
        at = -2 * wide + (w + h * .6 + 4 * wide) * i / (STEPS - 1)
        k = (np.exp(-((x - at) / wide) ** 2) * .42 * inside)[:, :, None]
        out.append(ImageTk.PhotoImage(Image.fromarray((a + (255 - a) * k).astype(np.uint8))))
    return out


class Lights:
    def __init__(self, root):
        self.root, self.cost, self.began = root, 3, time.perf_counter()
        im = light()
        self.lights, self.ready = [im.transpose(t) if t is not None else im for t in TURN], {}
        self.shown, self.looked, self.glints, self.lit, self.most = [], 0, {}, False, 8
        try:
            self.front = ctypes.windll.user32.GetForegroundWindow
            self.front.restype = ctypes.c_void_p
        except AttributeError:
            self.front = lambda: None
        self.run()

    def light(self, im, back, side, part):
        """The light with the line of the card under it, not see-through: that is painted many times faster"""
        key = im.size, back, side, part
        if key not in self.ready:
            if len(self.ready) > 700:
                self.ready.clear()
            (w, h), over = im.size, self.lights[side]
            if side % 2:
                strip = im.crop((w - DEEP if side == 1 else 0, h // 2, w if side == 1 else DEEP, h // 2 + 1))
            else:
                x = min(w - METAL - 1, max(METAL, round((part + .5) / PARTS * w)))
                strip = im.crop((x, 0 if side == 0 else h - DEEP, x + 1, DEEP if side == 0 else h))
            under = strip.resize(over.size).convert('RGBA')
            under.alpha_composite(over)
            self.ready[key] = ImageTk.PhotoImage(under.convert('RGB'), master=self.root)
        return self.ready[key]

    def sides(self, card):
        """[(canvas, its two lights, its length, where on the way around the card it starts)] of a card, made when it is first seen or was drawn anew"""
        picture = card.under.picture
        if getattr(card, 'sides', None) and card.sides[0] is picture:
            return card.sides[1]
        self.drop(card)
        im, (w, h), out = picture.im, picture.im.size, []
        n = METAL if w > 330 and h > 130 else IN
        for i, (x, y, wide, high, start) in enumerate(((n, 0, w - 2 * n, DEEP, n), (w - DEEP, n, DEEP, h - 2 * n, w + n), (n, h - DEEP, w - 2 * n, DEEP, w + h + n), (0, n, DEEP, h - 2 * n, 2 * w + h + n))):
            c = tk.Canvas(card, width=wide, height=high, highlightthickness=0, bd=0, bg=card['bg'])
            c.corner = True
            c.back = ImageTk.PhotoImage(im.crop((x, y, x + wide, y + high)), master=self.root)
            c.create_image(0, 0, image=c.back, anchor='nw')
            two = [c.create_image(-9999, 0, anchor='nw') for _ in range(2 if w + h > TWO / 2 else 1)]
            c.bind('<Button-1>', lambda e, card=card: card.event_generate('<Button-1>'))
            c.place(x=x, y=y, width=wide, height=high, bordermode='outside')
            tk.Misc.lower(c)
            out.append((c, two, [None, None], wide if i % 2 == 0 else high, start))
        card.under.lower()
        card.sides = picture, out
        return out

    @staticmethod
    def drop(card):
        for c, *_ in (getattr(card, 'sides', None) or (0, ()))[1]:
            c.destroy()
        card.sides = None

    def find(self):
        """The cards that are seen now"""
        seen = []
        for card in list(theme.cards):
            try:
                if card.winfo_viewable() and card.under and card.under.winfo_manager() and getattr(card.under, 'picture', None):
                    w, h = card.winfo_width(), card.winfo_height()
                    if w > 150 and h > 40:
                        seen.append((w * h, id(card), card))
                elif getattr(card, 'sides', None) and not card.under.winfo_manager():       # marked with a colour now
                    self.drop(card)
            except tk.TclError:
                theme.cards.discard(card)
        self.most = min(MOST, self.most + 1) if self.cost < EASY else max(LEAST, self.most - 1) if self.cost > HARD else self.most
        before, self.shown = self.shown, [c for *_, c in sorted(seen, key=lambda c: c[:2], reverse=True)[:self.most]]
        for card in before:
            if card not in self.shown:
                try:
                    self.drop(card)
                except tk.TclError:
                    pass

    def move(self, now):
        for card in self.shown:
            try:
                im = card.under.picture.im
                w, h = im.size
                around = 2 * (w + h)
                head = (now * SPEED + id(card) // 64 % 997 * 3) % around
                for i, (c, two, off, long, start) in enumerate(self.sides(card)):
                    for k, item in enumerate(two):
                        at = (head + k * around / 2 - start) % around
                        if at < long + LONG:
                            x = round(at - LONG if i < 2 else long - at)
                            c.coords(item, *((x, 0) if i % 2 == 0 else (0, x)))
                            part = 0 if i % 2 else min(PARTS - 1, max(0, int((x + LONG / 2) / long * PARTS)))
                            if off[k] != part:
                                off[k] = part
                                c.itemconfigure(item, image=self.light(im, card['bg'], i, part))
                        elif off[k] is not None:
                            c.coords(item, -9999, 0)
                            off[k] = None
            except (AttributeError, tk.TclError):       # it is gone, or is being made
                card.sides = None

    def buttons(self, now):
        """A glint over the main buttons"""
        t = now % EVERY
        if t > SWEEP and not self.lit:
            return
        i = int(t / SWEEP * STEPS)
        self.lit = i < STEPS
        for b in list(theme.pills):
            try:
                if b.fill != theme.ON or not b.enabled or not b.winfo_viewable() or not hasattr(b.picture, 'im'):
                    continue
                if self.lit and not b.over:
                    key = b.drawn
                    if key not in self.glints:
                        if len(self.glints) > 40:
                            self.glints.clear()
                        self.glints[key] = glint(b.picture.im)
                    tk.Label.configure(b, image=self.glints[key][i])
                else:
                    tk.Label.configure(b, image=b.picture)
            except (AttributeError, tk.TclError):
                theme.pills.discard(b)

    def run(self):
        wait = STILL
        try:
            if theme.fader.on and self.root.state() in ('normal', 'zoomed'):
                t = time.perf_counter()
                now = t - self.began
                if t - self.looked > .25:
                    self.looked = t
                    self.find()
                if not getattr(theme.fader, 'busy', False):
                    self.move(now)
                    self.buttons(now)
                self.root.update_idletasks()
                self.cost += ((time.perf_counter() - t) * 1000 - self.cost) * .1
                front = self.front() == int(self.root.wm_frame(), 16)
                wait = min(250, round(max(FAST, self.cost * 5) if front else max(SLOW, self.cost * 14)))        # a slow computer gets fewer pictures: never much of its time
            elif self.shown:
                for card in self.shown:
                    self.drop(card)
                self.shown = []
        except tk.TclError:
            if not self.root.children:
                return
        self.root.after(wait, self.run)
