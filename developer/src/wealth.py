"""What is in the special stash tabs, noted each time one is looked at, and how the sum went from day to day. No window here."""
import json
import time

import prices
import stash

PAGES = {'rune': ('Rune', 'Rune Kalguuran', 'Soul Core', 'Idol', 'Augment')}
NAMES = {part: 'Rune' if part == 'rune' else tab for tab, part in stash.PART.items()}
KEEP = 4000     # points of the line
JOIN = 120      # s; changes within this are one point


def title(key):
    part, _, page = key.partition(':')
    return PAGES[part][int(page)] if part in PAGES and int(page) < len(PAGES[part]) else NAMES.get(part, part)


class Wealth:
    """d: {tabs: {'part:page': {time, items: {name: [count, known, chaos of one]}}}, other: chaos that the player typed, fresh: chaos that was there
    when a tab was seen for the first time (no gain), points: [[time, chaos, chaos of a divine, fresh]]}"""

    def __init__(self, league):
        self.league, self.file, self.before = league, prices.DIR / f'wealth-{league}.json', None
        try:
            self.d = json.loads(self.file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.d = {'tabs': {}, 'other': 0, 'fresh': 0, 'points': []}

    def see(self, key, details, worth, divine, now=None):
        """details: [(name, chaos, count or None, box)] of the open tab. Counts when two looks are the same. True when something changed."""
        look = key, tuple(sorted((n, c or 0) for n, _, c, _ in details))
        same, self.before = look == self.before, look
        if not same or not details:
            return False
        old = self.d['tabs'].get(key)
        items = {}
        for n, chaos, count, _ in details:
            was = old['items'].get(n) if old else None
            items[n] = [count or (was[0] if was else 1), bool(count), chaos]
        now = now or time.time()
        new = not old or old['items'] != items
        self.d['tabs'][key] = {'time': now, 'items': items}
        if not old:
            self.d['fresh'] += self.value(key, worth)
        if new:
            self.point(worth, divine, now)
        return new

    def value(self, key, worth):
        return sum(c * worth.get(n, p) for n, (c, _, p) in self.d['tabs'][key]['items'].items())

    def total(self, worth):
        return sum(self.value(k, worth) for k in self.d['tabs']) + self.d['other']

    def unsure(self):
        return any(not known for t in self.d['tabs'].values() for _, known, _ in t['items'].values())

    def items(self, worth):
        """[(name, count, chaos of all)] in all tabs, dearest first"""
        all = {}
        for t in self.d['tabs'].values():
            for n, (c, _, p) in t['items'].items():
                e = all.setdefault(n, [0, 0])
                e[0] += c
                e[1] += c * worth.get(n, p)
        return sorted(((n, c, v) for n, (c, v) in all.items()), key=lambda i: -i[2])

    def point(self, worth, divine, now=None):
        now, p = now or time.time(), self.d['points']
        new = [now, round(self.total(worth), 2), divine, round(self.d['fresh'], 2)]
        # the first look of a day stays: the day is measured from it
        if len(p) > 1 and now - p[-1][0] < JOIN and day(p[-2][0]) == day(now) == day(p[-1][0]):
            p[-1] = new
        else:
            p.append(new)
        del p[:-KEEP]
        self.save()

    def save(self):
        try:
            prices.save(self.file, json.dumps(self.d, ensure_ascii=False).encode())
        except OSError as e:
            print('stash value not saved:', e)

    def set_other(self, chaos, worth, divine):
        """Money that no tab shows. The first number is no gain, a later one tells what changed."""
        if not self.d['other']:
            self.d['fresh'] += chaos
        self.d['other'] = chaos
        self.point(worth, divine)

    def forget(self, key, worth, divine):
        """The tab goes, and what it held is no loss."""
        self.d['fresh'] -= self.value(key, worth)
        del self.d['tabs'][key]
        self.point(worth, divine)

    def days(self):
        """[(date, chaos at its end, change over the day, chaos of a divine, when that change began)], oldest first. Tabs that were new do not count as a change."""
        out, before, by = [], None, {}
        for p in self.d['points']:
            by.setdefault(day(p[0]), []).append(p)
        for d, ps in sorted(by.items()):
            first, last = before or ps[0], ps[-1]
            out.append((d, last[1], (last[1] - last[3]) - (first[1] - first[3]), last[2], first[0]))
            before = last
        return out


def day(t):
    return time.strftime('%Y-%m-%d', time.localtime(t))
