"""What the player's own things were sold for: read from the text of the page Trade > History that the player copied and pasted here.
This program does not open or load that page by itself, and keeps no name of an account. No window here."""
import json
import re
import time

import mapper
import prices

URL = 'https://www.pathofexile.com/trade2/history'
KEEP = 3000
FRESH = 3 * 86400       # s; a sale that is older is told, but it is not the price to ask
UNITS = {'second': 1, 'minute': 60, 'hour': 3600, 'day': 86400, 'week': 7 * 86400, 'month': 30 * 86400, 'year': 365 * 86400}
WHEN = re.compile(r'\s*(just now|now|today|yesterday|last (?:week|month|year)|(?:an?|a few|\d+) (?:second|minute|hour|day|week|month|year)s? ago)\s*$', re.I)
ROW = re.compile(r'\s*(.+?)\s+For:\s*([\d.,]+)\s*x\s+(.+)', re.S)
SHORT = {'Chaos Orb': 'c', 'Exalted Orb': 'ex', 'Divine Orb': 'd'}


def span(text, now):
    """(earliest, about, latest) time that '15 minutes ago' may mean; wide, as nobody says how it is rounded"""
    text = text.lower()
    if text in ('just now', 'now'):
        return now - 60, now, now
    if text == 'today':
        return now - 86400, now, now
    if text == 'yesterday':
        return now - 2 * 86400, now - 86400, now
    if text.startswith('last '):
        u = UNITS[text[5:]]
        return now - 2 * u, now - u, now
    many, unit = re.match(r'(an?|a few|\d+) (\w+?)s? ago', text).groups()
    n, u = int(many) if many.isdigit() else 5 if many == 'a few' else 1, UNITS[unit]
    return now - (n + 1) * u, now - n * u, now - max(0, n - 1) * u


def read(text, now=None):
    """(league, [[name, amount, currency, earliest, about, latest]]) of the page, the newest first; ('', []) when it is another text"""
    now, out = now or time.time(), []
    text = text.replace('\r', '').replace('\xa0', ' ')
    head, *rows = re.split(r'\bSold:', text)
    for r in rows:
        m = ROW.match(r)
        if not m:
            continue
        rest = ' '.join(m[3].split())       # the time stands right behind the name of the currency, or on the next line
        w = WHEN.search(rest)
        if not w:       # the last row has the foot of the page behind it
            w = re.search(WHEN.pattern[:-1], rest, re.I)
        if not w:
            continue
        try:
            many = float(m[2].replace(',', ''))
        except ValueError:
            continue
        out.append([' '.join(m[1].split()), many, rest[:w.start()].strip(), *span(w[1], now)])
    league = re.findall(r'PoE2 - (.+)', head)
    return league[-1].strip() if league and out else '', out


def kind(name):
    """'Ritual Tablet' of 'Brimming Ritual Tablet of Penance'; other names as they are"""
    return next((k for k in mapper.KINDS if k in name), name)


def price(many, currency):
    return f'{many:g}{SHORT[currency]}' if currency in SHORT else f'{many:g} {currency}'


def ago(t, now=None):
    s = max(0, (now or time.time()) - t)
    return 'เมื่อกี้' if s < 60 else f'{s / 60:.0f} นาทีก่อน' if s < 3600 else f'{s / 3600:.0f} ชม. ก่อน' if s < 86400 else f'{s / 86400:.0f} วันก่อน'


def card(canvas, k, rows, foot, picture, buttons=(), turn=None):
    """The list over the game: rows [(name, name for the player, told() or None, (sign, chaos) of a market that is far from it or None)]; foot: (text, colour); buttons: ((text, call), ...); picture: (name, px) -> PhotoImage or None;
    turn: (text, call) of the button for the other way to show it. Gives back its (w, h)"""
    import overlay
    import theme        # here, as the rest needs no window
    ink, px = theme.night, lambda n: round(n * k)
    text = lambda x, y, words, size, fill, anchor='w', bold=True: canvas.create_text(px(x), px(y), text=words, fill=fill, anchor=anchor, font=(theme.FONT, -max(9, px(size)), 'bold' if bold else 'normal'))
    wide, high, top = 360, 42, 44
    text(16, 23, 'Tablet ที่ขายได้ล่าสุด', 17, ink.ACCENT)
    if turn:
        canvas.create_polygon(overlay.rounded(px(wide - 86), px(10), px(wide - 12), px(36), px(12)), smooth=True, fill=ink.SOFT, outline='')
        text(wide - 49, 23, turn[0], 12, ink.TEXT, 'center')
        canvas.spots.append((px(wide - 86), px(10), px(wide - 12), px(36), turn[1]))
    canvas.shown = []       # the pictures hang on it
    for i, (name, called, told, market) in enumerate(rows):
        y = top + high * i
        canvas.create_line(0, px(y), px(wide), px(y), fill=ink.EDGE)
        im = picture(name, px(34))
        if im:
            canvas.shown.append(im)
            canvas.create_image(px(14), px(y + high / 2), image=im, anchor='w')
        text(58, y + high / 2, called, 16, ink.TEXT if told else ink.DIM)
        if told:
            text(wide - 100, y + high / 2, told[0], 20, ink.GREEN if told[3] else ink.DIM, 'e')
            text(wide - 14, y + high / 2 - (8 if market else 0), told[1], 12, ink.DIM, 'e', False)
            if market:
                text(wide - 14, y + high / 2 + 9, f'ตลาด {round(market[1], 1):g}c {market[0]}', 12, ink.GREEN if market[0] == '▲' else ink.RED, 'e')
        else:
            text(wide - 92, y + high / 2, '–', 18, ink.DIM, 'e')
    y = top + high * len(rows)
    canvas.create_line(0, px(y), px(wide), px(y), fill=ink.EDGE)
    text(16, y + 16, foot[0], 12, foot[1], bold=False)
    y, each = y + 32, (wide - 20) / max(1, len(buttons))
    for i, (words, call) in enumerate(buttons):
        x0, x1, main = 10 + each * i + 3, 10 + each * (i + 1) - 3, i == len(buttons) - 1
        canvas.create_polygon(overlay.rounded(px(x0), px(y), px(x1), px(y + 32), px(14)), smooth=True, fill=ink.ON if main else ink.SOFT, outline='')
        text((x0 + x1) / 2, y + 16, words, 14, '#ffffff' if main else ink.TEXT, 'center')
        canvas.spots.append((px(x0), px(y), px(x1), px(y + 32), call))
    return px(wide), px(y + 42)


def bar(canvas, k, rows, note, picture, buttons=()):
    """The same as a low strip, like the taskbar: a picture and the price of each. note: (text, colour) in place of the times, or None; buttons: ((text, call, width), ...)"""
    import overlay
    import theme
    ink, px = theme.night, lambda n: round(n * k)
    text = lambda x, y, words, size, fill, anchor='w', bold=True: canvas.create_text(px(x), px(y), text=words, fill=fill, anchor=anchor, font=(theme.FONT, -max(9, px(size)), 'bold' if bold else 'normal'))
    high, each, x = 46, 122, 4
    canvas.shown = []
    for i, (name, _, told, market) in enumerate(rows):
        if i:
            canvas.create_line(px(x), px(10), px(x), px(high - 10), fill=ink.EDGE)
        im = picture(name, px(32))
        if im:
            canvas.shown.append(im)
            canvas.create_image(px(x + 6), px(high / 2), image=im, anchor='w')
        low = told and not note
        at = text(x + 43, 16 if low or note else high / 2, told[0][:8] if told else '–', 17, (ink.GREEN if told[3] else ink.DIM) if told else ink.DIM)
        if market:      # which way the market is from it, and where
            canvas.create_text(canvas.bbox(at)[2] + px(4), px(17), text=f'{market[0]}{round(market[1], 1):g}', fill=ink.GREEN if market[0] == '▲' else ink.RED, anchor='w', font=(theme.FONT, -max(9, px(12)), 'bold'))
        if low:
            text(x + 43, 34, told[1], 11, ink.DIM, bold=False)
        x += each
    if note:
        text(47, 34, note[0], 11, note[1])
    x += 4
    for i, (words, call, wide) in enumerate(buttons):
        main = i == 1
        canvas.create_polygon(overlay.rounded(px(x), px(8), px(x + wide), px(high - 8), px(14)), smooth=True, fill=ink.ON if main else ink.SOFT, outline='')
        text(x + wide / 2, high / 2, words, 13, '#ffffff' if main else ink.TEXT, 'center')
        canvas.spots.append((px(x), px(8), px(x + wide), px(high - 8), call))
        x += wide + 6
    return px(x + 2), px(high)


class Sales:
    def __init__(self):
        self.file = prices.DIR / 'sales.json'
        try:
            self.d = json.loads(self.file.read_text(encoding='utf-8'))
            self.d['rows'], self.d['league'], self.d['time']        # all there?
        except (OSError, ValueError, KeyError, TypeError):
            self.d = {'league': '', 'time': 0, 'rows': {}}     # rows: {league: the newest first}

    @property
    def rows(self):
        return self.d['rows'].get(self.d['league'], [])

    def add(self, text, now=None):
        """Takes in a page. Gives back (new ones, all on the page); (0, 0) when the text is not one"""
        league, new = read(text, now)
        if not new:
            return 0, 0
        old = self.d['rows'].get(league, [])
        n = self.fresh(new, old)
        for a, b in zip(new[n:], old):      # seen twice, so the time is known better
            b[3], b[5] = max(a[3], b[3]), min(a[5], b[5])
            b[4] = min(max(b[4], b[3]), b[5])
        self.d['rows'][league] = (new[:n] + old)[:KEEP]
        self.d.update(league=league, time=now or time.time())
        try:
            prices.save(self.file, json.dumps(self.d, ensure_ascii=False).encode())
        except OSError as e:
            print('sales not saved:', e)
        return n, len(new)

    @staticmethod
    def fresh(new, old):
        """How many at the top of the page were not there the last time: from there on both lists go on the same way, at times that fit"""
        same = lambda a, b: a[:3] == b[:3] and a[3] <= b[5] + 60 and b[3] <= a[5] + 60
        return next((n for n in range(len(new)) if old and all(same(a, b) for a, b in zip(new[n:], old))), len(new))

    def of(self, name, many=5):
        """The last sales of an item, the newest first"""
        out = []
        for r in self.rows:
            if kind(r[0]) == name:
                out.append(r)
                if len(out) == many:
                    break
        return out

    def told(self, name, now=None):
        """(price of the last one, how long ago, the last ones, still fresh) or None"""
        its = self.of(name)
        if not its:
            return None
        now = now or time.time()
        return price(*its[0][1:3]), ago(its[0][4], now), tuple(price(*r[1:3]) for r in its), now - its[0][4] < FRESH
