"""What happened while playing: areas, deaths and levels from the log file the game writes, loot from the bag, and prices over the last day.

Only reads the log file (logs/Client.txt of the game), and only the lines about areas, deaths and levels: chat is not looked at.
"""
import json
import os
import pathlib
import re
import time
from collections import Counter, deque

import lang
import prices

AREAS = json.loads((pathlib.Path(__file__).parent / 'areas.json').read_text(encoding='utf-8'))
ENGLISH = json.loads((pathlib.Path(__file__).parent / 'areas-en.json').read_text(encoding='utf-8'))       # only where it differs
LINE = re.compile(r'^(\d{4}/\d\d/\d\d \d\d:\d\d:\d\d) \d+ \w+ \[\w+ Client \d+\] (.*)$')
AREA = re.compile(r'^Generating level (\d+) area "([^"]+)" with seed (\d+)')
SLAIN = re.compile(r'^: (\S+)\s*(?:has been slain|ถูกสังหาร|ถูกฆ่า|ตายแล้ว)')
LEVEL = re.compile(r'^: (\S+) \(([^)]+)\).*?(?:level|เลเวล)\s*(\d+)', re.I)
BACK = 3_000_000        # bytes at the end of the log to look at first, for the maps of today
DAY = 24 * 3600


def called(area):
    return ENGLISH.get(area) if lang.GAME == 'en' and area in ENGLISH else AREAS.get(area, area)


def safe(area):
    """A town or hideout: items that show up in the bag there come from the stash or trade."""
    return 'town' in area.lower() or 'Hideout' in area and not area.endswith('_Claimable') or area == 'G_login'


def is_map(area):
    return not safe(area) and not re.match(r'(G\d|C_G|P\d)', area)


def clock(seconds):
    s = max(0, int(seconds))
    return f'{s // 3600}:{s // 60 % 60:02}:{s % 60:02}' if s >= 3600 else f'{s // 60}:{s % 60:02}'


def folders():
    """Places where the game may be installed."""
    out = []
    try:
        import winreg
        for root, key, name in ((winreg.HKEY_CURRENT_USER, r'Software\GrindingGearGames\Path of Exile 2', 'InstallLocation'), (winreg.HKEY_CURRENT_USER, r'Software\Valve\Steam', 'SteamPath')):
            try:
                with winreg.OpenKey(root, key) as k:
                    out.append(pathlib.Path(winreg.QueryValueEx(k, name)[0]))
            except OSError:
                pass
    except ImportError:
        pass
    base = pathlib.Path(os.environ.get('ProgramFiles(x86)', r'C:\Program Files (x86)'))
    out += [base / 'Steam', base / 'Grinding Gear Games' / 'Path of Exile 2']
    for steam in list(out):
        try:
            text = (steam / 'steamapps' / 'libraryfolders.vdf').read_text(encoding='utf-8', errors='ignore')
            out += [pathlib.Path(p.replace('\\\\', '\\')) for p in re.findall(r'"path"\s+"([^"]+)"', text)]
        except OSError:
            pass
    return out + [f / 'steamapps' / 'common' / 'Path of Exile 2' for f in out]


def find_log():
    """The newest Client.txt of the game, or None."""
    found = {f / 'logs' / 'Client.txt' for f in folders()}
    found = [f for f in found if f.is_file() and 'exile 2' in str(f).lower()]
    return max(found, key=lambda f: f.stat().st_mtime) if found else None


class Visit:
    def __init__(self, area, level, t):
        self.area, self.level, self.name, self.spent, self.since, self.deaths = area, level, called(area), 0, t, 0

    def time(self, now):
        return self.spent + (now - self.since if self.since else 0)


class Journal:
    """say(kind, text) gets every event: 'map', 'area', 'death' or 'level'."""

    def __init__(self, say):
        self.say, self.on_name = say, lambda name: None       # on_name: a character levelled up or died, of the player or of the party
        self.path, self.at, self.rest = None, None, b''
        self.key = None     # (area, seed) the player is in
        self.now, self.maps, self.done, self.deaths = None, {}, [], 0       # Visit; {(area, seed): Visit} of the map in progress; finished maps of today
        self.last = 0
        self.opened = 0     # when the game was started, but for a quick restart

    def open(self, path):
        self.path, self.at, self.rest = pathlib.Path(path), None, b''
        self.last = self.opened = 0
        self.key, self.now, self.maps, self.done, self.deaths = None, None, {}, [], 0

    def poll(self):
        """Reads what the game added. True when the file could be read."""
        if not self.path:
            return False
        try:
            size = self.path.stat().st_size
            quiet = self.at is None
            if quiet or size < self.at:
                self.at, self.rest = max(0, size - BACK), b''
            if size == self.at:
                return True
            with open(self.path, 'rb') as f:
                f.seek(self.at)
                data = self.rest + f.read(size - self.at)
            self.at = size
        except OSError:
            return False
        lines = data.split(b'\n')
        self.rest = lines.pop()
        today = time.strftime('%Y/%m/%d')
        for l in lines:
            if b'Generating' in l or b'Client' in l and b'] : ' in l or b'LOG FILE OPENING' in l:
                l = l.decode('utf-8', 'replace').strip()
                if not quiet or l.startswith(today):
                    self.line(l, quiet)
        return True

    def line(self, l, quiet=False):
        if 'LOG FILE OPENING' in l:     # the game was closed in between
            self.leave(self.last)
            m = re.match(r'\d{4}/\d\d/\d\d \d\d:\d\d:\d\d', l)
            t = time.mktime(time.strptime(m[0], '%Y/%m/%d %H:%M:%S')) if m else time.time()
            if t - self.last > 600:
                self.opened = t
            self.last, self.now, self.key = t, None, None      # not in the last area any more: at the login screen
            return
        m = LINE.match(l)
        if not m:
            return
        t = self.last = time.mktime(time.strptime(m[1], '%Y/%m/%d %H:%M:%S'))
        text = m[2]
        a = AREA.match(text)
        if a:
            self.enter(a[2], int(a[1]), a[3], t, quiet)
            return
        d = SLAIN.match(text)
        if d:
            self.on_name(d[1])
            self.deaths += 1
            if self.now:
                self.now.deaths += 1
            self.tell(quiet, 'death', f'{d[1]} ตาย' + (f' ใน {self.now.name}' if self.now else ''))
            return
        v = LEVEL.match(text)
        if v:
            self.on_name(v[1])
            self.tell(quiet, 'level', f'{v[1]} เลเวล {v[3]}')

    def tell(self, quiet, kind, text):
        if not quiet:
            self.say(kind, text)

    def leave(self, t):
        if self.now and self.now.since:
            self.now.spent += max(0, t - self.now.since)
            self.now.since = None

    def enter(self, area, level, seed, t, quiet):
        self.leave(t)
        self.key = area, seed
        if is_map(area):
            key = area, seed
            if key not in self.maps:
                self.finish(quiet)
                self.maps = {key: Visit(area, level, None)}
                self.tell(quiet, 'map', f'เข้า {called(area)} (เลเวล {level})')
            self.now = self.maps[key]
            self.now.since = t
        else:
            self.now = Visit(area, level, t)
            if not quiet and not safe(area):
                self.say('area', f'เข้า {self.now.name} (เลเวล {level})')

    def finish(self, quiet=False):
        for v in self.maps.values():
            if v.spent >= 20:       # shorter is a look inside, not a run
                self.done.append(v)
                self.tell(quiet, 'map', f'จบ {v.name} ใช้เวลา {clock(v.spent)}' + (f' ตาย {v.deaths}' if v.deaths else ''))

    @property
    def in_map(self):
        return bool(self.now) and not safe(self.now.area)

    def map_time(self, now):
        return sum(v.spent for v in self.done) + sum(v.time(now) for v in self.maps.values())

    def average(self):
        return sum(v.spent for v in self.done) / len(self.done) if self.done else 0


class Loot:
    """New items in the bag between two looks. A look counts when the next one is the same, so a misread moment does not."""

    def __init__(self):
        self.before, self.most, self.total, self.track = None, None, 0, deque(maxlen=600)       # track: (time, chaos in the bag)
        self.held, self.unsure, self.unread = Counter(), set(), set()       # stacks behind self.most; names not readable when it was set; names not readable now
        self.moved = False      # things may have gone to the stash unseen: fewer of them at the next look is not use
        self.worth, self.traded, self.skipped = {}, False, []   # chaos of one of each item seen; the Currency Exchange was used since the map; what the last look took for traded
        self.looked = None      # when the bag was taken in last
        self.sure = False       # the last two looks were the same: what is in the bag was taken in
        self.out, self.used = False, []     # looked at in town since the last map; what the last look found to be used up, like see()

    def start(self, now, stacks, unknown):
        self.most, self.held, self.unsure = Counter(now), Counter(stacks), set(unknown)

    where = {}      # {cell: (name, chaos, count)} of the items at the last look

    def see(self, details, counting, blocked=()):
        """details: Reader.details of the bag; counting: False in town, where items come from the stash. The first look in town still counts:
        it shows what the last map gave. blocked: cells that are neither free nor known: what was there is still there, under the box of
        another item, and must not look new when that is gone. [(name, count, chaos)] of what is new; self.used: the same for stacks that got smaller in a map."""
        now, worth, unknown, stacks = Counter(), {}, set(), Counter()
        seen = {tuple(box[:2]): (name, chaos, count) for name, chaos, count, box in details if box}
        hidden = {k: i for k, i in self.where.items() if k in blocked and k not in seen}
        self.where = {**seen, **hidden}
        details = [*details, *((*i, None) for i in hidden.values())]
        for name, chaos, count, _ in details:
            worth[name] = chaos
            stacks[name] += 1
            if count is None:
                unknown.add(name)
            else:
                now[name] += count
        for n in unknown:
            now.pop(n, None)
        look = now, stacks
        same, self.before, self.used, self.skipped = look == self.before, look, [], []
        self.worth.update(worth)
        self.sure = same
        if same:
            self.looked = time.time()
        if not same:
            return []
        self.unread = unknown
        value = sum(worth[n] * c for n, c in now.items())
        if not self.track or abs(self.track[-1][1] - value) > .01:
            self.track.append((time.time(), value))
        if self.most is None or not counting and self.out:
            self.start(now, stacks, unknown)
            self.out = not counting
            return []
        for n in [n for n in self.unsure if n in now]:      # how many there were before is not known: not new
            self.most[n], self.held[n] = now[n], stacks[n]
            self.unsure.discard(n)
        # compared with the most seen since the last town: a tooltip over an item must not make it new again
        new = [(n, c - self.most[n], worth[n]) for n, c in now.items() if c > self.most[n] and n not in self.unsure]
        if new and not counting:        # the first look in town: things that came for others of about the same worth were traded, not found
            paid = sum((c - now[n]) * self.worth.get(n, 0) for n, c in self.most.items() if c > now[n] and n not in unknown)
            if self.traded or paid >= .7 * sum(c * w for _, c, w in new):
                self.skipped, new = new, []
        if counting:        # as many stacks as before, but fewer items: used, and not hidden by a tooltip
            self.used = [(n, self.most[n] - c, worth[n]) for n, c in now.items() if c < self.most[n] and stacks[n] == self.held[n]]
        for n, *_ in new + self.used:
            self.most[n], self.held[n] = now[n], stacks[n]
        if self.moved:
            self.used, self.moved = [], False
            self.start(now, stacks, unknown)
        self.total += sum(c * w for _, c, w in new)
        self.out = not counting
        if self.out:
            self.start(now, stacks, unknown)
        return new


class Purse:
    """Gold got and spent in maps; what changes in town does not count, except what the first look there shows, as in Loot."""

    def __init__(self):
        self.before = self.last = None
        self.out = False

    def see(self, gold, counting):
        """The change since the last look, when this one is the same as the one before."""
        same, self.before = gold == self.before, gold
        if not same:
            return 0
        change = gold - self.last if self.last is not None and (counting or not self.out) else 0
        self.last, self.out = gold, not counting
        return change


class History:
    """Prices of the last day, one entry a download."""

    def __init__(self, league):
        self.file = prices.DIR / f'history-{league}.json'
        try:
            self.entries = json.loads(self.file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.entries = []

    def add(self, names, now=None):
        now = now or time.time()
        self.entries = [e for e in self.entries if now - e[0] < DAY + 1800] + [[now, {n: round(c, 3) for n, c in names.items() if c >= .5}]]
        try:
            prices.save(self.file, json.dumps(self.entries).encode())
        except OSError as e:
            print('price history not saved:', e)

    def moves(self, least=2, change=.05):
        """(hours back, [(name, chaos, change)] most first), for items worth `least` chaos."""
        if len(self.entries) < 2:
            return 0, []
        (t0, old), (t1, new) = self.entries[0], self.entries[-1]
        out = [(n, c, c / old[n] - 1) for n, c in new.items() if n in old and max(c, old[n]) >= least and abs(c / old[n] - 1) >= change]
        return (t1 - t0) / 3600, sorted(out, key=lambda m: -abs(m[2]))
