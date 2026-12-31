"""Price labels over the Ritual Favours window, the Expedition rune book, the special stash tabs and the Currency Exchange list in Path of Exile 2. Run: python src/app.py

Looks at the screen once for each key press of the player, never by itself: no game memory, no game files, no clicks or keys sent to the game.
"""
import copy
import ctypes
import os

os.environ.setdefault('OPENBLAS_NUM_THREADS', '2')   # before numpy loads: leave the CPU to the game

import pathlib
import re
import time
import tkinter as tk
from ctypes import wintypes

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageGrab, ImageTk

import digits
import exchange
import expedition
import hotkeys
import match as M
import sell
import stash
import theme

TITLE = 'Path of Exile 2'
# GGG's policy for tools: "Reading from the screen or clipboard may only be performed once per manual key press." So nothing here reads by
# itself: a key of the player asks for ONE grab, see Overlay.ask() and look(). Never grab the screen from a timer.
WATCH = .4                  # s between looks at which window is in front; not at the screen
OPENS = .5                  # s that the bag of the game takes to open after its key
STAYS = 60                  # s that prices stay without a new key press
WALK, WALKS = (0x57, 0x41, 0x53, 0x44), .35     # W A S D, held for so long: windows beside the bag close
# the bag (inventory window), px at 1080 from the RIGHT edge of the game picture: statue at its top (bag.png), first cell, size
BAG_TOP, BAG_X, BAG_Y, BAG_CELLS = (390, 8), 648.3, 591.6, (12, 5)
HIGH = '#6f3a8c'                    # frame of an expensive item below one Divine Orb
RARE, GOLDEN = '#9c2f3a', '#8a7234'   # frame from one Divine Orb, and inside it for the great ones; all faint, the player wants them quiet
GREAT = 10                          # Divine Orbs: Mageblood, Headhunter and the like
KEY = '#010203'                     # this colour is see-through
COIN = {'d': 'Divine Orb', 'c': 'Chaos Orb', 'ex': 'Exalted Orb'}      # what the end of a price stands for
PALE, FAINT, SHADE = '#e9e5dc', '#aaa69d', '#0b0b0d'     # numbers over items: from 1 chaos, below; around them
ANCHOR = (283, 137, 40)             # x, y, size at 1080: the round "i" button of the Favours window
USES = 10                           # of a new tablet
MARK = .6                           # fit of the sign of a deferred item; other things in the window stay below .5
MOVES = ((0, 0), (-84, 42))         # the Favours window with keyboard, and with a controller (measured on a grab)

WIDEST = 43 / 18                    # the game puts black bars beside a picture wider than this (measured on a 3440 px wide screen)

cv2.setNumThreads(2)                # leave the CPU to the game
user32 = ctypes.windll.user32
user32.GetForegroundWindow.restype = wintypes.HWND
user32.GetWindowLongPtrW.restype = ctypes.c_ssize_t
user32.GetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int]
user32.SetWindowLongPtrW.argtypes = [wintypes.HWND, ctypes.c_int, ctypes.c_ssize_t]
user32.GetAncestor.restype = wintypes.HWND
user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]


def game_rect():
    """Client area (x, y, w, h) of the game in screen px, or None when it is not the window in front."""
    h = user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(64)
    user32.GetWindowTextW(wintypes.HWND(h), buf, 64)
    return area(h) if buf.value == TITLE else None


def game_area():
    """The same, also when it is not in front."""
    h = user32.FindWindowW(None, TITLE)
    return area(h) if h else None


def area(h):
    r, p = wintypes.RECT(), wintypes.POINT(0, 0)
    user32.GetClientRect(wintypes.HWND(h), ctypes.byref(r))
    user32.ClientToScreen(wintypes.HWND(h), ctypes.byref(p))
    return (p.x, p.y, r.right, r.bottom) if r.bottom > 400 else None


def down(code):
    return bool(user32.GetAsyncKeyState(code) & 0x8000)


def in_front(*titles):
    buf = ctypes.create_unicode_buffer(64)
    user32.GetWindowTextW(wintypes.HWND(user32.GetForegroundWindow()), buf, 64)
    return buf.value in (TITLE, *titles)


def running():
    """The game is open, in front or not."""
    return bool(user32.FindWindowW(None, TITLE))


def beep():
    try:
        import winsound
        winsound.PlaySound('SystemExclamation', winsound.SND_ALIAS | winsound.SND_ASYNC)
    except (ImportError, RuntimeError) as e:
        print('no sound:', e)


def offsets(w, h):
    """(middle, left): px that windows move right on a screen wider than 16:9. Favours keeps its distance to the middle
    of the screen (measured); a panel fixed to the left starts after the black bar. Both 0 on 16:9."""
    return max(0, round((w - h * 16 / 9) / 2)), max(0, round((w - h * WIDEST) / 2))


def price_text(chaos, divine, exalted):
    if chaos >= divine:
        return f'{chaos / divine:.1f}d', '#ffd24a'
    if chaos >= 1:
        return f'{chaos:.0f}c' if chaos >= 10 else f'{chaos:.1f}c', '#ffffff' if chaos >= 5 else '#b8c4d0'
    return f'{chaos / exalted:.0f}ex' if chaos >= exalted / 2 else '<1ex', '#7d8894'


class Reader:
    """Turns a screen grab of the grid into labels; re-reads only the cells whose pixels changed."""

    def __init__(self, items, names=None):
        """items: prices.load(), names: prices.by_name()"""
        self.items = items
        self.book = expedition.Book(names or {})
        self.tabs = {stash.PART[t]: stash.Tab(items, places, stash.FRAMES_OWN.get(t, stash.FRAMES), t in stash.BUSY) for t, places in stash.LAYOUT.items()}     # {part: Tab}
        self.market = exchange.Exchange(items)
        self.divine, self.exalted = items['Divine Orb']['chaos'], items['Exalted Orb']['chaos']
        self.h = None
        self.least = 0      # chaos: cheaper items get no label
        self.stack, self.high = True, 0     # labels for the whole stack; chaos from which an item gets a frame, 0 for none
        self.digits = digits.Digits()
        self.stale = False  # prices or the limit changed: make the labels again, without reading the icons again

    def hide_below(self, least):
        """least: chaos, or 'divine' for one Divine Orb. Forgets the labels made with the old limit."""
        least = self.divine if least == 'divine' else least
        if least != self.least:
            self.least = least
            self.stale, self.last = True, None

    def options(self, least, stack, high):
        """See hide_below(); high: chaos or 'divine'."""
        self.hide_below(least)
        high = self.divine if high == 'divine' else high
        if (stack, high) != (self.stack, self.high):
            self.stack, self.high, self.stale, self.last = stack, high, True, None

    def value(self, name, count):
        """(text, colour) of an item without doubt, '' below the limit. A leading = says that it is for the whole stack."""
        chaos = self.items[name]['chaos']
        many = self.stack and count and count > 1
        text, colour = price_text(chaos * (count if many else 1), self.divine, self.exalted)
        return ('' if chaos * (count or 1 if self.stack else 1) < self.least else '=' * bool(many) + text), colour

    def reprice(self, prices, names):
        """New prices for the items it knows, without the slow work on icons. prices: prices.load(icons=False), names: prices.by_name()"""
        for n, i in self.items.items():
            if n in prices:
                i['chaos'] = prices[n]['chaos']
                if 'kinds' in prices[n]:
                    i['kinds'] = prices[n]['kinds']
        self.divine, self.exalted = self.items['Divine Orb']['chaos'], self.items['Exalted Orb']['chaos']
        self.book.recipes[:] = expedition.Book(names).recipes      # the same list in both of self.books
        self.stale, self.last = True, None
        if self.h:
            self.bag.divine, self.bag.exalted, self.bag.stale = self.divine, self.exalted, True

    def resize(self, h):
        self.h = h
        self.book.resize(h)
        for t in self.tabs.values():
            t.resize(h)
        self.market.resize(h)
        # wide screens: a second reader for the other place where the window may be, with its own memory of the last look
        self.books, self.markets = (self.book, copy.copy(self.book)), (self.market, copy.copy(self.market))
        self.tab = None      # ('part:page', details) of the special stash tab that is open
        self.last = None     # parts, small copy and labels of the last stash grab
        self.k = h / 1080
        self.gx, self.gy, self.cell = M.grid(h)
        sizes = {}
        for n, i in self.items.items():
            sizes.setdefault(tuple(i.get('size', (1, 1))), {})[n] = i['icon']
        self.matchers = {s: M.Matcher(icons, self.cell, s) for s, icons in sizes.items()}
        self.pales = {s: M.Pale(icons, self.cell, s) for s, icons in sizes.items()}
        a = M.imread(pathlib.Path(__file__).parent / 'anchor.png', 0)
        n = round(ANCHOR[2] * self.k)
        self.anchor = cv2.resize(a, (n, n), interpolation=cv2.INTER_AREA)
        self.cells, self.hits, self.dim, self.pale, self.shown = {}, {}, {}, {}, []
        self.counts, self.details = {}, []      # {cell: stack count}; [(name, chaos of one, count or None, (x, y, w, h) in cells)]
        self.move = MOVES[0]
        m = M.imread(pathlib.Path(__file__).parent / 'deferred.png', 0)     # the round sign at the bottom right of a deferred item, from a 1440 px high grab
        self.mark = cv2.resize(m, None, fx=h / 1440, fy=h / 1440, interpolation=cv2.INTER_AREA if h < 1440 else cv2.INTER_CUBIC)
        self.final = set()      # cells of deferred items that will not come again
        self.offers, self.looking = [], False      # what the open Favours window has: [((names it can be), count, deferred, cell)]
        self.bag = Bag(self)

    def box(self):
        """Part of the game window to grab: anchor button down to the last grid row."""
        m = 12
        dx, dy = [min(v) * self.k for v in zip(*MOVES)]
        ex, ey = [max(v) * self.k for v in zip(*MOVES)]
        return (round(ANCHOR[0] * self.k + dx) - m, round(ANCHOR[1] * self.k + dy) - m,
                round(self.gx + ex + M.COLS * self.cell) + m, round(self.gy + ey + M.ROWS * self.cell) + m)

    def open(self, img):
        """The Favours window is open; sets self.move to where it is."""
        n = self.anchor.shape[0] + 24
        x0, y0 = self.box()[:2]
        for move in MOVES:
            x, y = round((ANCHOR[0] + move[0]) * self.k) - 12 - x0, round((ANCHOR[1] + move[1]) * self.k) - 12 - y0
            part = img[y:y + n, x:x + n]
            if min(part.shape[:2]) >= self.anchor.shape[0] and \
                    cv2.matchTemplate(cv2.cvtColor(part, cv2.COLOR_BGR2GRAY), self.anchor, cv2.TM_CCOEFF_NORMED).max() > .7:
                if move != self.move:
                    self.move, self.cells, self.hits, self.dim, self.pale = move, {}, {}, {}, {}
                return True
        return False

    def read(self, img):
        """[(column, row, width, text, colour)] for a grab of box(), or [] when the Favours window is closed."""
        self.looking = self.open(img)
        if not self.looking:
            return []
        x0, y0 = self.box()[:2]
        return self.scan(img, self.gx - x0 + self.move[0] * self.k, self.gy - y0 + self.move[1] * self.k, M.COLS, M.ROWS)

    def deferred(self, img, x, y):
        """The sign of a deferred item in the cell whose top left is at x, y: the last cell of the item."""
        n, m = round(self.cell), round(self.cell * .45)
        part = img[max(0, round(y) + m):round(y) + n + 3, max(0, round(x) + m):round(x) + n + 3]
        if min(part.shape[:2]) < max(self.mark.shape):
            return False
        return bool(cv2.matchTemplate(cv2.cvtColor(part, cv2.COLOR_BGR2GRAY), self.mark, cv2.TM_CCOEFF_NORMED).max() > MARK)

    def last_chance(self, img, x, y, size):
        """A deferred item that comes for the last time has a red border, not a grey one."""
        w, h, t = round(size[0] * self.cell), round(size[1] * self.cell), max(2, round(self.cell * .07))
        a = img[max(0, round(y)):round(y) + h, max(0, round(x)):round(x) + w].astype(np.int16)
        if min(a.shape[:2]) < 4 * t:
            return False
        ring = np.concatenate([a[:t].reshape(-1, 3), a[-t:].reshape(-1, 3), a[:, :t].reshape(-1, 3), a[:, -t:].reshape(-1, 3)])
        red = (ring[:, 2] > 90) & (ring[:, 2] > 2 * ring[:, 1]) & (ring[:, 2] > 2 * ring[:, 0])
        return bool(red.mean() > .3)

    def scan(self, img, gx, gy, cols, rows):
        """read() of a grid of cells whose top left is at gx, gy in img."""
        s = round(self.cell)
        at = {(c, r): (gx + c * self.cell, gy + r * self.cell) for r in range(rows) for c in range(cols)}
        changed = set()
        for k, (x, y) in at.items():
            core = img[round(y):round(y) + s, round(x):round(x) + s]
            a, b = core[:round(s * .36), :round(s * .6)], core[-round(s * .42):, -round(s * .6):]      # the corners with a count, by themselves
            now = np.stack([cv2.resize(p, (12, 12), interpolation=cv2.INTER_AREA) if p.size else np.zeros((12, 12, 3), np.uint8) for p in (core, a, b)]).astype(np.int16)
            if k not in self.cells or np.abs(now - self.cells[k][0]).mean((1, 2, 3)).max() > 3:
                self.cells[k] = now, M.occupied(core[6:-6, 6:-6].astype(np.float32))
                changed.add(k)
                self.counts.pop(k, None)
        if not changed and not self.stale:
            return self.shown
        self.stale = False
        # every place where an item of each size fits, then keep the best ones that do not overlap
        for k, (x, y) in at.items():
            for size, m in self.matchers.items():
                area = cover(k, size)
                if (k, size) not in self.hits or not changed.isdisjoint(area):
                    ok = all(a in at and self.cells[a][1] for a in area)
                    hit = self.hits[k, size] = m.match(img, x, y) if ok else None
                    dim = self.dim[k, size] = M.sure(hit) and m.grey(img, x, y, hit[0])
                    self.pale[k, size] = self.pales[size].match(img, x, y) if self.pales and ok and (dim or not M.sure(hit)) and M.colourless(img, x, y, m.size) else []
        taken, out, self.details, self.offers = set(), [], [], []
        self.final = set()
        seen = [(self.pale[a][0][0] if self.pale[a] else h[1], a, h) for a, h in self.hits.items() if self.pale[a] or M.sure(h)]
        for _, (k, size), hit in sorted(seen, key=lambda p: -p[0]):
            area = cover(k, size)
            if taken.isdisjoint(area):
                taken |= area
                name, unique = hit[0], self.items[hit[0]].get('unique')
                if size == (1, 1) and not unique and k not in self.counts:
                    self.counts[k] = self.digits.read(img, *at[k], self.cell, self.cell)
                about = self.items[hit[0]].get('about')     # a tablet: the number on it is how often it can still be used
                uses = self.counts.get(k) if about else None
                n = 1 if unique or about or size != (1, 1) else self.counts[k]
                if self.mark is not None:
                    end = at[k[0] + size[0] - 1, k[1] + size[1] - 1]
                    self.offers.append((tuple(x for _, x in self.pale[k, size]) or (name,), n or 1, self.deferred(img, *end), k))
                    if self.offers[-1][2] and self.last_chance(img, *at[k], size):
                        self.final.add(k)
                if not self.dim[k, size] and not self.pale[k, size] and not (about and uses and uses < USES):       # a used one is worth little and nothing new
                    self.details.append((name, self.items[name]['chaos'], None if about and not uses else n, (*k, *size)))
                if self.pale[k, size]:
                    out.append((k[0], k[1] + size[1] - 1, size[0], *self.pale_label(self.pale[k, size])))
                elif not self.dim[k, size]:
                    # the price of a tablet goes to the top: at the foot is how often it can be used
                    out.append((k[0], k[1] + size[1] - 1 - (.62 if about else 0), size[0], *self.label(hit, n, min(1, (uses or USES) / USES) if about else 1)))
        if self.mark is not None:       # deferred items without a known price, like rares
            self.offers += [((), 1, True, k) for k, p in at.items() if k not in taken and self.cells[k][1] and self.deferred(img, *p)]
            self.final |= {k for names, _, _, k in self.offers if not names and self.last_chance(img, *at[k], (1, 1))}
        elif rows == BAG_CELLS[1]:
            self.blocked = {k for k, p in at.items() if k not in taken and not self.empty(img, *p)}
        self.shown = sorted(out)
        return self.shown

    def favours(self, img):
        """read() as [(x, bottom y, text, colour, anchor)] in the game window."""
        got = self.read(img)
        gx, gy = self.gx + self.move[0] * self.k, self.gy + self.move[1] * self.k
        return [(gx + (c + w) * self.cell, gy + (r + 1) * self.cell, text, colour, 'item') for c, r, w, text, colour in got]

    def expedition(self, img, book=None):
        """The same for the rune book: price of the whole reward, (of one), and its name to compare with the row."""
        out = []
        for y, rewards in (book or self.book).read(img):
            parts, best = [], None
            for name, count, chaos in rewards:
                text = '-'
                if chaos is not None:
                    text = price_text(chaos * count, self.divine, self.exalted)[0]
                    if count > 1:
                        text += f' ({price_text(chaos, self.divine, self.exalted)[0]})'
                    best = max(best or 0, chaos * count)
                parts.append(f'{text}  {name}')
            colour = '#7d8894' if best is None else price_text(best, self.divine, self.exalted)[1]
            if best is not None and best < self.least and all(c is not None for _, _, c in rewards):
                continue        # a reward without a known price stays
            out.append((expedition.EDGE * self.k, y + self.cell * .17, '  /  '.join(parts), colour, 'sw'))
        return out

    def stash_box(self, parts):
        """The left of the game window, where the special stash tabs can be; None when they are all off."""
        if any(parts.get(p, True) for p in self.tabs):
            return 0, 0, round(stash.WIDTH * self.k), self.h

    def stash(self, img, parts):
        """The same for the special stash tabs, img a grab of stash_box(parts): price of one."""
        small = cv2.resize(img, (96, 90), interpolation=cv2.INTER_AREA).astype(np.int16)
        if self.last is not None and self.last[0] == tuple(parts.items()) and np.abs(small - self.last[1]).max() < 12:
            return self.last[2]     # nothing moved
        self.tab = None
        e, out = stash.edges(img, self.k), []
        for p, t in self.tabs.items():
            if parts.get(p, True):
                found = t.read(img, e)
                if found:
                    self.details = []
                    for name, x, y in found:
                        n = t.places[name][2] * self.k
                        count = self.digits.read(img, x - n / 2, y - n, n, self.cell)
                        self.details.append((name, self.items[name]['chaos'], count, (x - n / 2, y - n, n, n)))
                        out.append((x + n / 2, y, *self.value(name, count), 'item'))
                    self.tab = f'{p}:{t.places[found[0][0]][3]}', self.details
                    break
        self.last = tuple(parts.items()), small, out
        return out

    def exchange(self, img, market=None):
        """The same for the item list of the Currency Exchange, img a grab of market.box(): price of one."""
        return [(x, y, *self.label(hit), 'middle') for hit, x, y in (market or self.market).read(img)]

    def expensive(self, found):
        return [f for f in found if self.high and self.worth(f) >= self.high]

    def worth(self, f):
        return f[1] * (f[2] or 1 if self.stack else 1)

    def rank(self, f):
        """Of an expensive item: 0, 1 from one Divine Orb, 2 for the great ones."""
        divines = self.worth(f) / self.divine
        return (divines >= 1) + (divines >= GREAT)

    def sum_label(self, found, x, y):
        chaos, sure = total(found)
        text, colour = price_text(chaos, self.divine, self.exalted)
        return x, y, f'รวม {text}' + '+' * (not sure), colour, 'sw'     # + : some counts could not be read

    def pale_label(self, near):
        """An item without colour: one price, or the lowest and highest of the look-alikes that only colour tells apart."""
        its = sorted((self.items[n] for _, n in near), key=lambda i: i['chaos'])
        low, high = its[0]['chaos'], its[-1]['chaos']
        if high < self.least:
            return '', '#7d8894'
        (a, _), (b, colour) = (price_text(v, self.divine, self.exalted) for v in (low, high))
        text = b if (high + .1) / (low + .1) < 1.5 else f'{a}-{b}?'
        return '~' * any(i.get('about') for i in its) + text, colour

    def label(self, hit, count=1, part=1):
        name, _, gap, other = hit
        it = self.items[name]
        many = self.stack and count and count > 1
        worth = it['chaos'] * (count if many else 1) * part
        text, colour = price_text(worth, self.divine, self.exalted)
        text = '=' * bool(many) + text      # for the whole stack
        if it.get('about'):
            text = '~' + text       # least of that tablet: rolls can change it a lot
        elif it.get('unique'):
            text += '+'     # of a usual one, and most are badly rolled: a good one is worth more, see rolls.py
        # two look-alikes with very different prices: show the doubt
        if other and gap > M.TIE and not .5 < (self.items[other]['chaos'] + .1) / (it['chaos'] + .1) < 2:
            text += '?'
        elif worth < self.least:
            text = ''       # Overlay.tick() drops it; a doubtful one stays, it may be the expensive look-alike
        return text, colour


class Bag(Reader):
    """The inventory window at the right of the game: the icons of a Reader, with its own memory of the cells."""

    def __init__(self, reader):
        self.__dict__.update(reader.__dict__)
        self.cells, self.hits, self.dim, self.pale, self.shown, self.pales = {}, {}, {}, {}, [], {}
        self.counts, self.details, self.mark = {}, [], None
        self.blocked = set()        # cells with something in or over them that is not a known item: a rare, or the box of another item
        self.floor = M.imread(pathlib.Path(__file__).parent / 'empty.png', 0)[3:-3, 3:-3]
        self.purse = None, None     # last picture of the gold, and its number
        a = M.imread(pathlib.Path(__file__).parent / 'bag.png', 0)
        self.top = cv2.resize(a, None, fx=self.k, fy=self.k, interpolation=cv2.INTER_AREA if self.k < 1 else cv2.INTER_CUBIC)
        self.at = None

    def boxes(self):
        """Parts of the game window to grab, x from the right edge of the picture: the statue, and the cells."""
        m, k = 14, self.k
        x, y = round(-BAG_TOP[0] * k), round(BAG_TOP[1] * k)
        h, w = self.top.shape
        gx, gy = round(-BAG_X * k), round(BAG_Y * k)
        return ((x - m, max(0, y - m), x + w + m, y + h + m),
                (gx - m, gy - m, min(0, round(gx + BAG_CELLS[0] * self.cell) + m), round(gy + BAG_CELLS[1] * self.cell) + m))

    def empty(self, img, x, y):
        """The cell at x, y shows the pattern of a free one: dark, but not as plain as the box of an item."""
        n = round(self.cell)
        c = img[max(0, round(y)):round(y) + n, max(0, round(x)):round(x) + n]
        if min(c.shape[:2]) < n * .8 or M.occupied(c[6:-6, 6:-6].astype(np.float32)):
            return False
        small = np.clip(cv2.resize(cv2.cvtColor(c, cv2.COLOR_BGR2GRAY), (24, 24), interpolation=cv2.INTER_AREA).astype(np.float32) * 6, 0, 255).astype(np.uint8)
        return bool(cv2.matchTemplate(small, self.floor, cv2.TM_CCOEFF_NORMED).max() > .5)

    def gold_box(self):
        """The number under the cells, x from the right edge of the picture; after find()."""
        gx, gy, c = -BAG_X * self.k + self.at[0], BAG_Y * self.k + self.at[1], self.cell
        return round(gx + .55 * c), round(gy + 5.2 * c), round(gx + 2.6 * c), round(gy + 5.75 * c)

    def gold(self, img):
        key = img.tobytes()
        if key != self.purse[0]:
            self.purse = key, self.digits.gold(img, self.cell)
        return self.purse[1]

    def find(self, img):
        """The window is open, img a grab of the first box; sets self.at: px that it is off its place."""
        fit = cv2.matchTemplate(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), self.top, cv2.TM_CCOEFF_NORMED)
        _, score, _, (x, y) = cv2.minMaxLoc(fit)
        if score < .75:
            return False
        a = self.boxes()[0]
        at = a[0] + x + BAG_TOP[0] * self.k, a[1] + y - BAG_TOP[1] * self.k
        if self.at is None or max(abs(at[0] - self.at[0]), abs(at[1] - self.at[1])) > 1:
            self.at, self.cells = at, {}
        return True

    def frames(self):
        """details with boxes in px, x from the right edge of the picture."""
        gx, gy, c = -BAG_X * self.k + self.at[0], BAG_Y * self.k + self.at[1], self.cell
        return [(n, p, q, (gx + x * c, gy + y * c, w * c, h * c)) for n, p, q, (x, y, w, h) in self.details]

    def prices(self, img):
        """Labels, x from the right edge of the picture, for a grab of the second box."""
        b, k = self.boxes()[1], self.k
        gx, gy = -BAG_X * k + self.at[0], BAG_Y * k + self.at[1]
        got = self.scan(img, gx - b[0], gy - b[1], *BAG_CELLS)
        return [(gx + (c + w) * self.cell, gy + (r + 1) * self.cell, text, colour, 'item') for c, r, w, text, colour in got]


def rounded(x0, y0, x1, y1, r):
    """Points of a box with round corners, for a smooth polygon"""
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    return [v for x, y in ((x0 + r, y0), (x1 - r, y0), (x1, y0), (x1, y0 + r), (x1, y1 - r), (x1, y1), (x1 - r, y1), (x0 + r, y1), (x0, y1), (x0, y1 - r), (x0, y0 + r), (x0, y0))
            for v in ((x, y) if (x, y) in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)) else (x, y, x, y))]


def steady(old, new, near=3):
    """new, with everything that is less than `near` px from its place in old put back there: a tab is found a px or two off at times."""
    out = []
    for n in new:
        out.append(next((o for o in old if o[2:] == n[2:] and abs(o[0] - n[0]) < near and abs(o[1] - n[1]) < near), n))
    return out


def total(entries):
    """(chaos, all counts known) of [(name, chaos, count, box)]."""
    return sum(c * (n or 1) for _, c, n, _ in entries), all(n for _, _, n, _ in entries)


def cover(k, size):
    return {(k[0] + i, k[1] + j) for i in range(size[0]) for j in range(size[1])}


class Plates:
    """Prices as they lie on an item: a pale number with a soft dark edge, and the coin it is counted in. No box."""

    def __init__(self):
        self.made, self.coins, self.cell = {}, {}, 0

    def coin(self, items, kind, size):
        icon = items.get(COIN[kind], {}).get('icon')
        if icon is None or icon.shape[2] != 4:
            return None
        im = Image.fromarray(cv2.cvtColor(icon.astype(np.uint8), cv2.COLOR_BGRA2RGBA))
        im = im.crop(im.getchannel('A').point(lambda v: 255 * (v > 40)).getbbox())
        im.thumbnail((size, size), Image.LANCZOS)
        return im

    def get(self, items, text, colour, cell, master, coins=False):
        """A picture for `text` like '=2.3d', '~12c?' or '1c-3d?'"""
        if (cell, coins) != self.cell:
            self.made, self.coins, self.cell = {}, {}, (cell, coins)
        if (text, colour) not in self.made:
            size = max(11, round(cell * .26))
            font = ImageFont.truetype(str(pathlib.Path(__file__).parent / 'font-bold.ttf'), size)
            high, edge = round(size * 1.3), max(1, round(size / 11))
            im = Image.new('RGBA', (cell * 6, high + 2 * edge + 2), (0, 0, 0, 0))
            d, x, base = ImageDraw.Draw(im), edge + 1, high - round(size * .2)
            ink = FAINT if text.lstrip('=~').startswith('<') or text.rstrip('?').endswith('ex') and '-' not in text else PALE
            for part in re.findall(r'[\d.<]+(?:ex|d|c)|.', text.lstrip('=')):
                m = re.fullmatch(r'([\d.<]+)(ex|d|c)', part)
                word, kind = m.groups() if m else (part, None)
                word = word[:-2] if word.endswith('.0') else word
                if coins and kind and kind not in self.coins:
                    self.coins[kind] = self.coin(items, kind, round(size * 1.12))
                coin = self.coins.get(kind)
                word = word if coin or not kind else word + kind
                d.text((x, base), word, font=font, fill=ink, anchor='ls', stroke_width=edge, stroke_fill=SHADE)
                x += round(d.textlength(word, font=font))
                if coin:
                    im.alpha_composite(coin, (x + edge + 1, max(0, round(base - size * .36 - coin.height / 2))))
                    x += edge + 1 + coin.width
            im = im.crop((0, 0, min(im.width, x + edge + 1), im.height))
            # the window knows only see-through or not: half clear pixels go dark, as a shadow
            back = Image.new('RGBA', im.size, SHADE)
            back.alpha_composite(im)
            out = Image.new('RGB', im.size, KEY)
            out.paste(back.convert('RGB'), (0, 0), im.getchannel('A').point(lambda v: 255 * (v > 110)))
            self.made[text, colour] = ImageTk.PhotoImage(out, master=master)
        return self.made[text, colour]


class Overlay:
    """The see-through window over the game. `status` says what it is doing, for the control window."""

    on_market = staticmethod(lambda: None)          # called while the list of the Currency Exchange is open
    on_stash = staticmethod(lambda *a: None)        # called with Reader.tab while a special stash tab is open
    coins = False       # pictures of the coins in place of c, d and ex
    quiet = hidden = False      # quiet: reads and records, but shows nothing over the game; hidden: its window is away
    note = staticmethod(lambda: None)       # gives (text, colour) for the open bag, or None
    on_frame = staticmethod(lambda frame: None)     # called with each grab of the game
    on_gold = on_ritual = staticmethod(lambda *a: None)     # called with the gold, and with Reader.offers of the open Favours window

    def __init__(self, root):
        self.reader, self.on, self.shown = None, True, None
        self.next, self.due, self.till, self.walks, self.far = 0, None, 0, None, False   # due: when the one look that a key asked for is made; till: when prices go; far: they are not only in the bag
        self.copies, self.armed = True, 0       # Ctrl+C is held; when it was pressed, 0 after its one read
        self.status, self.count, self.bag_open = 'nogame', 0, False
        self.least = 0                  # see Reader.hide_below()
        self.stack, self.sums, self.high, self.sound = True, True, 'divine', True     # see Reader.options(); totals; a sound for expensive items in Favours
        self.heard = set()              # items of the Favours window that made it already
        self.parts = {}                 # {'favours' | 'expedition' | 'exchange' | a stash.PART value: False} hides that one
        self.on_bag = self.on_rich = lambda *a: None    # called with Reader.details of the bag at each look, and with new expensive items in Favours
        self.craft = self.web = self.play = self.pip = None   # called for their key
        self.copied, self.clip = None, user32.GetClipboardSequenceNumber()      # called when something was copied in the game; Windows counts the changes
        self.plates = Plates()
        self.sell, self.called = sell.Sell(), lambda name: name       # the window where a price is set; called: gives the name for the player
        self.keys, self.title = hotkeys.Keys(), root.title()      # keys that count while the game or this program is in front
        self.items, self.area, self.missed = {}, None, False     # {what: canvas ids}, part of the game the window covers, see draw()
        self.root = tk.Toplevel(root)
        self.root.overrideredirect(True)
        self.root.attributes('-topmost', True, '-transparentcolor', KEY)
        self.canvas = tk.Canvas(self.root, bg=KEY, highlightthickness=0)
        self.canvas.pack(fill='both', expand=True)
        self.root.geometry('1x1+0+0')
        self.root.update()
        h = self.window = user32.GetAncestor(self.root.winfo_id(), 2)
        # layered, click-through, no taskbar button, never takes focus from the game
        user32.SetWindowLongPtrW(h, -20, user32.GetWindowLongPtrW(h, -20) | 0x80000 | 0x20 | 0x80 | 0x08000000)
        # keep our labels out of the screen grab: a label over an icon hides it, so labels would blink on and off
        if not user32.SetWindowDisplayAffinity(wintypes.HWND(h), 0x11):
            raise OSError('needs Windows 10 version 2004 or later')
        self.loop()

    def toggle(self):
        self.on = not self.on
        self.clear()

    def ask(self, wait=0):
        """A key was pressed: one look at the screen."""
        self.due = time.monotonic() + wait

    def clear(self):
        """Takes the prices away, without a look."""
        self.due, self.next, self.bag_open, self.far = None, 0, False, False
        self.on_sell(None, None)
        self.draw(None, [])
        if self.status in ('show', 'wait'):
            self.status, self.count = 'wait', 0

    def hush(self, quiet):
        """Shows nothing over the game any more, or again. The window goes away as a whole: even an empty one over a game costs it time."""
        self.quiet = quiet
        self.clear()
        if quiet != self.hidden:
            self.hidden = quiet
            user32.ShowWindow(wintypes.HWND(self.window), 0 if quiet else 4)       # 4: without taking the focus from the game

    def act(self, action):
        if action == 'scan':
            self.ask()
        elif action == 'bag':
            self.ask(OPENS)
        elif action == 'on':
            self.toggle()
            self.tell('โปรแกรมช่วยเล่น', self.on)
        elif action == 'quiet':
            self.hush(not self.quiet)
            self.on_quiet(self.quiet)
            self.tell('ราคาในเกม', not self.quiet)
        elif action == 'craft' and self.craft:
            self.craft()
        elif action == 'web' and self.web:
            self.web()
        elif action == 'play' and self.play:
            self.play()
        elif action == 'pip' and self.pip:
            self.pip()
        elif action == 'tablets':
            self.tablets()

    def tell(self, text, on):
        """Says over the game for a moment what a key did."""
        self.say([[(text + ': ', PALE, True), ('เปิด' if on else 'ปิด', '#5fe07a' if on else '#ff7a7a', True)]], 1.5)

    def say(self, lines, seconds):
        """Lines of [(text, colour, bold)] over the game, for so long. In a window of its own, as the other one may be away."""
        rect = game_rect()
        if not rect:
            return
        if not self.sign:
            w = self.sign = tk.Toplevel(self.root.master, bg=KEY)
            w.withdraw()
            w.overrideredirect(True)
            w.attributes('-topmost', True, '-transparentcolor', KEY)
            w.said = tk.Canvas(w, bg=KEY, highlightthickness=0)
            w.said.pack()
            w.update_idletasks()
            h = user32.GetAncestor(w.winfo_id(), 2)
            user32.SetWindowLongPtrW(h, -20, user32.GetWindowLongPtrW(h, -20) | 0x80000 | 0x20 | 0x80 | 0x08000000)
            user32.SetWindowDisplayAffinity(wintypes.HWND(h), 0x11)
            w.job = None
        w, c = self.sign, self.sign.said
        if w.job:
            w.after_cancel(w.job)
        size = max(16, round(rect[3] / 48))
        c.delete('all')
        for i, line in enumerate(lines):
            x, y, px = 0, round(size * 1.65 * i), size if not i else round(size * .74)
            for text, colour, bold in line:
                x = c.bbox(c.create_text(x, y, text=text, anchor='w', fill=colour, font=(theme.FONT, -px, 'bold' if bold else 'normal')))[2]
        x0, y0, x1, y1 = c.bbox('all')
        x0, y0, x1, y1 = x0 - size, y0 - size // 3, x1 + size, y1 + size // 3
        c.tag_lower(c.create_polygon(rounded(x0, y0, x1, y1, min(size, (y1 - y0) / 2)), smooth=True, fill='#101014', outline=''))
        c.configure(width=x1 - x0, height=y1 - y0, scrollregion=(x0, y0, x1, y1))
        w.geometry(f'{x1 - x0}x{y1 - y0}+{rect[0] + (rect[2] - x1 + x0) // 2}+{rect[1] + rect[3] // 8}')
        w.deiconify()
        w.job = w.after(round(seconds * 1000), w.withdraw)

    sign = None
    tablets = staticmethod(lambda: None)        # shows or hides the list of what the player's tablets went for
    on_quiet = staticmethod(lambda quiet: None)     # called when a key changed it

    def loop(self):
        for action in self.keys.pressed(down):
            if in_front(self.title):
                self.act(action)
        now = time.monotonic()
        # the clipboard: only right after the player's own Ctrl+C, once for each
        copies = down(0x11) and down(0x43)
        if copies and not self.copies:
            self.armed = now
        self.copies = copies
        clip = user32.GetClipboardSequenceNumber()
        if clip != self.clip:
            self.clip = clip
            if self.copied and self.armed and now - self.armed < 1 and in_front():
                self.armed = 0
                self.copied()
        if self.shown or self.far:
            self.walks = (self.walks or now) if any(map(down, WALK)) else None
            if down(hotkeys.ESCAPE) or down(0x20) or now > self.till or self.far and self.walks and now - self.walks > WALKS:
                self.clear()
        if self.due and now >= self.due:
            self.due = None
            try:
                self.look()
            except Exception as e:    # screen grab fails while the PC is locked or switching display mode
                print('screen grab failed:', e)
                self.clear()
                self.status = 'error'
        elif now >= self.next:
            self.next = now + WATCH
            self.place()
        self.root.after(40, self.loop)

    def place(self):
        """Where the game is, or None when nothing can be shown now. Asks Windows, does not look at the screen."""
        rect = game_rect() if self.on and self.reader else None
        if rect:
            if self.status in ('off', 'back', 'nogame') or (self.status == 'quiet') != self.quiet:
                self.status = 'quiet' if self.quiet else 'wait'
            return rect
        self.clear()
        self.status = 'off' if not self.on else 'back' if user32.FindWindowW(None, TITLE) else 'nogame'

    def look(self):
        """The one look for a key press. What it gives is told twice to those that keep records: they take nothing in that was not the same two times."""
        self.bag_open, self.far = False, False
        rect = self.place()
        if not rect:
            return
        x, y, w, h = rect
        if self.reader.h != h:
            self.reader.resize(h)
        rd, labels = self.reader, []
        rd.options(self.least, self.stack, self.high)
        mid, left = offsets(w, h)
        grabs = []      # (px to the right, box, reader)
        if self.parts.get('favours', True):
            grabs.append((mid, rd.box(), rd.favours))
        if self.parts.get('expedition', True) and not self.quiet:       # nothing of it is recorded
            grabs += [(o, b.box(), lambda img, b=b: rd.expedition(img, b)) for o, b in zip(dict.fromkeys((left, mid)), rd.books)]
        if rd.stash_box(self.parts):
            grabs.append((left, rd.stash_box(self.parts), lambda img: rd.stash(img, self.parts)))
        if self.parts.get('exchange', True):
            grabs += [(o, m.box(), lambda img, m=m: rd.exchange(img, m)) for o, m in zip(dict.fromkeys((mid, left)), rd.markets)]

        def look(o, b):
            part = frame[max(0, b[1]):b[3], max(0, o + b[0]):o + b[2]]
            part = cv2.cvtColor(part, cv2.COLOR_RGB2BGR) if part.size else np.zeros((0, 0, 3), np.uint8)
            high, wide = b[3] - b[1] - part.shape[0], b[2] - b[0] - part.shape[1]     # past the edge of the window: black
            return cv2.copyMakeBorder(part, 0, high, 0, wide, cv2.BORDER_CONSTANT) if part.size and (high or wide) else part if part.size else np.zeros((b[3] - b[1], b[2] - b[0], 3), np.uint8)
        # the only grab of the screen in the program, and one for everything
        frame = np.asarray(ImageGrab.grab((x, y, x + w, y + h), all_screens=True))
        self.on_frame(frame)
        self.on_frame(frame)
        frames, extra = [], []      # boxes of expensive items; totals
        for o, b, read in grabs:
            labels = [(lx + o, *rest) for lx, *rest in read(look(o, b))]
            if read == rd.favours and rd.looking:
                for _ in range(2):
                    self.on_ritual(list(rd.offers), frozenset(rd.final))
            if labels:
                self.far = True
                if any(m.box() == b for m in rd.markets) and b != rd.stash_box(self.parts):
                    self.on_market()
                if read == rd.favours:
                    gx, gy, c = o + rd.gx + rd.move[0] * rd.k, rd.gy + rd.move[1] * rd.k, rd.cell
                    found = [(n, p, q, (gx + cx * c, gy + cy * c, cw * c, ch * c)) for n, p, q, (cx, cy, cw, ch) in rd.details]
                    self.ring(rd.expensive(found))
                    frames += rd.expensive(found)
                elif o == left and b == rd.stash_box(self.parts):
                    found = [(n, p, q, (fx + o, fy, fw, fh)) for n, p, q, (fx, fy, fw, fh) in rd.details]
                    frames += rd.expensive(found)
                    if rd.tab:
                        self.on_stash(*rd.tab)
                    if self.sums and len(found) > 1:
                        extra.append(rd.sum_label(found, min(f[3][0] for f in found), min(f[3][1] for f in found) - rd.cell * .2))
                break
        if self.parts.get('bag', True):     # beside any other window
            rd.bag.options(self.least, self.stack, self.high)
            top, cells = rd.bag.boxes()
            self.bag_open = rd.bag.find(look(w - left, top))
            if self.bag_open:
                labels = labels + [(lx + w - left, *rest) for lx, *rest in rd.bag.prices(look(w - left, cells))]
                gold = rd.bag.gold(look(w - left, rd.bag.gold_box()))
                for _ in range(2):
                    self.on_bag(list(rd.bag.details), rd.bag.blocked)
                    if gold is not None:
                        self.on_gold(gold)
                found = [(n, p, q, (fx + w - left, *rest)) for n, p, q, (fx, *rest) in rd.bag.frames()]
                frames += rd.bag.expensive(found)
                gx, gy = w - left - BAG_X * rd.k + rd.bag.at[0], BAG_Y * rd.k + rd.bag.at[1]
                note = self.note()
                if note:
                    extra.append((gx + BAG_CELLS[0] * rd.cell, gy - 3 * rd.k, *note, 'se'))
                if self.sums and found:
                    extra.append(rd.sum_label(found, gx, gy - 3 * rd.k))
        if self.parts.get('sell', True) and not self.quiet:
            self.sell.wait = 0
            advice = self.guide(frame)
            self.far = self.far or bool(advice)
            self.on_sell(*(advice or (None,)), rect)
        else:
            self.on_sell(None, rect)
        labels = [t for t in labels if t[2]]
        if self.quiet:
            self.status, self.count = 'quiet', 0
            return
        self.status, self.count, self.till = 'show' if labels or extra else 'wait', len(labels), time.monotonic() + STAYS
        self.missed = True      # this look counts, there is no next one to wait for
        self.draw((x, y), labels + extra, [(*f[3], rd.rank(f)) for f in frames])

    on_sell = staticmethod(lambda what, rect: None)     # called with what guide() gives, or None

    sold = staticmethod(lambda name: None)      # what the player's own ones went for: sales.Sales.told()

    def guide(self, frame):
        """What to ask for the item whose price is being set in the game: ((advice, place of that window in the game, scale),), () without one"""
        at, rd = self.sell.find(frame), self.reader
        name = at and self.sell.item(frame, at, rd.matchers[1, 1], rd.cell)
        if not name:
            return ()
        return (sell.advice(name, rd.items[name], self.sell.rarity(frame, at), rd.divine, rd.exalted, self.called(name), self.sold(name)), at, self.sell.k),

    def ring(self, found):
        """One sound for expensive items that were not in the Favours window at the last look."""
        now = {(f[0], round(f[3][0]), round(f[3][1])): f for f in found}
        new = [f for k, f in now.items() if k not in self.heard]
        if new:
            if self.sound:
                beep()
            self.on_rich(new)
        self.heard = set(now)

    def draw(self, origin, labels, frames=()):
        """Changes only what is new. The window grows to hold everything shown so far and keeps its size until the player
        leaves the game: resizing a see-through window over a game makes the screen flash."""
        if origin is None:
            if self.shown is not None:
                self.canvas.delete('all')
                self.items, self.area, self.shown, self.missed = {}, None, None, False
                self.root.geometry('1x1+0+0')
            return
        old_labels, old_frames = self.shown[1:] if self.shown and self.shown[0] == origin else ([], [])
        labels = steady(old_labels, [(round(x), round(y), *rest) for x, y, *rest in labels])
        frames = steady(old_frames, [tuple(map(round, f)) for f in frames])
        if (origin, labels, frames) == self.shown:
            self.missed = False
            return
        if len(labels) < len(old_labels) and not self.missed:
            self.missed = True      # gone for one look only is a misread: wait for the next look
            return
        self.missed = False
        self.shown = origin, labels, frames
        want = dict.fromkeys([('frame', *f) for f in frames] + [('label', *n) for n in labels])
        for key in [k for k in self.items if k not in want]:
            self.canvas.delete(*self.items.pop(key))
        size = round(self.reader.cell * .27)
        for key in want:
            if key in self.items:
                continue
            if key[0] == 'frame':
                x, y, w, h, rank = key[1:]
                c = self.reader.cell
                wide = max(1, round(c * .03))
                rim = [(wide, wide, HIGH)] if not rank else [(wide, wide, RARE)] + [(wide * 2.5, max(1, wide / 2), GOLDEN)] * (rank > 1)
                self.items[key] = tuple(self.canvas.create_polygon(rounded(x + a, y + a, x + w - a, y + h - a, c * .12), smooth=True, fill='', outline=colour, width=b) for a, b, colour in rim)
                for n in reversed(self.items[key]):
                    self.canvas.tag_lower(n)
            else:
                x, y, text, colour, anchor = key[1:]
                if anchor in ('item', 'middle'):
                    p = self.plates.get(self.reader.items, text, colour, round(self.reader.cell), self.canvas, self.coins)
                    self.items[key] = self.canvas.create_image(x - 2 * (anchor == 'item'), y - 1, image=p, anchor='se' if anchor == 'item' else 's'),
                    continue
                n = self.canvas.create_text(x, y, text=text, fill=colour, anchor=anchor, font=('Segoe UI', -size, 'bold'))
                left, top, right, bottom = self.canvas.bbox(n)
                back = self.canvas.create_polygon(rounded(left - 4, top + 1, right + 4, bottom, size * .4), smooth=True, fill='#101014', outline='')
                self.canvas.tag_raise(n, back)
                self.items[key] = n, back
        box = self.canvas.bbox('all')
        if not box:
            return
        a = self.area[1] if self.area and self.area[0] == origin else box
        area = origin, (min(a[0], box[0]), min(a[1], box[1]), max(a[2], box[2]), max(a[3], box[3]))
        if area != self.area:
            self.area, (x0, y0, x1, y1) = area, area[1]
            self.canvas.configure(scrollregion=(x0, y0, x1, y1))    # the canvas keeps game coordinates
            self.root.geometry(f'{x1 - x0}x{y1 - y0}+{origin[0] + x0}+{origin[1] + y0}')
            self.canvas.xview_moveto(0)
            self.canvas.yview_moveto(0)
