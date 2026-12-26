"""Where prices may go in a day, with a check of how good such a guess was on the days before.

Everything is measured in Divine Orbs, like the 7 day lines of poe.ninja. The guess is simple on purpose: tomorrow's change is a part `k` of the mean change
of the last three days, k < 0 when prices turned back lately. k comes from the past days, and the last known day, which k has not seen, tells whether it helps.
"""
import json
import math
import time

import prices

LEAST_TRADE, LEAST_COUNT = 3, 15        # divines traded, and pieces: below that a price is an accident
KS = [i / 10 for i in range(-10, 11)]
DAY = 24 * 3600


class Item:
    def __init__(self, line, divine):
        """line: of farm.lines(); divine: chaos for one"""
        self.name, self.chaos, self.volume = line['name'], line['chaos'], line['volume']
        self.divines = self.chaos / divine
        self.levels = [1.0] + [1 + p / 100 for p in line.get('days') or [] if p is not None]
        ok = len(self.levels) == 8 and min(self.levels) > .01
        self.steps = [math.log(b / a) for a, b in zip(self.levels, self.levels[1:])] if ok else []
        self.solid = bool(self.steps) and self.volume / divine >= LEAST_TRADE and self.volume >= LEAST_COUNT * self.chaos


def spread(steps):
    """Usual size of a day's change; never tiny, since a price that stood still for days can still jump."""
    return max(.03, math.sqrt(sum(s * s for s in steps) / len(steps)))


def guess(steps, k):
    m = sum(steps[-3:]) / 3
    return max(-.4, min(.4, k * m))


class Forecast:
    """The items of one download with a guess for each, and how the same guess did before."""

    def __init__(self, lines, divine):
        self.items = [i for i in (Item(l, divine) for l in lines) if i.name != 'Divine Orb']
        solid = [i for i in self.items if i.solid]
        self.count, self.k, self.edge, self.hits, self.tried, self.held, self.wide = len(solid), 0, 0, 0, 0, None, 1.3
        if len(solid) < 30:
            return

        def loss(k, t):     # in sizes of the item's usual change, cut off so that no single jump decides
            return sum(min(3, abs(i.steps[t] - guess(i.steps[:t], k)) / spread(i.steps[:t])) for i in solid) / len(solid)
        k = min(KS, key=lambda k: (loss(k, 4) + loss(k, 5), abs(k)))
        # the width that held 80 % of the days before
        off = sorted(abs(i.steps[t] - guess(i.steps[:t], k)) / spread(i.steps[:t]) for i in solid for t in (4, 5))
        self.wide = off[int(len(off) * .8)]
        # the day that was not used above
        self.edge = 1 - loss(k, 6) / loss(0, 6) if loss(0, 6) else 0
        called = [i for i in solid if abs(guess(i.steps[:6], k)) >= .02 and abs(i.steps[6]) >= .005]
        self.tried, self.hits = len(called), sum((guess(i.steps[:6], k) > 0) == (i.steps[6] > 0) for i in called)
        self.held = sum(abs(i.steps[6] - guess(i.steps[:6], k)) <= self.wide * spread(i.steps[:6]) for i in solid) / len(solid)
        self.k = min(KS, key=lambda k: (loss(k, 4) + loss(k, 5) + loss(k, 6), abs(k)))

    @property
    def skill(self):
        """'some', 'weak' or 'none': 'none' when the guess was no better than "nothing changes" on the day it had not seen."""
        if self.tried < 20 or self.edge <= 0 or self.k == 0:
            return 'none'
        return 'some' if self.edge >= .03 and self.hits / self.tried >= .58 else 'weak'

    def of(self, i):
        """(low, middle, high) change in a day, as fractions; None without enough data."""
        if not i.steps:
            return None
        g, s = guess(i.steps, self.k), spread(i.steps) * self.wide
        return math.exp(g - s) - 1, math.exp(g) - 1, math.exp(g + s) - 1

    def verdict(self, i):
        """(word, kind) kind: 'up', 'down', 'risk' or 'flat'"""
        f, week = self.of(i), i.levels[-1] - 1
        if i.steps[-1] > max(.25, 2 * spread(i.steps[:-1])) or week > 1.5:
            return 'พุ่งแรงไปแล้ว เสี่ยงดอย', 'risk'
        if self.skill == 'none':
            return 'ไม่มีสัญญาณ', 'flat'
        if f[1] >= .03:
            return 'มีแนวโน้มขึ้น', 'up'
        return ('มีแนวโน้มลง', 'down') if f[1] <= -.03 else ('ทรงตัว', 'flat')

    def ranked(self, most=1e9, by='up'):
        """Solid items up to `most` divines each. by: 'up', 'down', 'calm' or 'trade'"""
        solid = [i for i in self.items if i.solid and i.divines <= most]
        up = {id(i): self.of(i)[1] / spread(i.steps) for i in solid}
        keys = {'up': lambda i: (self.verdict(i)[1] != 'risk', up[id(i)], i.volume), 'down': lambda i: (-up[id(i)], i.volume), 'calm': lambda i: (-spread(i.steps), i.volume), 'trade': lambda i: i.volume}
        return sorted(solid, key=keys[by], reverse=True)


class Record:
    """Guesses of past days next to what happened, and what the player noted as bought. Kept between starts."""

    def __init__(self, league):
        self.file = prices.DIR / f'predict-{league}.json'
        try:
            d = json.loads(self.file.read_text(encoding='utf-8'))
            self.open, self.done, self.held = d['open'], d['done'], d['held']
        except (OSError, ValueError, KeyError, TypeError):
            self.open, self.done, self.held = [], [], []      # [[time, {name: [divines, guess]}]], [[time, hits, tried]], [{name, divines, n, time}]

    def save(self):
        try:
            prices.save(self.file, json.dumps({'open': self.open, 'done': self.done, 'held': self.held}).encode())
        except OSError as e:
            print('price notes not saved:', e)

    def see(self, forecast, now=None):
        """Checks guesses that are a day old and writes down new ones, once in 20 hours."""
        now, today = now or time.time(), {i.name: i.divines for i in forecast.items}
        for t, guesses in self.open:
            if 20 * 3600 <= now - t <= 32 * 3600:
                real = [(g, today[n] / d - 1) for n, (d, g) in guesses.items() if n in today and abs(today[n] / d - 1) >= .005]
                if real:
                    self.done.append([t, sum((g > 0) == (r > 0) for g, r in real), len(real)])
        self.open = [e for e in self.open if now - e[0] < 20 * 3600]
        self.done = self.done[-30:]
        if not self.open and forecast.skill != 'none':
            called = {i.name: [i.divines, forecast.of(i)[1]] for i in forecast.items if i.solid and abs(forecast.of(i)[1]) >= .02}
            if called:
                self.open.append([now, called])
        self.save()

    def score(self):
        return sum(d[1] for d in self.done), sum(d[2] for d in self.done)

    def buy(self, name, divines, n):
        self.held.append({'name': name, 'divines': divines, 'n': n, 'time': time.time()})
        self.save()

    def drop(self, k):
        del self.held[k]
        self.save()
