"""Stack counts: the white number with a black outline at the top left (currency) or bottom right (tablets) of an item.

digits.png holds 0 to 9 as the game draws them with its Thai font, from a 1440 px high grab.
"""
import pathlib

import cv2
import numpy as np

import match as M

HIGH, WIDE = 16, 18     # one digit in digits.png
WHITE = 170             # the darkest channel of the number is brighter than this
CELL = 70.13            # px of a normal cell in that grab
TALL = .185, .265       # height of a digit, of a normal 52.6 px cell
FIT, LEAD = .86, .02    # score of a digit, and its lead over the next one


def canvas(px):
    """A digit at the height of digits.png, in the middle of its box."""
    w = min(WIDE, max(1, round(px.shape[1] * HIGH / px.shape[0])))
    px = cv2.resize(px, (w, HIGH), interpolation=cv2.INTER_AREA if px.shape[0] > HIGH else cv2.INTER_LINEAR)
    out = np.zeros((HIGH, WIDE), np.float32)
    x = (WIDE - w) // 2
    out[:, x:x + w] = px
    return out


def norm(a):
    a = a - a.mean()
    return a.ravel() / (np.linalg.norm(a) + 1e-6)


class Digits:
    def __init__(self):
        sheet = M.imread(pathlib.Path(__file__).parent / 'digits.png', 0).astype(np.float32)
        self.known = [norm(np.roll(sheet[:, i * WIDE:(i + 1) * WIDE], s, 1)) for i in range(10) for s in (0, -1, 1)]
        bar = np.zeros((HIGH, WIDE), np.float32)        # the strokes of the II and III on better currency are no ones
        for w in (3, 4, 5):
            bar[:] = 0
            bar[:, (WIDE - w) // 2:(WIDE - w) // 2 + w] = 255
            self.known.append(norm(bar))
        self.known = np.stack(self.known)
        self.seen = {}      # {pixels: count}: the same picture is read once

    def digit(self, px):
        s = (self.known @ norm(canvas(px))).reshape(11, 3).max(1)
        a, b = np.argsort(-s)[:2]
        return int(a) if a < 10 and s[a] > FIT and s[a] - s[b] > LEAD else None

    def corner(self, px, cell, low):
        """The number in px (darkest channel of one corner), or None. low: it ends at the right edge, else it starts at the left."""
        n, label, box, _ = cv2.connectedComponentsWithStats((px > WHITE).astype(np.uint8), connectivity=8)
        got = []
        for i in range(1, n):
            x, y, w, h = box[i][:4]
            if TALL[0] * cell <= h <= TALL[1] * cell and .04 * cell < w < .25 * cell:
                d = self.digit(np.where(label[y:y + h, x:x + w] == i, px[y:y + h, x:x + w], 0).astype(np.float32))
                got.append((x, y, w, h, d, True))
            elif h > .1 * cell and w > .03 * cell:
                got.append((x, y, w, h, None, False))       # not as tall as a digit
        if low:
            got = [g for g in sorted(got, key=lambda g: -g[0])]
        else:
            got.sort()
        run = []
        for g in got:       # side by side, on one line
            if run:
                a, b = (g, run[-1]) if low else (run[-1], g)
                near = -.06 * cell < b[0] - a[0] - a[2] < .09 * cell
                top, foot = run[0][1], run[0][1] + run[0][3]
                # a digit has a black edge around it: also when art touches it, the white reaches from the top of the others to their foot. Less is art alone
                full = g[1] <= top + .03 * cell and g[1] + g[3] >= foot - .03 * cell
                if near and g[4] is None:
                    if full:
                        return None
                    continue
                if not (near and abs(b[1] - a[1]) < .05 * cell):
                    break
            elif not g[5]:
                continue
            if not run and (low and px.shape[1] - g[0] - g[2] > .2 * cell or not low and g[0] > .24 * cell):
                break       # not at the edge
            run.append(g)
        if any(g[4] is None for g in run):
            return None     # part of a number would be a wrong number
        if not run or len(run) > 4:
            return None
        return int(''.join(str(g[4]) for g in (run[::-1] if low else run))) or None

    def read(self, img, x, y, size, cell):
        """Count of the item whose square of `size` px has its top left at x, y in img; None when there is no number to read."""
        x, y, n = max(0, round(x)), max(0, round(y)), round(size)
        c = img[y:y + n, x:x + n]
        if min(c.shape[:2]) < n * .9:
            return None
        key = c.tobytes()
        if key not in self.seen:
            if len(self.seen) > 1500:
                self.seen.clear()
            dark = c.min(2)
            if abs(cell - CELL) > 1:        # to the size of digits.png: thin strokes break up below it
                dark = cv2.resize(dark, None, fx=CELL / cell, fy=CELL / cell, interpolation=cv2.INTER_CUBIC if cell < CELL else cv2.INTER_AREA)
                cell = CELL
            a = self.corner(dark[:round(cell * .5), :round(cell * .95)], cell, False)
            self.seen[key] = a if a is not None else self.corner(dark[-round(cell * .5):, -round(cell * .95):], cell, True)
        return self.seen[key]

    def gold(self, img, cell):
        """The gold under the bag, like 4,018,440: gold digits on black with a comma after every third; img: a grab of that line. None when in doubt."""
        light = img.max(2) if img.size else np.zeros((1, 1), np.uint8)
        if light.max() < 120:
            return None
        k = 3 * CELL / cell
        light = cv2.resize(light, None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
        for part in (.72, .64, .8):     # neighbours grow together below, thin strokes break above
            n, label, box, _ = cv2.connectedComponentsWithStats((light > part * np.percentile(light, 99.5)).astype(np.uint8), connectivity=8)
            tall = sorted((tuple(box[i][:4]), i) for i in range(1, n) if .42 * CELL <= box[i][3] <= .6 * CELL and box[i][2] < .62 * CELL)
            if not tall:
                continue
            line = tall[-1][0][1]
            tall = [t for t in tall if abs(t[0][1] - line) < .1 * CELL]
            digits = []
            for (x, y, w, h), i in tall:
                px = np.where(label[y:y + h, x:x + w] == i, light[y:y + h, x:x + w], 0).astype(np.float32)
                s = (self.known @ norm(canvas(px))).reshape(11, 3).max(1)[:10]
                a, b = np.argsort(-s)[:2]
                digits.append(int(a) if s[a] > .76 and s[a] - s[b] > .015 else None)
            commas = [box[i][0] for i in range(1, n) if .04 * CELL < box[i][3] < .3 * CELL and box[i][2] < .2 * CELL and box[i][1] > line + .28 * CELL]
            at = [sum(t[0][0] < c for t in tall) for c in commas]
            want = [len(tall) - 3 * i for i in range((len(tall) - 1) // 3, 0, -1)]
            if None not in digits and sorted(set(at) & set(range(1, len(tall)))) == want:
                return int(''.join(map(str, digits)))
        return None
