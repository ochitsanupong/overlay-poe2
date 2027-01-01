"""The log of maps: what each cost, gave and left over. Kept in the cache folder. A session (Store.now) is a farm with a set that is being run;
every map it goes through becomes a Rec of its own."""
import json
import statistics
import time

import farm
import prices
import tongue

KEEP = 3000     # maps
NEAR = 12       # maps; a deferred item that came into the bag so soon after is that one, also when its window was not read
SHORT = 20      # seconds; less is a look inside
LONG, HOME = 3600, 900          # s in a map and at home after it: more, in a record from before idle time was left out, was not played


class Rec:
    """d, as it is saved: {id, s (start of its session), farm, name, set, map, start, time (in the map), active (with the way home), count (maps; 1 but for old logs),
    cost: [[item, pieces a map, chaos of one or None]], loot and used: {name: [count, chaos]}, extra: [[text, chaos]],
    defer: [{name, names, count, chaos (of all), state: wait, got or lost}], gold, divine}"""

    def __init__(self, d):
        self.d = d

    @property
    def missing(self):
        return [i for i, n, p in self.d['cost'] if n and p is None]

    @property
    def spent(self):
        """Orbs used in the map. Those that are in the cost already do not count twice."""
        known = {i for i, n, _ in self.d['cost'] if n}
        return {k: v for k, v in self.d['used'].items() if k not in known}

    @property
    def cost(self):
        return sum(n * p for _, n, p in self.d['cost'] if p is not None) * self.d['count'] + sum(v for _, v in self.spent.values()) - sum(v for _, v in self.d['extra'] if v < 0)

    @property
    def deferred(self):
        """Of the items deferred here, those that came into the bag. What still waits may never come: it is no income yet."""
        return sum(x['chaos'] for x in self.d['defer'] if x['state'] == 'got')

    @property
    def gain(self):
        return sum(v for _, v in self.d['loot'].values()) + sum(v for _, v in self.d['extra'] if v > 0) + self.deferred

    @property
    def net(self):
        return self.gain - self.cost

    @property
    def empty(self):
        d = self.d
        return d['time'] < SHORT and not (d['loot'] or d['used'] or d['extra'] or d['defer'])

    def add(self, what, name, count, chaos):
        """what: loot or used; chaos: of one"""
        e = self.d[what].setdefault(name, [0, 0])
        e[0] += count
        e[1] += count * chaos


def total(recs):
    """Many maps as one Rec, for sums."""
    d = {'cost': [], 'loot': {}, 'used': {}, 'extra': [], 'defer': [], 'count': sum(r.d['count'] for r in recs), 'time': 0, 'active': 0, 'gold': 0}
    price = {}
    for r in recs:
        for k in ('time', 'active', 'gold'):
            d[k] += r.d[k]
        for k in ('loot', 'used'):
            for n, (c, v) in (r.d[k] if k == 'loot' else r.spent).items():
                e = d[k].setdefault(n, [0, 0])
                e[0] += c
                e[1] += v
        for i, n, p in r.d['cost']:
            e = price.setdefault(i, [0, 0, True])
            e[0] += n * r.d['count']
            e[1] += n * r.d['count'] * (p or 0)
            e[2] &= p is not None or not n
        d['extra'] += r.d['extra']
        d['defer'] += r.d['defer']
    many = max(1, d['count'])
    d['cost'] = [[i, n / many, (v / n if n else 0) if ok or v else None] for i, (n, v, ok) in price.items()]
    return Sum(d)


class Sum(Rec):
    @property
    def spent(self):        # the maps left out what was in their own cost
        return self.d['used']


def old(d):
    """A round of the version before, which had many maps in one."""
    n = max(1, len(d['maps']) + d['fix'])
    return {'id': 'old', 's': d['start'], 'farm': d['farm'], 'name': d['name'], 'set': farm.GUIDE.get(d['farm'], 'แพง') if d['cost'] else '', 'map': d['maps'][0]['name'] if n == 1 and d['maps'] else f'{n} แมพ', 'start': d['start'], 'time': sum(m['time'] for m in d['maps']), 'active': d['active'], 'count': n,
            'cost': d['cost'], 'loot': d['loot'], 'used': d['used'], 'extra': d['extra'], 'defer': [], 'gold': 0, 'divine': d['divine']}


def mend(recs):
    """Records that counted the time while nobody played get the usual time of the others; what they had stays in `was`. True when there were some."""
    old = [r for r in recs if not r.get('awake') and not r.get('was') and r['count'] == 1]
    fine = [r for r in recs if r['count'] == 1 and SHORT * 3 < r['time'] <= LONG and 0 <= r['active'] - r['time'] <= HOME]
    odd = [r for r in old if r['time'] > LONG or r['active'] - r['time'] > HOME]
    if len(fine) < 10 or not odd:
        return False
    time, home = statistics.median(r['time'] for r in fine), statistics.median(r['active'] - r['time'] for r in fine)
    for r in odd:
        r['was'] = [r['time'], r['active']]
        rest = r['active'] - r['time']
        r['time'] = time if r['time'] > LONG else r['time']
        r['active'] = r['time'] + (home if rest > HOME else max(0, rest))
    return True


def settle(recs):
    """Deferred items that came into the bag while the Favours window was not read counted twice: there, and as loot of the later map. True when there were some."""
    some = False
    for i, r in enumerate(recs):
        if r.get('sure'):
            continue
        r['sure'] = some = True
        for name in list(r['loot']):
            for x in (x for before in recs[max(0, i - NEAR):i] for x in before['defer']):
                count, chaos = r['loot'].get(name, (0, 0))
                if x['state'] == 'wait' and name in x['names'] and x['count'] <= count:
                    x['state'], x['name'] = 'got', name
                    r['loot'][name] = [count - x['count'], chaos * (count - x['count']) / count]
                    if not r['loot'][name][0]:
                        del r['loot'][name]
    return some


class Store:
    def __init__(self):
        self.now_file, self.file = prices.DIR / 'farmlog-now.json', prices.DIR / 'farmlog.json'
        past = self.read(self.file, None)
        if past is None:
            past = [old(d) for d in [*self.read(prices.DIR / 'runs.json', []), self.read(prices.DIR / 'run-now.json', None)] if d and (d['maps'] or d['loot'] or d['extra'])]
        mended = mend(past) | settle(past)
        self.past = [Rec(d) for d in past]      # finished maps, oldest first
        d = self.read(self.now_file, None) or {}
        self.now = d.get('now')     # {farm, name, set, cost, divine, start, going} of the session, or None
        self.live = Rec(d['live']) if d.get('live') else None       # the map in progress, until the next one begins
        self.town = True            # went home since the map began
        self.shown = set()          # names of deferred items that the Favours window of this map had
        self.back = []              # deferred items that the last look at it found to have come back
        if self.now:
            self.now['going'] = False       # the program was closed: what happened in between is not known
        if mended:
            self.save(True)

    @staticmethod
    def read(file, other):
        try:
            return tongue.read(json.loads(file.read_text(encoding='utf-8')))
        except (OSError, ValueError):
            return other

    def save(self, past=False):
        try:
            prices.save(self.now_file, json.dumps(tongue.write({'now': self.now, 'live': self.live.d if self.live else None}), ensure_ascii=False).encode())
            if past:
                self.past = self.past[-KEEP:]
                prices.save(self.file, json.dumps(tongue.write([r.d for r in self.past]), ensure_ascii=False).encode())
        except OSError as e:
            print('log not saved:', e)

    going = property(lambda self: bool(self.now and self.now['going']))

    def all(self):
        return self.past + [self.live] * bool(self.live)

    def session(self):
        """Maps of this session, with the one in progress."""
        return [r for r in self.all() if self.now and r.d['s'] == self.now['start']]

    def begin(self, farm, name, level, cost, divine):
        self.now, self.town = {'farm': farm, 'name': name, 'set': level, 'cost': cost, 'divine': divine, 'start': time.time(), 'going': True}, True
        self.save()

    def close(self):
        """The map in progress goes to the finished ones."""
        r, self.live = self.live, None
        if r and not r.empty:
            self.past.append(r)
            return r

    def end(self):
        self.close()
        self.now = None
        self.save(True)

    def tick(self, key, name, in_map, dt):
        """Every second or so. key: (area, seed) the player is in, or None. True when a new map began."""
        if not self.going:
            return False
        dt = min(max(dt, 0), 30)        # the computer may have slept
        if self.live:
            self.live.d['active'] += dt
        if not key:
            return False
        if not in_map:
            self.town = True
            return False
        id, new = f'{key[0]}:{key[1]}', False
        if not self.live or self.live.d['id'] != id:
            again = next((r for r in self.past[-20:] if r.d['id'] == id), None)      # one map is one record, whatever was started or ended in it
            if again or not self.live or self.town or key[0].startswith('Map'):     # else a part of the same map, reached without going home
                self.close()
                self.shown = set()
                if again:
                    self.past.remove(again)
                    self.live, n = again, self.now
                    if again.d['farm'] == farm.AUTO.key and n['farm'] != farm.AUTO.key:       # a farm was started in the middle of it: all of the map is of the farm
                        again.d.update({'s': n['start'], 'farm': n['farm'], 'name': n['name'], 'set': n['set'], 'cost': [list(c) for c in n['cost']], 'divine': n['divine']})
                    elif again.d['farm'] == n['farm'] == farm.AUTO.key:
                        again.d['s'] = n['start']
                else:
                    n = self.now
                    self.live, new = Rec({'id': id, 's': n['start'], 'farm': n['farm'], 'name': n['name'], 'set': n['set'], 'map': name, 'start': time.time(), 'time': 0, 'active': 0, 'count': 1,
                                          'cost': [list(c) for c in n['cost']], 'loot': {}, 'used': {}, 'extra': [], 'defer': [], 'gold': 0, 'divine': n['divine'], 'awake': True, 'sure': True}), True
                self.save(True)
        self.town = False
        self.live.d['time'] += dt
        return new

    def waiting(self):
        """[(Rec, deferral)] not fetched yet, oldest first."""
        return [(r, x) for r in self.all() for x in r.d['defer'] if x['state'] == 'wait']

    def ritual(self, marked, worth):
        """marked: [((names), count)] with the sign of a deferred item in the Favours window; worth: (name) -> chaos of one.
        What was not deferred before belongs to this map. Gives back the new ones."""
        if not self.going or not self.live:
            return []
        left, new, self.back = [x for _, x in self.waiting()], [], []
        for names, count, *final in marked:
            self.shown |= set(names)
            same = next((x for x in left if (set(x['names']) & set(names) or not x['names'] and not names) and x['count'] == count), None)
            if same:
                left.remove(same)
                if same.get('in') != self.live.d['id']:      # it came back in this map
                    same['in'], same['times'] = self.live.d['id'], same.get('times', 0) + 1
                    self.back.append(same)
                same['last'], same['final'] = time.time(), bool(final and final[0])
                continue
            name = min(names, key=worth) if names else ''       # look-alikes without colour: the cheapest, it can be changed later
            new.append({'name': name, 'names': list(names), 'count': count, 'chaos': worth(name) * count if name else 0, 'state': 'wait', 'in': self.live.d['id'], 'last': time.time()})
        self.live.d['defer'] += new
        return new

    def fetch(self, name, count):
        """The bag got something that waited: it counts on the map where it was deferred. Pieces that are left as new loot."""
        near = {r.d['id'] for r in self.all()[-NEAR - 1:]}
        for r, x in self.waiting():
            if (name in self.shown or r.d['id'] in near or x.get('in') in near) and name in x['names'] and x['count'] <= count:
                x['state'], x['name'] = 'got', name
                count -= x['count']
        return count

    def drop(self, rec):
        if rec is self.live:
            self.live = None
        else:
            self.past.remove(rec)
        self.save(True)
