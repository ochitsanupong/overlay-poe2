"""What a divine was worth over time, when it moves much, and which currency kept its worth: measured by what it buys, not by another currency.
The points come from every download; the days before the first one from the 7 day lines of poe.ninja, and from what the log of maps wrote down."""
import json
import statistics
import time

import prices

CHAOS, DIVINE, EXALTED = 'Chaos Orb', 'Divine Orb', 'Exalted Orb'
UNITS = CHAOS, DIVINE, EXALTED
HOUR, DAY = 3600, 24 * 3600
KEEP = 120 * DAY
MUCH = .10              # a move of a divine that is told
CLOSE = .05             # less between two currencies is no difference
BASKET = 100            # items, the most traded, that stand for what money buys
UNKNOWN = 25            # what the log of maps wrote as long as no price was loaded


def levels(line):
    """The 8 days of an item from a line of farm.lines(), in divines, or None"""
    d = line.get('days') or []
    out = [1.0] + [1 + p / 100 for p in d if p is not None]
    return out if len(out) == 8 and min(out) > .01 else None


class Book:
    """d: {points: [[time, chaos of a divine, chaos of an exalted or None]], told: [time, chaos of a divine] of the last alarm}"""

    def __init__(self, league):
        self.league, self.file = league, prices.DIR / f'rates-{league}.json'
        try:
            self.d = json.loads(self.file.read_text(encoding='utf-8'))
            self.d['points'], self.d['told']
        except (OSError, ValueError, KeyError, TypeError):
            self.d = {'points': [], 'told': None}
        self.days, self.lines, self.day = [], {}, {}     # points of poe.ninja; {name: levels}; {name: change in chaos over the last day}

    def seed(self, points):
        """[(time, chaos of a divine)] that other files know, from before this one was kept"""
        first = self.d['points'][0][0] if self.d['points'] else 1e12
        old = {int(t // HOUR): [t, v, None] for t, v in points if v and v != UNKNOWN and t < first}
        self.d['points'] = sorted(old.values()) + self.d['points']

    def add(self, divine, exalted, now=None):
        """After each download. (old, new, hours between) when a divine moved much since then, else None"""
        now, p = now or time.time(), self.d['points']
        new = [now, round(divine, 3), round(exalted, 5)]
        if p and int(p[-1][0] // HOUR) == int(now // HOUR):
            p[-1] = new
        else:
            p.append(new)
        self.d['points'] = [i for i in p if now - i[0] < KEEP]
        told, out = self.d['told'], None
        base = told if told and now - told[0] < DAY else next((i for i in self.d['points'] if now - i[0] <= DAY), None)
        if base and abs(divine / base[1] - 1) >= MUCH:
            out, self.d['told'] = (base[1], divine, (now - base[0]) / HOUR), [now, divine]
        try:
            prices.save(self.file, json.dumps(self.d).encode())
        except OSError as e:
            print('rates not saved:', e)
        return out

    def week(self, lines, at):
        """lines: of farm.load(), at: their time. The lines of poe.ninja are in divines, but that of the divine is in chaos."""
        by = {i['name']: i for i in lines}
        dv, ex = by.get(DIVINE), by.get(EXALTED)
        own = levels(dv) if dv else None
        if not own:
            self.days, self.lines = [], {}
            return
        e = levels(ex) if ex else None
        self.days = [[at - (7 - k) * DAY, dv['chaos'] * own[k] / own[-1], ex['chaos'] * e[k] / e[-1] * own[k] / own[-1] if e else None] for k in range(8)]
        most = sorted((i for i in by.values() if i['name'] not in UNITS and i['volume'] >= 15 * i['chaos'] and levels(i)), key=lambda i: -i['volume'])[:BASKET]
        self.lines = {i['name']: [a * b for a, b in zip(levels(i), own)] for i in most}
        self.lines[DIVINE], self.lines[CHAOS] = own, [1] * 8
        if e:
            self.lines[EXALTED] = [a * b for a, b in zip(e, own)]

    def today(self, entries):
        """entries: of journal.History, every price of the last day by our own downloads"""
        self.day = {}
        if len(entries) > 1 and entries[-1][0] - entries[0][0] >= 12 * HOUR:
            old, new = entries[0][1], entries[-1][1]
            self.day = {n: new[n] / old[n] for n in new if old.get(n)}
            self.hours = (entries[-1][0] - entries[0][0]) / HOUR

    def line(self, span, each='chaos'):
        """[(time, chaos or exalted of a divine)] of the last `span` seconds, oldest first"""
        own = self.d['points']
        if not own:
            return []
        now = own[-1][0]
        ours = [p for p in own if each == 'chaos' or p[2]]
        first = ours[0][0] if ours else now
        all = [p for p in self.days if p[0] < first - 6 * HOUR] + ours
        return [(t, d if each == 'chaos' else d / e) for t, d, e in all if now - t <= span + HOUR and (each == 'chaos' or e)]

    def change(self, span=DAY):
        """(change of a divine in chaos, hours) over the time, or None"""
        l = self.line(span)
        if len(l) < 2 or l[-1][0] - l[0][0] < span / 4:
            return None
        return l[-1][1] / l[0][1] - 1, (l[-1][0] - l[0][0]) / HOUR

    def kept(self, back):
        """{currency: how much more it buys now than `back` days ago, .1 = 10 % more}, or {}"""
        if back == 1 and self.day:
            its = [v for n, v in self.day.items() if n in self.lines and n not in UNITS] or [v for n, v in self.day.items() if n not in UNITS]
            if len(its) >= 20 and DIVINE in self.day:
                goods, out = statistics.median(its), {CHAOS: 1, DIVINE: self.day[DIVINE]}
                p = [i for i in self.line_ex() if self.d['points'][-1][0] - i[0] <= 1.1 * DAY]
                if EXALTED in self.day:
                    out[EXALTED] = self.day[EXALTED]
                elif len(p) > 1 and p[-1][0] - p[0][0] > 12 * HOUR:
                    out[EXALTED] = p[-1][1] / p[0][1]
                elif EXALTED in self.lines:
                    out[EXALTED] = self.lines[EXALTED][-1] / self.lines[EXALTED][-2]
                return {n: v / goods - 1 for n, v in out.items()}
        its = [l[-1] / l[7 - back] for n, l in self.lines.items() if n not in UNITS]
        if len(its) < 20:
            return {}
        goods = statistics.median(its)
        return {n: self.lines[n][-1] / self.lines[n][7 - back] / goods - 1 for n in UNITS if n in self.lines}

    def line_ex(self):
        return [(t, e) for t, _, e in self.d['points'] if e]


def advise(week, day):
    """What to keep money in. week, day: Book.kept(). (kind, [currencies]): 'one', 'half' two of them, 'any' it makes no difference, or 'none' not enough known"""
    if not week or not day:
        return 'none', []
    a, b = max(week, key=week.get), max(day, key=day.get)
    if max(week.values()) - min(week.values()) < CLOSE and max(day.values()) - min(day.values()) < CLOSE:
        return 'any', []
    if a == b or (1 + day[b]) / (1 + day.get(a, 0)) - 1 < CLOSE:
        return 'one', [a]
    return 'half', [a, b]
