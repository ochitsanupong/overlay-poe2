"""The window of the game where the price of an item is set: which item it is, and what others ask for it.

sell.png is the top right of that window without any words, from a 1440 px high grab. Only looks: the player types the price.
"""
import pathlib

import cv2
import numpy as np

import match as M
import prices

HIGH = 1440                 # of the grab that the px below are from
SIGN = 478, 28              # where sell.png is in the window
ITEM, SIDES = (357.5, 268.5), (64, 65)     # middle of the item in the window; px of its cell there
NAME = 90, 200, 620, 234    # x0, y0, x1, y1 of its name
UNDER = 366, 430            # middle and foot of the window
FIT, NEAR = .72, .5         # of sell.png at full size, and of the small copy
SMALL = 8
WAIT = 2        # looks without a search over the whole picture after one that found nothing


class Sell:
    def __init__(self):
        self.sheet = M.imread(pathlib.Path(__file__).parent / 'sell.png', 0)
        self.h, self.last, self.wait = None, None, 0

    def resize(self, h):
        self.h, self.k = h, h / HIGH
        self.sign = cv2.resize(self.sheet, None, fx=self.k, fy=self.k, interpolation=cv2.INTER_AREA if self.k < 1 else cv2.INTER_CUBIC)
        self.little = cv2.resize(self.sign, None, fx=1 / SMALL, fy=1 / SMALL, interpolation=cv2.INTER_AREA)

    def find(self, frame):
        """Top left of the window in the grab of the game (RGB), or None. A small copy tells where to look."""
        if self.h != frame.shape[0]:
            self.resize(frame.shape[0])
        if self.last:       # still where it was
            at = self.near(frame, *self.last)
            if at:
                return at
            self.last = None
        elif self.wait:
            self.wait -= 1
            return None
        half = np.ascontiguousarray(frame[::4, ::4, 1])
        small = cv2.resize(half, (frame.shape[1] // SMALL, frame.shape[0] // SMALL), interpolation=cv2.INTER_AREA)
        _, best, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(small, self.little, cv2.TM_CCOEFF_NORMED))
        at = self.near(frame, x * SMALL, y * SMALL) if best > NEAR else None
        self.wait = 0 if at else WAIT
        return at

    def near(self, frame, x, y):
        """The same at about x, y of the sign"""
        h, w = self.sign.shape
        x0, y0 = max(0, round(x) - 12), max(0, round(y) - 12)
        part = cv2.cvtColor(np.ascontiguousarray(frame[y0:y0 + h + 24, x0:x0 + w + 24]), cv2.COLOR_RGB2GRAY)
        if part.shape[0] < h or part.shape[1] < w:
            return None
        _, best, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(part, self.sign, cv2.TM_CCOEFF_NORMED))
        if best < FIT:
            return None
        self.last = x0 + x, y0 + y
        return x0 + x - SIGN[0] * self.k, y0 + y - SIGN[1] * self.k

    def item(self, frame, at, matcher, cell):
        """Name of the item in it, or None when it is not known or larger than one cell"""
        best = None
        for side in SIDES:
            n = side * self.k * .5 + 8 * self.k      # half of what is cut out
            x, y = at[0] + ITEM[0] * self.k, at[1] + ITEM[1] * self.k
            part = frame[max(0, round(y - n)):round(y + n), max(0, round(x - n)):round(x + n)]
            if min(part.shape[:2]) < n:
                return None
            f = cell / (side * self.k)
            part = cv2.resize(cv2.cvtColor(np.ascontiguousarray(part), cv2.COLOR_RGB2BGR), None, fx=f, fy=f, interpolation=cv2.INTER_CUBIC if f > 1 else cv2.INTER_AREA)
            hit = matcher.match(part, part.shape[1] / 2 - cell / 2, part.shape[0] / 2 - cell / 2)
            if M.sure(hit) and (not best or hit[1] > best[1]):
                best = hit
        return best and best[0]

    def rarity(self, frame, at):
        """'Normal', 'Magic' or 'Rare' from the colour of the name, or None"""
        x0, y0, x1, y1 = (round(at[i % 2] + v * self.k) for i, v in enumerate(NAME))
        p = frame[max(0, y0):y1, max(0, x0):x1].reshape(-1, 3).astype(np.int16)
        p = p[p.max(1) > 150]
        if len(p) < 40 * self.k * self.k:
            return None
        r, g, b = np.median(p, 0)
        return 'Magic' if b - r > 40 else 'Rare' if min(r, g) - b > 50 and abs(r - g) < 45 else 'Normal' if max(r, g, b) - min(r, g, b) < 25 else None


def ask(chaos, exalted):
    """What to type: '4c', or '15ex' below 3 chaos, where whole chaos are too coarse"""
    return f'{round(chaos)}c' if chaos >= 3 else f'{max(1, round(chaos / exalted))}ex'


def advice(name, item, rarity, divine, exalted, called, sold=None):
    """What the card says: (name of the item, name for the player, rarity or '', ((title, price), ...), trend in % or None, offers or None, note, sold)
    sold: what sales.Sales.told() gives for it. When that is fresh it is the price in the middle; a rare one may have been worth something else."""
    kind = (item.get('kinds') or {}).get(rarity)
    chaos = kind[0] if kind else item['chaos']
    if chaos >= divine:
        its = f'{chaos / divine:.2f}d', f'{chaos / divine:.1f}d', f'{chaos * .9 / divine:.1f}d'
    else:
        its = f'{chaos:.1f}c', ask(chaos, exalted), ask(chaos * (.85 if chaos >= 3 else .9), exalted)
    note = ''
    if kind and kind[2] < prices.FEW:
        note = f'มีแค่ {kind[2]} ประกาศ ราคาอาจไม่ตรง'
    elif kind and rarity != 'Normal':
        note = 'ม็อดดีขายได้แพงกว่านี้ เช็กเว็บเทรดก่อน'
    elif item.get('unique'):
        note = 'ค่าสุ่มมีผลกับราคา เช็กเว็บเทรดก่อน'
    titles = ['ราคาตลาด', 'ตั้งขาย', 'อยากขายไว']
    if sold and sold[3] and rarity != 'Rare':
        titles[1], its = 'คุณขายได้ล่าสุด', (its[0], sold[0], its[2])
    return name, called, rarity if kind else '', tuple(zip(titles, its)), kind[1] if kind else None, kind[2] if kind else None, note, sold


# ---- the card under that window, in the looks of the small window for playing (pipwin.py)

WIDE, TOP, MIDDLE, LOW, ROUND = 440, 50, 88, 36, 12       # px, for a screen 1440 px high
INKS = {'Normal': '#e9e5dc', 'Magic': '#a5b0ff', 'Rare': '#f0e27a', '': '#ffc857'}
BACKS = {'Normal': '#2b2a33', 'Magic': '#22264a', 'Rare': '#3a3414', '': '#3a2f14'}


def size(what, k):
    """(w, h) of the card"""
    return round(WIDE * k), round((TOP + MIDDLE + LOW * (bool(what[7]) + (what[4] is not None) + bool(what[6]))) * k)


def card(canvas, x, y, k, what, icon):
    """Draws it with its middle at x and its top at y. Gives back the canvas items; the picture hangs on the canvas for as long as it is the last one."""
    from PIL import Image, ImageDraw, ImageTk

    import pipwin       # here, as that needs overlay.py
    import theme
    name, called, rarity, columns, trend, offers, note, sold = what
    px, s = lambda n: round(n * k), 4
    rows = [r for r in (bool(sold), trend is not None, bool(note)) if r]
    w, h = px(WIDE), px(TOP + MIDDLE + LOW * len(rows))
    im = Image.new('RGB', (w * s, h * s), theme.night.CARD)
    d = ImageDraw.Draw(im)
    d.rectangle((0, 0, w * s, px(TOP) * s), fill=BACKS[rarity])
    third = w / 3
    d.rounded_rectangle((round(third + px(5)) * s, px(TOP + 8) * s, round(2 * third - px(5)) * s, px(TOP + MIDDLE - 8) * s), px(10) * s, fill='#153d20')       # the one to type
    for i in range(len(rows)):
        v = px(TOP + MIDDLE + LOW * i) * s
        d.line((0, v, w * s, v), fill=theme.night.EDGE, width=s)
    im = im.resize((w, h), Image.LANCZOS)
    at = px(14)
    if icon is not None and icon.ndim == 3 and icon.shape[2] == 4:
        p = Image.fromarray(cv2.cvtColor(icon, cv2.COLOR_BGRA2RGBA))
        p.thumbnail((px(40), px(40)), Image.LANCZOS)
        im.paste(p, (at, (px(TOP) - p.height) // 2), p)
        at += px(48)
    marks = ['done'] if sold else []
    if trend is not None:
        marks.append('time')
    if note:
        marks.append('key')
    for i, mark in enumerate(marks):
        im.paste(pipwin.icon(mark, px(17), {'time': theme.night.DIM, 'done': theme.night.GREEN}.get(mark, theme.night.GOLD), theme.night.CARD), (px(14), px(TOP + MIDDLE + LOW * i + LOW / 2) - px(17) // 2))
    # round corners: the window knows only see-through or not
    mask = Image.new('L', (w * s, h * s), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w * s - 1, h * s - 1), px(ROUND) * s, fill=255)
    out = Image.new('RGB', (w, h), canvas['bg'])
    out.paste(im, (0, 0), mask.resize((w, h), Image.LANCZOS).point(lambda v: 255 * (v > 127)))
    canvas.sell_card = ImageTk.PhotoImage(out, master=canvas)
    left = round(x - w / 2)
    items = [canvas.create_image(left, y, image=canvas.sell_card, anchor='nw')]

    def text(tx, ty, words, size, ink, anchor='w', bold=True):
        items.append(canvas.create_text(left + tx, y + ty, text=words, fill=ink, anchor=anchor, font=(theme.FONT, -max(9, px(size)), 'bold' if bold else 'normal')))
    text(at, px(TOP / 2), called, 20, INKS[rarity])
    if rarity:
        text(w - px(14), px(TOP / 2), rarity, 15, INKS[rarity], 'e', False)
    for i, ((title, price), ink, size) in enumerate(zip(columns, (theme.night.TEXT, theme.night.GREEN, theme.night.GOLD), (25, 31, 25))):
        text(third * (i + .5), px(TOP + 25), title, 15, theme.night.DIM if i != 1 else '#bfe8c8', 'center', False)
        text(third * (i + .5), px(TOP + 56), price, size, ink, 'center')
    line = px(TOP + MIDDLE + LOW / 2)
    if sold:
        text(px(40), line, 'ขายได้ ' + '  '.join(sold[2]), 15, theme.night.GREEN)
        text(w - px(14), line, sold[1], 15, theme.night.DIM, 'e', False)
        line += px(LOW)
    if trend is not None:
        up = f'{"▲" if trend > 0 else "▼"} {abs(trend):.0f}%'
        text(px(40), line, '7 วัน', 15, theme.night.DIM, bold=False)
        text(px(98), line, up, 15, theme.night.GREEN if trend > 0 else theme.night.RED)
        text(w - px(14), line, f'{offers:,} ประกาศ' if offers < 10000 else '10,000+ ประกาศ', 15, theme.night.DIM, 'e', False)
        line += px(LOW)
    if note:
        text(px(40), line, note, 15, theme.night.TEXT, bold=False)
    return tuple(items)
