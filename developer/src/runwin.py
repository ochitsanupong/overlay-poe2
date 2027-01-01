"""Farming in the window: checks before the start, the map in progress, and the log of all maps with its sums and corrections. The numbers come from runs.py."""
import time
import tkinter as tk
from tkinter import filedialog
from tkinter import ttk

import export
import farm
import runs
import sharewin
import theme
import wealth
from journal import Purse, clock
from theme import ACCENT, BG, CARD, DIM, EDGE, FONT, GOLD, GREEN, RED, SOFT, TEXT

TILES = 16      # kinds of loot with a picture; the rest is one line
PAGE = 15       # maps on a page of the log
ACROSS = 4      # cards beside each other
DAYS = 5        # cards with the sums of a day
NOBODY = 'ของที่อ่านชื่อไม่ออก'
IDLE = 180      # s without a key in the game: from then on, and those too, the time does not count


class Rounds:
    def __init__(self, page):
        """page: farmwin.Page. board is set later, with the live numbers; log: the page with the log."""
        self.page, self.board, self.log, self.store = page, None, None, runs.Store()
        self.wait, self.live, self.drawn = None, None, None
        self.last, self.saved = time.monotonic(), 0
        self.purse, self.offers = Purse(), None
        self.playing, self.gone = lambda: False, None       # tells whether the game is open; since when it is not
        self.auto = page.settings().get('auto', True) is not False      # keeps a record without being told
        self.told = False
        self.away, self.asleep, self.loose = lambda: 0, False, [None, 0, 0]       # s since the player did something in the game; the clock stands; [map, s in it, s with the way home] since then
        self.editing = None     # {what: [entries]} while the costs of a map are being changed

    pip = staticmethod(lambda: None)        # opens the small window over the game
    text = property(lambda self: self.page.text_of)
    now = property(lambda self: self.store.now)

    def name(self, n):
        return self.page.thai.get(n, n) if n else NOBODY

    def money(self, v):
        return self.text(v) if abs(v) >= .005 else '0c'

    def signed(self, v):
        return ('+' if v >= 0 else '−') + self.money(abs(v))

    def title(self, d):
        return d['name'] + (f' · ชุด{d["set"]}' if d.get('set') else '')

    def average(self, farm):
        """(maps, profit a map) of what the player ran of a farm"""
        its = [r for r in self.store.past if r.d['farm'] == farm]
        n = sum(r.d['count'] for r in its)
        return n, sum(r.net for r in its) / n if n else 0

    # ---- before the start

    def starter(self, parent, c, cells=(), note=''):
        """One bar: what the things cost, and the button that starts the record of a farm. Who only buys things leaves that alone.
        cells: [(number, what it is, colour)]; note: a small line under them"""
        f = theme.card(parent, padx=18, pady=12)
        f.pack(fill='x', pady=(8, 0))
        busy = self.now if not self.by_itself else None
        top = tk.Frame(f, bg=CARD)
        top.pack(fill='x')
        for big, small, colour in cells:
            w = tk.Frame(top, bg=CARD)
            w.pack(side='left', padx=(0, 40))
            tk.Label(w, text=big, bg=CARD, fg=colour, font=(FONT, 20, 'bold')).pack(anchor='w')
            tk.Label(w, text=small, bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')
        self.go = theme.Button(top, text='จบอันเดิม แล้วเริ่มอันนี้' if busy else '▶  เริ่มฟาร์ม', command=lambda: self.change(c), size=15, pady=9, padx=30)
        self.go.pack(side='right')
        theme.help(top, 'กดเริ่มเมื่ออยากจดกำไรของฟาร์มนี้ แค่มาซื้อของไม่ต้องกด', side='right', padx=10)
        w = tk.Frame(f, bg=CARD)
        w.pack(fill='x', pady=(8, 0))
        self.wait = tk.Label(w, bg=CARD, font=(FONT, 11, 'bold'))
        self.wait.pack(side='right')
        self.at = tk.Label(w, bg=CARD, fg=DIM, font=(FONT, 11))
        self.at.pack(side='right', padx=(0, 10))
        tk.Label(w, text=f'กำลังฟาร์ม {self.title(busy)} อยู่ · อันเดิมถูกบันทึกในประวัติให้' if busy else note, bg=CARD, fg=GOLD if busy else DIM, font=(FONT, 11)).pack(side='left')
        self.look()

    def look(self):
        if self.wait and self.wait.winfo_exists():
            put(self.wait, *self.ready())
            put(self.at, self.when())

    def ready(self):
        """(whether the bag was taken in and a map can be entered, colour)"""
        j, l = self.board.journal, self.board.loot
        if not j.now:
            return 'ยังไม่เห็นโซนในเกม: เข้าเกมก่อน ถ้ายังไม่ขึ้นให้กด "เลือก log" ที่การ์ดแมพ', GOLD
        if j.in_map:
            return 'อยู่ในแมพ   →   กด i ก่อนออกจากแมพ', GOLD
        if l.out and l.most is not None:
            return '✓ บันทึกกระเป๋าแล้ว   →   พร้อมเข้าแมพ', GREEN
        return 'กด i 1 ครั้ง ให้บันทึกกระเป๋าก่อนเข้าแมพ', GOLD

    def when(self):
        """When the bag was taken in last, for a small line"""
        t = self.board.loot.looked
        return time.strftime('บันทึกล่าสุด %H:%M:%S', time.localtime(t)) if t else ''

    def stamp(self):
        """The same in short for the open bag in the game, or None while nothing is recorded."""
        j, l = self.board.journal, self.board.loot
        if not self.store.going or not j.now:
            return None
        if not l.sure or not j.in_map and not l.out:
            return 'กำลังบันทึก…', GOLD
        return ('✓ บันทึกแล้ว ออกแมพได้' if j.in_map else '✓ บันทึกแล้ว เข้าแมพได้'), GREEN

    # ---- without being told

    by_itself = property(lambda self: bool(self.now) and self.now['farm'] == farm.AUTO.key)

    def watch(self, t):
        """Begins a record when the game is open and no farm goes on, and ends it when the game is closed."""
        there, n = self.playing(), self.now
        self.gone = None if there else self.gone or t
        if self.by_itself:
            if not self.auto or not there and t - self.gone > 120 or self.board.journal.opened > n['start'] + 60:
                self.over()
            elif not n['going'] and not n.get('held'):       # the program was opened again in between
                n['going'] = True
        elif not n and self.auto and there:
            cost = self.page.settings().get('auto_cost')
            self.store.begin(farm.AUTO.key, farm.AUTO.name, '', [['ทุนต่อแมพ', 1, cost]] if cost else [], self.page.rates()['divine'])

    def over(self):
        """The end of what was recorded without being told."""
        got = self.store.session()
        all = runs.total(got)
        self.editing = None
        self.store.end()
        if all.d['count']:
            self.board.say('rich' if all.net >= 0 else 'death', f'{farm.AUTO.name} {all.d["count"]} แมพ กำไร {self.signed(all.net)}')
        self.board.round(None)
        if self.page.reading and self.page.counting == 'run':
            self.page.read(None)

    def set_auto(self, on):
        self.auto = on
        self.page.save_settings(auto=on)
        self.watch(time.monotonic())
        self.page.strip()

    def set_cost(self, text):
        """Chaos a map while nothing else is known; also for the map in progress and those to come."""
        v = number(text or '0')
        if v is None or v < 0:
            return
        self.page.save_settings(auto_cost=v)
        if self.by_itself:
            self.now['cost'] = [['ทุนต่อแมพ', 1, v]] if v else []
            if self.store.live:
                self.store.live.d['cost'] = [list(c) for c in self.now['cost']]
            self.store.save()

    def free(self):
        """Maps of today that were recorded by themselves and have no cost"""
        return [r for r in self.store.all() if r.d['farm'] == farm.AUTO.key and not r.d['cost'] and date(r) == time.strftime('%Y-%m-%d')]

    def charge(self):
        """The cost a map for those of today that have none"""
        v = self.page.settings().get('auto_cost')
        for r in self.free() if v else ():
            r.d['cost'] = [['ทุนต่อแมพ', 1, v]]
        self.store.save(True)
        self.page.show()

    def news(self):
        """(text, colour) of what the record does now"""
        if not self.auto:
            return 'ปิดอยู่ จะนับเฉพาะตอนกดเริ่มฟาร์ม', DIM
        if not self.playing():
            return 'รอเปิดเกม', DIM
        if self.by_itself and not self.now['going']:
            return 'พักอยู่ กด "ต่อ" ทางขวาเพื่อนับต่อ', GOLD
        since, recs = self.play()
        t, own = runs.total(recs), self.now and not self.by_itself
        text = f'{since} · {t.d["count"]} แมพ · กำไร {self.signed(t.net)}' if recs else f'{since} ยังไม่มีแมพ เข้าแมพแล้วจะนับเอง'
        return text + (f' · ตอนนี้ลงที่ {self.title(self.now)}' if own else ''), GREEN if t.net >= 0 else RED

    def play(self):
        """('since when', all maps since the game was opened, whatever farm they belong to)"""
        day = time.mktime(time.strptime(time.strftime('%Y-%m-%d'), '%Y-%m-%d'))
        opened = self.board.journal.opened if self.board else 0
        at = max(day, opened)
        return f'ตั้งแต่เปิดเกม {time.strftime("%H:%M", time.localtime(opened))}' if opened >= day else 'วันนี้', [r for r in self.store.all() if r.d['start'] >= at]

    def show_play(self):
        since, recs = self.play()
        if recs:
            self.log.every = True
            self.log.show_group(recs, f'{farm.AUTO.name} · {since} (ทุกแมพ)')

    def start(self, c):
        if self.by_itself:
            self.over()
        self.store.begin(c.key, *self.bill(c), self.page.rates()['divine'])
        self.last = time.monotonic()
        self.board.say('note', f'เริ่มฟาร์ม {self.title(self.now)}')
        self.changed()
        self.open()

    def bill(self, c):
        """(name, set, what a map costs thing by thing) of a farm as it is set up now"""
        p = self.page
        cost = [[b.item, b.plan(1, p.put(c, b), p.lasts(b))[1], p.price(b)] for b in p.things(c)]
        return farm.named(c.key, p.kind(c)), p.level(c), [x for x in cost if x[1]]

    def reprice(self, c):
        """Something else was bought, or for another price: from the next map on. Maps that began keep their cost."""
        n = self.now
        if n and n['farm'] == c.key:
            n['name'], n['set'], n['cost'] = self.bill(c)
            self.store.save()
            self.board.say('note', f'ต้นทุนแมพถัดไป {self.each()}')

    def each(self):
        """What the next map costs, in words"""
        its = self.now['cost']
        return self.money(sum(n * p for _, n, p in its if p is not None)) + ('+' if any(p is None for *_, p in its) else '')

    # ---- while it goes

    def pause(self):
        n = self.now
        n['going'] = not n['going']
        n['held'] = not n['going']
        self.last = time.monotonic()
        if n['going'] and not self.board.journal.in_map:
            self.board.loot.out = self.purse.out = self.board.loot.moved = True      # what came into the bag meanwhile is not of this farm
        self.store.save()
        self.board.say('note', f'ฟาร์ม {n["name"]} ต่อ' if n['going'] else f'พักฟาร์ม {n["name"]}: ของที่ได้ระหว่างนี้จะไม่นับ')
        self.refresh()

    def change(self, c):
        """Starts a farm; the one that goes on is ended first."""
        if self.now and not self.by_itself:
            self.finish(True)
        self.start(c)

    @property
    def current(self):
        """The map in progress when it belongs to this farm. One that began before a change of the farm stays with the old one."""
        r = self.store.live
        return r if r and self.now and r.d['s'] == self.now['start'] else None

    def finish(self, stay=False):
        """stay: on the page that is open, without the summary"""
        got = self.store.session()
        name, all = self.title(self.now), runs.total(got)
        self.editing = None
        self.store.end()
        self.board.say('rich' if all.net >= 0 else 'death', f'จบฟาร์ม {name} {all.d["count"]} แมพ กำไร {self.signed(all.net)}')
        self.board.round(None)
        self.changed()
        if stay:
            return self.page.read(*(None,) if self.page.counting == 'run' else (self.page.reading, self.page.counting))
        self.page.read(None)
        self.log.every = False
        self.log.show_group([r for r in got if r in self.store.past], 'สรุป: ' + name)

    def open(self):
        """Shows the map in progress."""
        self.page.read(farm.CONTENT.get(self.now['farm'], farm.AUTO) if self.now else None, 'run' if self.now else True)
        if self.page.on_open:
            self.page.on_open()

    def got(self, name, count, chaos):
        """New in the bag. Gives back how many of them are new income: a deferred item counted already."""
        r = self.store.live
        if not self.store.going or not r:
            return count
        left = self.store.fetch(name, count)
        if left < count:
            self.board.say('note', f'ดึงของที่ผ่อนไว้: {self.name(name)} (นับเป็นกำไรของแมพที่ผ่อน)')
        if left:
            r.add('loot', name, left, chaos)
        return left

    def lost(self, name, count, chaos):
        if self.store.going and self.store.live:
            self.store.live.add('used', name, count, chaos)

    def gold(self, amount):
        """From the overlay, at every look at the bag."""
        change = self.purse.see(amount, self.board.journal.in_map)
        if change and self.store.going and self.store.live:
            self.store.live.d['gold'] += change
            self.board.say('loot', f'ทอง {change:+,}')

    def ritual(self, offers, final=frozenset()):
        """From the overlay, at every look at the open Favours window."""
        same, self.offers = offers == self.offers, offers
        if not same or not self.board.journal.in_map:
            return
        prices = self.page.prices()
        for x in self.store.ritual([(names, count, k in final) for names, count, mark, k in offers if mark], lambda n: prices.get(n, 0)):
            self.board.say('rich', f'ผ่อนไว้: {self.name(x["name"])}' + (f' ({self.money(x["chaos"])})' if x['chaos'] else ' ใส่ราคาเองได้ที่ "แก้ไข"'))
        for x in sorted(self.store.back, key=self.worth):
            last = x.get('final')
            self.board.say('death' if last else 'rich', ('‼ โอกาสสุดท้าย ซื้อหรือผ่อนต่อก่อนออกแมพ: ' if last else 'ของผ่อนกลับมาแล้ว: ') + f'{self.name(x["name"])} ({self.money(self.worth(x))})')
        if any(x.get('final') for x in self.store.back) and self.page.settings().get('sound', True):
            self.alarm()

    alarm = staticmethod(lambda: None)      # a sound
    changed = staticmethod(lambda: None)    # another farm goes on, or none

    def worth(self, x):
        """A deferred item at the price of now."""
        p = self.page.prices().get(x['name'])
        return p * x['count'] if p else x['chaos']

    def owed(self):
        """[(Rec, deferral, chaos)] that still wait: those that come for the last time, then the dearest"""
        its = [(r, x, self.worth(x)) for r, x in self.store.waiting()]
        return sorted(its, key=lambda i: (not i[1].get('final'), -i[2]))

    def tick(self):
        """Every second, from the board."""
        t = time.monotonic()
        dt, self.last = t - self.last, t
        self.look()
        self.watch(t)
        self.page.strip()
        self.changed()
        if not self.now:
            return
        j = self.board.journal
        if j.in_map:
            self.purse.out = False
        dt = self.awake(dt, j)
        before = self.store.live
        had = (before.d['time'], before.d['active']) if before else (0, 0)
        if self.store.tick(j.key, j.now.name if j.now else '', j.in_map, dt):
            if before and before in self.store.past:
                self.board.say('rich' if before.net >= 0 else 'death', f'บันทึกแล้ว: {before.d["map"]} กำไร {self.signed(before.net)}')
            self.editing, self.handled = None, frozenset()
        live = self.store.live
        if live and live is before:
            if self.loose[0] is not live:
                self.loose = [live, 0, 0]
            self.loose[1] += live.d['time'] - had[0]
            self.loose[2] += live.d['active'] - had[1]
        if t - self.saved > 10:
            self.saved = t
            self.store.save()
        self.refresh()

    def awake(self, dt, j):
        """The seconds that count. After IDLE without a key in the game the clock stands, and that time is taken back."""
        away = self.away()
        if away < IDLE:
            if self.asleep:
                self.asleep = False
                if self.told:
                    self.board.say('note', 'กลับมาเล่นแล้ว นับเวลาต่อ')
            if away < 5:
                self.loose = [None, 0, 0]
            return dt
        back = dt
        if not self.asleep:
            self.asleep = True
            r, inside, all = self.loose
            if r and r is self.store.live:
                r.d['time'], r.d['active'] = max(0, r.d['time'] - inside), max(0, r.d['active'] - all)
            self.loose, back = [None, 0, 0], away
            self.told = self.store.going and j.in_map       # at home nobody asks
            if self.told:
                self.board.say('note', f'หยุดนับเวลา: ไม่ได้เล่นเกิน {IDLE // 60} นาที')
        if j.in_map and j.now.since:        # the clock of the map too
            j.now.since = min(time.time(), j.now.since + back)
        return 0

    def refresh(self):
        """New numbers on the page and the board; the page is built again only when there is something new on it."""
        if not self.now:
            return
        self.board.round(self.now)
        if self.live and self.live['do'].winfo_exists() and self.page.counting == 'run' and not self.editing and not self.page.shop:
            if self.drawn != self.shape() and not self.typing():
                self.page.show()
            else:
                self.numbers()

    def shape(self):
        r = self.store.live
        d = r.d if r else None
        return self.now['going'], len(self.store.past), tuple(sorted(self.unread())), d and (d['id'], len(d['extra']), len(d['defer']), sum(c for c, _ in d['loot'].values()), sum(c for c, _ in d['used'].values()))

    def advice(self):
        """(what the player should do now, colour)"""
        j, l = self.board.journal, self.board.loot
        if not self.now['going']:
            return '❚❚ พักอยู่ ไม่นับของและเวลา   กด "ฟาร์มต่อ" เมื่อพร้อม', DIM
        if self.store.live and not j.in_map and not l.out:
            return 'กลับมาแล้ว   →   กด i ก่อนย้ายของเข้า Stash', GOLD
        return self.ready()

    # ---- the page of the map in progress

    def numbers(self):
        w, r = self.live, self.current
        w['do'].set(*self.advice(), self.when())
        if r:
            self.fill(w, r)
        s = runs.total(self.store.session())
        n = s.d['count']
        hours = s.d['active'] / 3600
        put(w['sum'], f'ฟาร์มนี้รวม {n} แมพ   กำไร {self.signed(s.net)}   เฉลี่ย {self.signed(s.net / max(1, n))}/แมพ   ทอง {gold(s.d["gold"])}' + (f'   {self.signed(s.net / hours)}/ชม.' if hours > 1 / 12 else ''))

    def fill(self, w, r):
        """The big numbers of a map, or of many."""
        d = r.d
        put(w['gain'], self.money(r.gain))
        put(w['cost'], self.money(r.cost) + ('+' if r.missing else ''))
        put(w['net'], self.signed(r.net), GREEN if r.net >= 0 else RED)
        put(w['gold'], gold(d['gold']))
        put(w['time'], clock(d['time']))

    def draw(self, _):
        """On the place of the rows of the farm page."""
        rows, n, r = self.page.rows, self.now, self.current
        if not n:
            return
        self.drawn = self.shape()
        bar = tk.Frame(rows, bg=BG)
        bar.pack(fill='x', pady=(0, 6))
        theme.Button(bar, text='← กลับ', command=lambda: self.page.read(None), size=12, pady=5, bg=SOFT, fg=TEXT).pack(side='left')
        tk.Label(bar, text=self.title(n), bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left', padx=12)
        if r:
            tk.Label(bar, text=f'แมพที่ {len(self.store.session())}: {r.d["map"]}', bg=BG, fg=TEXT, font=(FONT, 13)).pack(side='left')
        if not self.by_itself:
            theme.Button(bar, text='■  จบฟาร์ม', command=self.finish, size=12, pady=5, bg='#c23a4e').pack(side='right')
        theme.Button(bar, text='❚❚  พักฟาร์ม' if n['going'] else '▶  ฟาร์มต่อ', command=self.pause, size=12, pady=5).pack(side='right', padx=6)
        theme.Button(bar, text='▫ จอเล็ก (PiP)', command=lambda: self.pip(), size=12, pady=5, bg=SOFT, fg=TEXT).pack(side='right')
        c = farm.CONTENT.get(n['farm'])
        if c and self.page.things(c):
            theme.Button(bar, text='ซื้อของ', command=self.page.open_shop, size=12, pady=5, padx=16).pack(side='right', padx=6)
        self.live = {'do': theme.Banner(rows, 16, 10), 'sum': tk.Label(rows, bg=BG, fg=TEXT, font=(FONT, 12, 'bold'), anchor='w')}
        self.live['do'].pack(fill='x', pady=(0, 8))
        if r:
            self.live.update(self.record(rows, r, self.page.show))
        else:
            tk.Label(rows, text='เข้าแมพแล้วจะเริ่มนับเอง เปลี่ยนแมพก็ขึ้นรายการใหม่ให้เอง' + (f' · ต้นทุนแมพถัดไป {self.each()}' if n['cost'] else ''), bg=BG, fg=DIM, font=(FONT, 13)).pack(anchor='w', pady=12)
        self.live['sum'].pack(fill='x', pady=(8, 0))
        self.numbers()

    # ---- one map, or the sum of many: also used by the log

    def record(self, parent, r, again, many=False):
        """Numbers, loot, deferred items and costs. again: draws the page once more. Gives back the labels with the big numbers."""
        d, w = r.d, {}
        top = theme.card(parent, padx=14, pady=8)
        top.pack(fill='x', pady=(0, 8))
        for i, (key, small) in enumerate((('gain', 'ของที่ได้'), ('cost', 'ต้นทุน'), ('net', 'กำไร / ขาดทุน'), ('gold', 'ทองในเกม'), ('time', 'เวลาในแมพ'))):
            top.columnconfigure(i, weight=1, uniform='r')
            w[key] = tk.Label(top, bg=CARD, fg=TEXT, font=(FONT, 22, 'bold'))
            w[key].grid(row=0, column=i)
            tk.Label(top, text=small, bg=CARD, fg=DIM, font=(FONT, 11)).grid(row=1, column=i)
        self.fill(w, r)
        body = tk.Frame(parent, bg=BG)
        body.pack(fill='x')
        body.columnconfigure((0, 1), weight=1, uniform='b')
        self.loot(body, r, again, many)
        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, sticky='new')
        self.costs(right, r, again, many)
        self.waits(right, d['defer'], again)
        return w

    def loot(self, body, r, again, many):
        f = theme.card(body, padx=14, pady=8)
        f.grid(row=0, column=0, sticky='nsew', padx=(0, 8))
        loot, edit = sorted(r.d['loot'].items(), key=lambda x: -x[1][1]), self.editing and self.editing['rec'] is r
        if edit:
            self.editing['loot'] = []
        tk.Label(f, text=f'ของที่ได้ {len(loot)} ชนิด' if loot else 'ของที่ได้', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).grid(row=0, column=0, columnspan=2, sticky='w')
        f.columnconfigure((0, 1), weight=1, uniform='l')
        if not loot:
            tk.Label(f, text='ยังไม่มี · ของจะขึ้นเมื่อกด i หลังเก็บของ', bg=CARD, fg=DIM, font=(FONT, 12)).grid(row=1, column=0, columnspan=2, sticky='w', pady=8)
        for i, (n, (count, value)) in enumerate(loot if edit else loot[:TILES]):
            t = tk.Frame(f, bg=CARD)
            t.grid(row=1 + i // 2, column=i % 2, sticky='ew', pady=2, padx=(0, 14 if i % 2 == 0 else 0))
            self.page.picture(t, n, 42).pack(side='left', padx=(0, 6))
            tk.Label(t, text=self.text(value), bg=CARD, fg=GOLD, font=(FONT, 13, 'bold')).pack(side='right')
            w = tk.Frame(t, bg=CARD)
            w.pack(side='left')
            tk.Label(w, text=cut(self.name(n), 17), bg=CARD, fg=TEXT, font=(FONT, 12)).pack(anchor='w')
            if edit:
                q = tk.Frame(w, bg=CARD)
                q.pack(anchor='w')
                e = entry(q, f'{count:g}', 5)
                e.pack(side='left')
                tk.Label(q, text='ชิ้น', bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='left', padx=4)
                self.editing['loot'].append((n, e))
                continue
            tk.Label(w, text=f'×{count:g} · ชิ้นละ {self.text(value / count)}', bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')
        if len(loot) > TILES and not edit:
            tk.Label(f, text=f'อีก {len(loot) - TILES} ชนิด รวม {self.text(sum(v for _, (_, v) in loot[TILES:]))}', bg=CARD, fg=DIM, font=(FONT, 11)).grid(row=99, column=0, columnspan=2, sticky='w')

        if not many and not edit:
            self.additional(f, r, again)

    def additional(self, f, r, again):
        """Boxes for loot that the program could not read, or has no price for."""
        w = tk.Frame(f, bg=CARD)
        w.grid(row=100, column=0, columnspan=2, sticky='ew', pady=(10, 0))
        row = tk.Frame(w, bg=CARD)
        row.pack(fill='x')
        tk.Label(row, text='เพิ่มเอง (additional)', bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold')).pack(side='left', padx=(0, 8))
        theme.help(row, 'พิมพ์ชื่อแล้วกด ▾ เลือก หรือตั้งชื่อเองก็ได้\nเว้นราคาว่าง = ใช้ราคากลาง')
        row = tk.Frame(w, bg=CARD)
        row.pack(fill='x', pady=(2, 0))
        prices = self.page.prices()
        known = {}      # what can be typed: {name in small letters: English name}
        for n in prices:
            known[n.lower()] = n
            known.setdefault(self.name(n).lower(), n)
        a = theme.Combobox(row, width=24, font=(FONT, 11), values=[])
        a.pack(side='left')
        for text, width in (('จำนวน', 5), ('ชิ้นละ', 7)):
            tk.Label(row, text=text, bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='left', padx=(8, 4))
            e = entry(row, '1' if width == 5 else '', width)
            e.pack(side='left')
            if width == 5:
                q = e
        u = units(row, 'c')
        said = tk.Label(w, bg=CARD, fg=DIM, font=(FONT, 10), anchor='w')
        said.pack(anchor='w')
        self.draft = a, e       # while something is typed here the page is not drawn again

        def find(_=None):
            t = a.get().strip().lower()
            a['values'] = [self.name(n) for n in dict.fromkeys(n for k, n in known.items() if t in k)][:25] if t else []

        def add(_=None):
            text = a.get().strip()
            name, n = known.get(text.lower(), text), number(q.get())
            chaos = number(e.get()) if e.get().strip() else None
            if not text:
                put(said, 'ใส่ชื่อก่อน', RED)
            elif n is None or n <= 0:
                put(said, 'จำนวนต้องเป็นตัวเลขมากกว่า 0', RED)
            elif e.get().strip() and (chaos is None or chaos < 0):
                put(said, 'อ่านราคาไม่ได้', RED)
            elif chaos is None and name not in prices:
                put(said, 'ไม่มีราคากลางของชื่อนี้ ใส่ราคาชิ้นละเท่าไรด้วย', RED)
            else:
                self.draft = None
                self.put_in(r, name, n, prices[name] if chaos is None else chaos * self.unit(u.get()))
                again()
        theme.Button(row, text='+ เพิ่ม', command=add, size=11, pady=3, padx=9).pack(side='left', padx=6)
        a.configure(postcommand=find)
        for x in (a, q, e):
            x.bind('<Return>', add)
        unread = sorted(self.unread()) if r is self.store.live else []
        if unread:      # one click fills in the name
            row = tk.Frame(w, bg=CARD)
            row.pack(fill='x', pady=(4, 0))
            tk.Label(row, text='อ่านไม่ออก:', bg=CARD, fg=RED, font=(FONT, 11)).pack(side='left', padx=(0, 4))
            for n in unread[:4]:
                theme.Button(row, text=cut(self.name(n), 18), command=lambda n=n: (a.set(self.name(n)), q.focus_set(), q.select_range(0, 'end')), size=10, pady=2, padx=7, bg=SOFT, fg=TEXT, bold=False).pack(side='left', padx=2)

    def put_in(self, r, name, count, chaos):
        """Loot by hand. chaos: of one"""
        r.add('loot', name, count, chaos)
        if r is self.store.live and name in self.board.loot.unread:
            self.handled |= {name}
            self.board.loot.unsure.add(name)        # it counts already: not once more when the number can be read later
        self.store.save(True)

    draft = None
    handled = frozenset()       # not readable in this map, but put in by hand

    def unread(self):
        return self.board.loot.unread - self.handled

    def typing(self):
        return bool(self.draft and self.draft[0].winfo_exists() and any(x.get().strip() for x in self.draft))

    def costs(self, right, r, again, many):
        """What the map cost, thing by thing; with boxes while it is being changed."""
        d, edit = r.d, self.editing and self.editing['rec'] is r
        f = theme.card(right, padx=14, pady=8)
        f.pack(fill='x', pady=(0, 8))
        top = tk.Frame(f, bg=CARD)
        top.pack(fill='x', pady=(0, 4))
        tk.Label(top, text='ต้นทุนเฉลี่ยต่อแมพ' if many else 'ต้นทุนของแมพนี้', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(side='left')
        if edit:
            return self.edit(f, r, again)
        if not many:
            theme.Button(top, text='แก้ไข', command=lambda: self.begin_edit(r, again), size=11, pady=3, padx=10, bg=SOFT, fg=TEXT).pack(side='right')
        for item, n, p in d['cost']:
            if n:
                self.line(f, self.name(item), f'{n:.3g} × {self.money(p)}' if p is not None else f'{n:.3g} ชิ้น', self.money(n * p) if p is not None else 'ไม่มีราคา', item, TEXT if p is not None else RED)
        share = max(1, d['count']) if many else 1
        for n, (count, value) in sorted(r.spent.items(), key=lambda x: -x[1][1])[:6]:
            self.line(f, 'ใช้ในแมพ: ' + self.name(n), f'×{count / share:.3g}', self.money(value / share), n)
        extra = d['extra'] if not many else [[f'เติมเอง {len(d["extra"])} รายการ', sum(v for _, v in d['extra']) / share]] * bool(d['extra'])
        for text, v in extra:
            self.line(f, text, 'รายได้' if v >= 0 else 'จ่ายเพิ่ม', self.signed(v), None, GREEN if v >= 0 else RED)
        if not d['cost'] and not r.spent and not extra:
            tk.Label(f, text='ไม่มีต้นทุนที่บันทึกไว้', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
        if many:
            return
        row = tk.Frame(f, bg=CARD)
        row.pack(fill='x', pady=(6, 0))
        tk.Label(row, text='จ่ายเพิ่ม', bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='left', padx=(0, 4))
        a, b = entry(row, 'ค่าอื่นๆ', 14), entry(row, '', 6)
        a.pack(side='left')
        b.pack(side='left', padx=4)
        u = units(row, 'c')
        add = lambda _=None: self.extra(r, a.get(), f'-{b.get().strip().lstrip("-")}', u.get(), again)
        theme.Button(row, text='+ เพิ่ม', command=add, size=11, pady=3, padx=8).pack(side='left', padx=4)
        b.bind('<Return>', add)

    def line(self, parent, name, how, value, picture=None, colour=TEXT):
        r = tk.Frame(parent, bg=CARD)
        r.pack(fill='x', pady=1)
        if picture is not None:
            self.page.picture(r, picture, 28).pack(side='left', padx=(0, 6))
        tk.Label(r, text=value, bg=CARD, fg=colour, font=(FONT, 12, 'bold'), width=9, anchor='e').pack(side='right')
        tk.Label(r, text=how, bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='right')
        tk.Label(r, text=cut(name, 30), bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='left')

    def waits(self, right, items, again):
        """Deferred items with what became of them."""
        if not items:
            return
        f = theme.card(right, padx=14, pady=8)
        f.pack(fill='x')
        tk.Label(f, text='ผ่อนไว้ใน Ritual (นับเป็นกำไรเมื่อได้ของแล้ว)', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(anchor='w')
        for x in items[:8]:
            r = tk.Frame(f, bg=CARD)
            r.pack(fill='x', pady=1)
            if x['name']:
                self.page.picture(r, x['name'], 28).pack(side='left', padx=(0, 6))
            lost = x['state'] == 'lost'
            tk.Label(r, text=cut(self.name(x['name']), 24) + (' (ไม่แน่ใจชนิด)' if len(x['names']) > 1 else ''), bg=CARD, fg=DIM if lost else TEXT, font=(FONT, 12)).pack(side='left')
            for state, text in (('lost', 'ไม่ได้ของ'), ('got', 'ได้แล้ว'), ('wait', 'รอดึง')):
                on = x['state'] == state
                theme.Button(r, text=text, command=lambda x=x, state=state: self.settle(x, state, again), size=10, pady=2, padx=7, bold=on, bg=theme.ON if on else SOFT, fg=TEXT if on else DIM).pack(side='right', padx=1)
            tk.Label(r, text='ไม่มีราคา' if not x['chaos'] else self.money(x['chaos']), bg=CARD, fg=DIM if lost else GOLD if x['chaos'] else RED, font=(FONT, 12, 'bold')).pack(side='right', padx=8)
        if len(items) > 8:
            tk.Label(f, text=f'อีก {len(items) - 8} ชิ้น', bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')

    def settle(self, x, state, again):
        x['state'] = state
        self.store.save(True)
        again()

    def extra(self, r, text, amount, unit, again):
        v = number(amount)
        if not v:
            return
        r.d['extra'].append([text.strip() or 'อื่นๆ', v * self.unit(unit)])
        self.store.save(True)
        again()

    def unit(self, u):
        return 1 if u == 'c' else self.page.rates()[farm.UNITS[u]]

    # ---- corrections

    def begin_edit(self, r, again):
        self.editing = {'rec': r}
        again()

    def edit(self, f, r, again):
        """Boxes for everything that was paid or put in by hand; nothing changes before "save"."""
        d, rates = r.d, self.page.rates()
        boxes = self.editing
        boxes.update(cost=[], extra=[], defer=[])
        head = tk.Frame(f, bg=CARD)
        head.pack(fill='x')
        for text, side in (('ของ', 'left'), ('ราคาต่อชิ้น', 'right'), ('ใช้กี่ชิ้น    ', 'right')):
            tk.Label(head, text=text, bg=CARD, fg=DIM, font=(FONT, 11)).pack(side=side, padx=(0, 26 if side == 'right' else 0))

        def row(name, n, chaos, own=False):
            w = tk.Frame(f, bg=CARD)
            w.pack(fill='x', pady=2)
            if own:
                a = entry(w, name, 20)
                a.pack(side='left')
            else:
                a = None
                tk.Label(w, text=cut(self.name(name) if n is not None else name, 28), bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='left')
            sign = -1 if chaos is not None and chaos < 0 else 1
            value, unit = farm.split(None if chaos is None else abs(chaos), rates)
            u = units(w, unit, 'right')
            p = entry(w, ('-' if sign < 0 else '') + value, 7)
            p.pack(side='right', padx=4)
            q = None
            if n is not None:
                q = entry(w, f'{n:.4g}', 6)
                q.pack(side='right', padx=4)
            return a, q, p, u
        for item, n, p in d['cost']:
            boxes['cost'].append((item, *row(item, n, p)[1:]))
        boxes['new'] = row('', 0, None, True)
        for text, v in d['extra']:
            boxes['extra'].append((text, *row(text, None, v)[2:]))
        for x in d['defer']:
            boxes['defer'].append((x, *row('ผ่อน: ' + self.name(x['name']), None, x['chaos'] or None)[2:]))
        same = [o for o in self.store.all() if o.d['s'] == d['s']]
        boxes['all'] = tk.BooleanVar(value=False)
        if len(same) > 1:
            theme.check(f, f'ใช้ต้นทุนนี้กับทั้ง {len(same)} แมพของฟาร์มรอบเดียวกัน', boxes['all'], lambda: None, size=12).pack(anchor='w', pady=(4, 0))
        w = tk.Frame(f, bg=CARD)
        w.pack(fill='x', pady=(6, 0))
        theme.Button(w, text='บันทึก', command=lambda: self.keep(r, same, again), size=12, pady=5, padx=20).pack(side='left')
        theme.Button(w, text='ยกเลิก', command=lambda: (setattr(self, 'editing', None), again()), size=12, pady=5, bg=SOFT, fg=TEXT).pack(side='left', padx=6)
        theme.help(w, 'บรรทัดว่าง = เพิ่มของใหม่\n0 ชิ้น = เอาออก\nแก้จำนวนของที่ได้ทางซ้ายได้')
        self.note = tk.Label(w, bg=CARD, fg=DIM, font=(FONT, 10))
        self.note.pack(side='left', padx=6)

    def keep(self, r, same, again):
        """Takes over what is in the boxes, or says which one cannot be read and changes nothing."""
        b, cost, bad = self.editing, [], []

        def read(box, name, empty=None):
            if not box.get().strip():
                return empty
            v = number(box.get())
            if v is None:
                bad.append(name)
            return v
        rows = [(item, q, p, u) for item, q, p, u in b['cost']]
        a, q, p, u = b['new']
        if a.get().strip():
            rows.append((a.get().strip(), q, p, u))
        for item, q, p, u in rows:
            n, chaos = read(q, item, 0), read(p, item)
            if n is not None and n < 0 or chaos is not None and chaos < 0:
                bad.append(item)
            cost.append([item, n, None if chaos is None else chaos * self.unit(u.get())])
        extra = [[text, (read(p, text, 0) or 0) * self.unit(u.get())] for text, p, u in b['extra']]
        defer = [(x, (read(p, self.name(x['name']), 0) or 0) * self.unit(u.get())) for x, p, u in b['defer']]
        loot = {n: read(e, n, 0) for n, e in b['loot']}
        bad += [n for n, c in loot.items() if c is not None and c < 0]
        if bad:
            put(self.note, 'อ่านตัวเลขไม่ได้: ' + cut(self.name(bad[0]), 30), RED)
            return
        cost = [c for c in cost if c[1]]
        for o in same if b['all'].get() else [r]:
            o.d['cost'] = [list(c) for c in cost]
        if b['all'].get() and self.now and self.now['start'] == r.d['s']:
            self.now['cost'] = [list(c) for c in cost]      # also for the maps to come
        r.d['extra'] = [e for e in extra if e[1]]
        for x, chaos in defer:
            x['chaos'] = chaos
        for n, c in loot.items():
            count, value = r.d['loot'][n]
            if not c:
                del r.d['loot'][n]
            elif c != count:
                r.d['loot'][n] = [c, value / count * c]
        self.editing = None
        self.store.save(True)
        again()


class Export(tk.Frame):
    """The sheet over the log that puts everything it knows in the clipboard or a file, for an AI"""

    def __init__(self, log):
        root = log.stage.winfo_toplevel()
        self.log, self.shade, self.span, self.made = log, theme.shade(root), 'ทั้งหมด', ''
        super().__init__(root, bg=CARD, padx=26, pady=20, highlightthickness=1, highlightbackground=theme.EDGE, highlightcolor=theme.EDGE)
        top = tk.Frame(self, bg=CARD)
        top.pack(fill='x')
        w = tk.Frame(top, bg=CARD)
        w.pack(side='left')
        tk.Label(w, text='Export ให้ AI วิเคราะห์', bg=CARD, fg=TEXT, font=(FONT, 17, 'bold')).pack(anchor='w')
        tk.Label(w, text='กดคัดลอก แล้ววางในแชต AI ได้เลย มีคำถามให้แล้ว แก้เพิ่มได้', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
        theme.Button(top, text='✕', command=self.close, size=12, pady=4, padx=11, bg=SOFT, fg=TEXT).pack(side='right', anchor='n', padx=(30, 0))
        self.row = tk.Frame(self, bg=CARD)
        self.row.pack(fill='x', pady=(16, 8))
        self.every = tk.BooleanVar(self, value=True)
        theme.check(self, 'รวมรายละเอียดทุกแมพ (วิเคราะห์ได้ลึกสุด แต่ยาว)', self.every, self.make, size=12).pack(anchor='w')
        tk.Label(self, text='มีอะไรบ้าง: กำไร ต้นทุน เวลา และทอง แยกตามฟาร์ม ชุด วัน และแมพ · ของที่ได้ทุกชนิด · ต้นทุนชุดต่างๆ ตามราคาวันนี้ · ค่าพลัง build · การตาย · มูลค่าคลัง\nไม่มีชื่อตัวละครหรือชื่อบัญชี', bg=CARD, fg=DIM, font=(FONT, 11), justify='left', wraplength=560).pack(anchor='w', pady=(10, 0))
        self.said = tk.Label(self, bg=CARD, font=(FONT, 12, 'bold'), justify='left', wraplength=560)
        self.said.pack(anchor='w', pady=(12, 0))
        r = tk.Frame(self, bg=CARD)
        r.pack(fill='x', pady=(16, 0))
        theme.Button(r, text='คัดลอก', command=self.copy, size=14, pady=8, padx=34).pack(side='right')
        theme.Button(r, text='บันทึกเป็นไฟล์', command=self.file, size=13, pady=8, padx=18, bg=SOFT, fg=TEXT, bold=False).pack(side='right', padx=8)
        theme.round_off(self, 16, BG)
        self.pick(self.span)
        self.shade.bind('<Button-1>', lambda _: self.close())
        self.bind('<Escape>', lambda _: self.close())
        self.place(relx=.5, rely=.47, anchor='center')
        self.lift()
        self.focus_force()

    def pick(self, span):
        self.span = span
        for w in self.row.winfo_children():
            w.destroy()
        for name in export.SPANS:
            on = name == span
            theme.Button(self.row, text=name, command=lambda name=name: self.pick(name), size=13, pady=5, padx=16, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        self.make()

    def make(self):
        self.made, n = self.log.text(self.span, self.every.get())
        long = len(self.made) > LONG
        put(self.said, f'{n} แมพ · {len(self.made):,} ตัวอักษร' + (' · ยาวมาก แชตบางตัวรับไม่หมด ใช้ "บันทึกเป็นไฟล์" แล้วแนบแทน' if long else ''), GOLD if long or not n else TEXT)

    def copy(self):
        self.clipboard_clear()
        self.clipboard_append(self.made)
        put(self.said, '✓ คัดลอกแล้ว ไปวางในแชต AI ได้เลย', GREEN)

    def file(self):
        name = filedialog.asksaveasfilename(parent=self, defaultextension='.md', initialfile=time.strftime('poe2-farm-%Y-%m-%d.md'), filetypes=[('Markdown', '*.md'), ('Text', '*.txt')])
        if not name:
            return
        try:
            with open(name, 'w', encoding='utf-8') as f:
                f.write(self.made)
            put(self.said, '✓ บันทึกแล้ว แนบไฟล์นี้ในแชต AI ได้เลย', GREEN)
        except OSError as e:
            put(self.said, f'บันทึกไม่ได้: {e}', RED)

    def close(self):
        self.shade.destroy()
        self.destroy()


LONG = 60000    # letters; more than many chats take in one message


class Log:
    """The page with the log of all maps."""

    def __init__(self, frame, rounds):
        self.stage, self.frame, self.rounds, self.on_open, self.was = theme.Stage(frame), None, rounds, None, None
        self.stage.pack(fill='both', expand=True)
        self.wealth = None      # wealth.Wealth, once the league is known
        self.every = False      # or 'stash': the worth of the stash; the log of all maps in place of that of the farms; the two are never added up
        self.falls = self.hero = lambda: ()       # the deaths that were recorded; (numbers, class) of the player's build
        self.sheet = None       # the open sheet for an AI
        self.card = None        # the open sheet with a picture for friends
        self.whole, self.seen = False, 0       # shows loot and costs of the days in place of the maps; how far it is scrolled
        self.view, self.at, self.only, self.day = None, 0, None, None       # view: a Rec, or (title, [Rec]); at: first map on the page; only: (farm, set) to show; day: likewise
        rounds.log = self
        self.show()

    def go(self, view):
        self.rounds.editing = None
        self.view = view
        self.show()

    def show_group(self, recs, title):
        self.go((title, recs) if recs else None)
        if self.on_open:
            self.on_open()

    def show(self):
        self.frame = self.stage.fresh()
        s = self.rounds.store
        if isinstance(self.view, runs.Rec) and self.view not in s.all():
            self.view = None
        if self.view == 'waits':
            self.waits()
        elif isinstance(self.view, tuple):
            self.group(*self.view)
        elif self.view:
            self.one(self.view)
        else:
            self.list()
        now = str(self.view) if isinstance(self.view, str) else id(self.view) if isinstance(self.view, runs.Rec) else self.view and self.view[0], self.every, self.day, self.at
        self.stage.done(True, now != self.was)
        self.was = now

    def bar(self, title, back=True):
        b = tk.Frame(self.frame, bg=BG)
        b.pack(fill='x', pady=(0, 6))
        if back:
            theme.Button(b, text='← กลับ', command=lambda: self.go(None), size=12, pady=5, bg=SOFT, fg=TEXT).pack(side='left', padx=(0, 12))
        tk.Label(b, text=title, bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left')
        return b

    def one(self, r):
        d = r.d
        b = self.bar(self.rounds.title(d))
        tk.Label(b, text=f'{d["map"]} · {time.strftime("%d/%m/%Y %H:%M", time.localtime(d["start"]))}', bg=BG, fg=TEXT, font=(FONT, 13)).pack(side='left', padx=12)
        if d.get('was'):
            tk.Label(b, text=f'เวลาประมาณ · ของเดิม {clock(d["was"][1])} มีช่วงที่ไม่ได้เล่น', bg=BG, fg=DIM, font=(FONT, 11)).pack(side='left')
        sure(b, 'ลบแมพนี้', lambda: (self.rounds.store.drop(r), self.go(None))).pack(side='right')
        self.rounds.record(self.frame, r, self.show)

    def group(self, title, recs):
        self.bar(title)
        r, x = runs.total(recs), self.rounds
        n, hours = r.d['count'], r.d['active'] / 3600
        tk.Label(self.frame, text=f'{n} แมพ   เฉลี่ยต่อแมพ: ต้นทุน {x.money(r.cost / max(1, n))}   ได้ {x.money(r.gain / max(1, n))}   กำไร {x.signed(r.net / max(1, n))}   ทอง {gold(r.d["gold"] / max(1, n))}' +
                 (f'   ·   {x.signed(r.net / hours)}/ชม.' if hours > 1 / 12 else ''), bg=BG, fg=TEXT, font=(FONT, 13, 'bold'), anchor='w').pack(fill='x', pady=(0, 8))
        x.record(self.frame, r, self.show, many=True)

    def list(self):
        x, store = self.rounds, self.rounds.store
        recs = [r for r in store.all() if self.every or r.d['farm'] != farm.AUTO.key]
        bar = self.bar('ประวัติ', back=False)
        for text, every in (('ฟาร์มที่กดเริ่ม', False), ('เล่นทั่วไป', True), ('มูลค่าคลัง', 'stash')):
            on = self.every == every
            theme.Button(bar, text=text, command=lambda every=every: self.turn(every), size=13, pady=5, padx=16, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(14 if not every else 6, 0))
        if self.every == 'stash':
            return self.stash_page(bar)
        theme.help(bar, 'ฟาร์มที่กดเริ่ม: เฉพาะแมพที่กดเริ่มฟาร์ม\nเล่นทั่วไป: ทุกแมพที่เล่น ไม่แยกฟาร์ม สองหน้านี้ไม่เอามารวมกัน\n\n+ ยังขาดราคาบางอย่าง\n* มีของผ่อนที่ยังไม่ได้ดึง ยังไม่นับเป็นกำไร', padx=8)
        if not recs:
            tk.Label(self.frame, text='ยังไม่มีบันทึก · เปิดเกมแล้วเข้าแมพ จะจดให้เอง' if self.every else 'ยังไม่มีบันทึก · กด "เริ่มฟาร์ม" ในแท็บฟาร์ม แล้วทุกแมพจะถูกจดไว้ที่นี่', bg=BG, fg=DIM, font=(FONT, 13)).pack(anchor='w', pady=10)
            return
        theme.Button(bar, text='Export ให้ AI วิเคราะห์', command=self.open_sheet, size=11, pady=5, padx=14).pack(side='right', padx=(6, 0))
        theme.Button(bar, text='การ์ดอวดเพื่อน', command=self.share, size=11, pady=5, padx=14, bg=SOFT, fg=TEXT).pack(side='right', padx=(6, 0))
        waits = [(r, d) for r, d in store.waiting() if r in recs]
        if waits:
            theme.Button(bar, text=f'ผ่อนค้างอยู่ {len(waits)} ชิ้น ({x.money(sum(d["chaos"] for _, d in waits))})', command=self.show_waits, size=11, pady=5, bg=SOFT, fg=GOLD).pack(side='right')
        cards = x.page.settings().get('log_look') == 'card'
        if self.every:
            by = {}
            for r in recs:
                by.setdefault(date(r), []).append(r)
            if self.day not in by:
                self.day = None
            if not self.day:
                return self.dates(by, cards)
        else:
            self.days(recs)
        if self.day:
            recs = [r for r in recs if date(r) == self.day] or recs
        tabs = tk.Frame(self.frame, bg=BG)
        tabs.pack(fill='x', pady=(0, 6))
        if self.every:
            t = runs.total(recs)
            theme.Button(tabs, text='← ทุกวัน', command=lambda: self.pick_day(None), size=12, pady=4, bg=SOFT, fg=TEXT).pack(side='left', padx=(0, 10))
            tk.Label(tabs, text=called(self.day), bg=BG, fg=TEXT, font=(FONT, 16, 'bold')).pack(side='left')
            tk.Label(tabs, text=f'{t.d["count"]} แมพ · {x.signed(t.net)}', bg=BG, fg=GREEN if t.net >= 0 else RED, font=(FONT, 13, 'bold')).pack(side='left', padx=(10, 16))
        for text, whole in (('รายแมพ', False), ('ของที่ได้และทุน', True)):
            on = self.whole == whole
            theme.Button(tabs, text=text, command=lambda whole=whole: self.pick_day(self.day, whole), size=11, pady=4, padx=12, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        if self.whole:
            t = runs.total(recs)
            for text, ink in ((f'ได้ {x.money(t.gain)}', TEXT), ('−', DIM), (f'ทุน {x.money(t.cost)}' + ('+' if t.missing else ''), TEXT), ('=', DIM), (('กำไร ' if t.net >= 0 else 'ขาดทุน ') + x.signed(t.net), GREEN if t.net >= 0 else RED)):
                tk.Label(tabs, text=text, bg=BG, fg=ink, font=(FONT, 16, 'bold')).pack(side='left', padx=(14 if text[0] == 'ไ' else 5, 5))
            return self.sums(recs)
        self.looks(tabs, cards)
        groups = {}
        for r in recs:
            groups.setdefault((r.d['name'], r.d['set']), []).append(r)
        if self.only not in groups:
            self.only = None
        each = {k: runs.total(rs) for k, rs in groups.items()}
        per = lambda k: each[k].net / max(1, each[k].d['count'])
        best = sorted(groups, key=per, reverse=True)[:8] if not self.every else []
        shown = [r for r in reversed(recs) if self.only in (None, (r.d['name'], r.d['set']))]
        room = ACROSS * (3 if len(best) <= ACROSS else 2) if cards else PAGE - max(0, len(best) - 3)
        self.at = max(0, min(self.at, (len(shown) - 1) // room * room))
        (self.as_cards if cards else self.as_rows)(groups, each, best, shown[self.at:self.at + room])
        foot = tk.Frame(self.frame, bg=BG)
        foot.pack(fill='x', pady=(6, 0))
        tk.Label(foot, text=f'{self.at + 1}-{min(self.at + room, len(shown))} จาก {len(shown)} แมพ', bg=BG, fg=DIM, font=(FONT, 11)).pack(side='left')
        for text, step, ok in (('เก่ากว่า →', room, self.at + room < len(shown)), ('← ใหม่กว่า', -room, self.at > 0)):
            if ok:
                theme.Button(foot, text=text, command=lambda step=step: (setattr(self, 'at', self.at + step), self.show()), size=11, pady=4, bg=SOFT, fg=TEXT).pack(side='right', padx=2)

    def open_sheet(self):
        if not (self.sheet and self.sheet.winfo_exists()):
            self.sheet = Export(self)

    def share(self):
        if not (self.card and self.card.winfo_exists()):
            self.card = sharewin.Share(self.stage.winfo_toplevel(), self.rounds, gains)

    def text(self, span, every):
        """(everything about the maps of a time, for an AI; number of maps)"""
        page, w = self.rounds.page, self.wealth
        recs = export.since(sorted(self.rounds.store.all(), key=lambda r: r.d['start']), export.SPANS[span])
        stats, kind = self.hero() or ({}, '')
        at = recs[0].d['start'] if recs else 0
        days = {}
        for t, chaos, *_ in w.d['points'] if w else ():
            if t >= at - 86400:
                days[export.day(t)] = chaos
        return export.report(recs, page.rates(), export.choices(page), stats, kind, [d for d in self.falls() if d['time'] >= at], w and {'days': list(days.items()), 'items': w.items(page.prices())}, span, every), sum(r.d['count'] for r in recs)

    def looks(self, parent, cards):
        """The two buttons for cards or rows."""
        x = self.rounds
        for text, on in (('▦ การ์ด', True), ('☰ แถว', False)):
            theme.Button(parent, text=text, command=lambda on=on: (x.page.save_settings(log_look='card' if on else 'row'), setattr(self, 'at', 0), self.show()), size=11, pady=4, padx=12, bg=theme.ON if on == cards else SOFT, fg='#ffffff' if on == cards else DIM).pack(side='right', padx=(6, 0))

    def dates(self, by, cards):
        """One line or card for each day that was played; a click opens its maps."""
        x, all, room = self.rounds, sorted(by, reverse=True), 24
        self.at = max(0, min(self.at, (len(all) - 1) // room * room))
        shown = all[self.at:self.at + room]
        top = tk.Frame(self.frame, bg=BG)
        top.pack(fill='x', pady=(0, 6))
        tk.Label(top, text=f'{len(all)} วัน · กดวันที่เพื่อดูแมพของวันนั้น', bg=BG, fg=DIM, font=(FONT, 12)).pack(side='left')
        self.looks(top, cards)
        for text, step, ok in (('เก่ากว่า →', room, self.at + room < len(all)), ('← ใหม่กว่า', -room, self.at > 0)):
            if ok:
                theme.Button(top, text=text, command=lambda step=step: (setattr(self, 'at', self.at + step), self.show()), size=11, pady=4, bg=SOFT, fg=TEXT).pack(side='right', padx=2)
        if cards:
            boxes = self.grid(len(shown))
        else:
            f = theme.card(self.frame, padx=14, pady=8)
            f.pack(fill='x')
            self.table(f, (('', 0), ('วันที่', 220), ('แมพ', 80), ('เวลาในแมพ', 130), ('ต้นทุน', 120), ('ได้', 120), ('กำไร', 130), ('กำไร/ชม.', 130), ('ทอง', 110), ('', 90)))
        for i, d in enumerate(shown, 1):
            t = runs.total(by[d])
            hours, ink = t.d['active'] / 3600, GREEN if t.net >= 0 else RED
            rate = x.signed(t.net / hours) if hours > 1 / 12 else '–'
            go = lambda _=None, d=d: self.pick_day(d)
            if cards:
                self.face(next(boxes), None, called(d), (f'{t.d["count"]} แมพ · {clock(t.d["time"])}', DIM), go, (('', x.signed(t.net), ink), ('ต้นทุน', x.money(t.cost) + ('+' if t.missing else ''), TEXT), ('ได้', x.money(t.gain), TEXT), ('กำไร/ชม.', rate, ink)))
                continue
            self.row(f, i, (None, (called(d), TEXT), (str(t.d['count']), TEXT), (clock(t.d['time']), TEXT), (x.money(t.cost) + ('+' if t.missing else ''), TEXT), (x.money(t.gain), TEXT), (x.signed(t.net), ink), (rate, ink), (gold(t.d['gold']), TEXT)))
            for w in f.grid_slaves(row=i):
                w.configure(cursor='hand2')
                w.bind('<Button-1>', go)
            theme.Button(f, text='ดูแมพ', command=go, size=11, pady=3, padx=9).grid(row=i, column=9, sticky='e', pady=2)
        if cards:
            next(boxes, None)

    def icon(self, parent, r, size):
        """What was farmed, as a picture."""
        return self.rounds.page.picture(parent, farm.ICON.get(r.d['farm']), size)

    def as_rows(self, groups, each, best, shown):
        x, store = self.rounds, self.rounds.store
        f = theme.card(self.frame, padx=14, pady=8)
        if best:
            f.pack(fill='x', pady=(0, 8))
        self.table(f, (('', 36), ('ฟาร์ม · ชุด', 264), ('แมพ', 70), ('ต้นทุน/แมพ', 120), ('ได้/แมพ', 120), ('กำไร/แมพ', 120), ('ทอง/แมพ', 110), ('กำไร/ชม.', 120), ('', 190)))
        for i, k in enumerate(best, 1):
            t = each[k]
            n, hours, colour = max(1, t.d['count']), t.d['active'] / 3600, GREEN if t.net >= 0 else RED
            self.icon(f, groups[k][-1], 28).grid(row=i, column=0, sticky='w')
            self.row(f, i, (None, (x.title({'name': k[0], 'set': k[1]}), TEXT), (str(n), TEXT), (x.money(t.cost / n) + ('+' if t.missing else ''), TEXT), (x.money(t.gain / n), TEXT), (x.signed(t.net / n), colour),
                            (gold(t.d['gold'] / n), TEXT), (x.signed(t.net / hours) if hours > 1 / 12 else '–', colour)))
            w = tk.Frame(f, bg=CARD)
            w.grid(row=i, column=8, sticky='e', pady=2)
            theme.Button(w, text='ได้อะไรบ้าง', command=lambda k=k: self.go((x.title({'name': k[0], 'set': k[1]}), groups[k])), size=11, pady=3, padx=9).pack(side='left', padx=2)
            on = self.only == k
            theme.Button(w, text='ดูทั้งหมด' if on else 'กรอง', command=lambda k=k, on=on: self.pick(None if on else k), size=11, pady=3, padx=9, bg=SOFT, fg=GOLD if on else TEXT).pack(side='left')
        f = theme.card(self.frame, padx=14, pady=8)
        f.pack(fill='x')
        self.table(f, (('', 36), ('แมพ' if self.every else 'ฟาร์ม · ชุด', 214), ('เมื่อ', 110), ('อยู่ในฟาร์ม' if self.every else 'แมพ', 170), ('เวลา', 75), ('ต้นทุน', 95), ('ได้', 95), ('กำไร', 105), ('ทอง', 95), ('', 150)))
        for i, r in enumerate(shown, 1):
            d, colour = r.d, GREEN if r.net >= 0 else RED
            wait = sum(1 for q in d['defer'] if q['state'] == 'wait')
            self.icon(f, r, 28).grid(row=i, column=0, sticky='w')
            own = x.title(d) if d['farm'] != farm.AUTO.key else '–'
            self.row(f, i, (None, (d['map'] if self.every else x.title(d), TEXT), (time.strftime('%d/%m %H:%M', time.localtime(d['start'])) if r is not store.live else 'กำลังวิ่ง', DIM if r is not store.live else GOLD), (cut(own, 20), DIM) if self.every else (cut(d['map'], 18), TEXT), (clock(d['time']), TEXT),
                            (x.money(r.cost) + ('+' if r.missing else ''), TEXT), (x.money(r.gain) + ('*' if wait else ''), TEXT), (x.signed(r.net), colour), (gold(d['gold']), TEXT)))
            w = tk.Frame(f, bg=CARD)
            w.grid(row=i, column=9, sticky='e', pady=2)
            theme.Button(w, text='ดู / แก้ไข', command=lambda r=r: self.go(r), size=11, pady=3, padx=9).pack(side='left', padx=2)
            sure(w, 'ลบ', lambda r=r: (store.drop(r), self.show())).pack(side='left')

    def grid(self, n):
        """n cards, ACROSS beside each other"""
        box = tk.Frame(self.frame, bg=BG)
        box.pack(fill='x')
        for i in range(ACROSS):
            box.columnconfigure(i, weight=1, uniform='m')
        for i in range(n):
            f = theme.card(box, padx=12, pady=8)
            f.grid(row=i // ACROSS, column=i % ACROSS, sticky='nsew', padx=(0 if i % ACROSS == 0 else 4, 0 if i % ACROSS == ACROSS - 1 else 4), pady=(0, 8))
            yield f

    def face(self, f, r, title, small, go, facts):
        """Picture, title and numbers of a card; a click anywhere but on a button does go. facts: [(name, text, colour)], the first one big"""
        top = tk.Frame(f, bg=CARD)
        top.pack(fill='x')
        if r:
            self.icon(top, r, 40).pack(side='left', padx=(0, 8))
        tk.Label(top, text=facts[0][1], bg=CARD, fg=facts[0][2], font=(FONT, 16, 'bold')).pack(side='right')
        w = tk.Frame(top, bg=CARD)
        w.pack(side='left')
        tk.Label(w, text=cut(title, 22), bg=CARD, fg=TEXT, font=(FONT, 12, 'bold')).pack(anchor='w')
        tk.Label(w, text=small[0], bg=CARD, fg=small[1], font=(FONT, 11)).pack(anchor='w')
        row = tk.Frame(f, bg=CARD)
        row.pack(fill='x', pady=(4, 0))
        for i, (name, text, ink) in enumerate(facts[1:]):
            row.columnconfigure(i, weight=1, uniform='f')
            tk.Label(row, text=text, bg=CARD, fg=ink, font=(FONT, 12, 'bold')).grid(row=0, column=i, sticky='w')
            tk.Label(row, text=name, bg=CARD, fg=DIM, font=(FONT, 10)).grid(row=1, column=i, sticky='w')

        def bind(w):
            w.configure(cursor='hand2')
            w.bind('<Button-1>', lambda _: go())
            for c in w.winfo_children():
                bind(c)
        bind(f)

    def as_cards(self, groups, each, best, shown):
        x, store = self.rounds, self.rounds.store
        for f, k in zip(self.grid(len(best)), best):
            t, on = each[k], self.only == k
            n, hours, ink = max(1, t.d['count']), t.d['active'] / 3600, GREEN if t.net >= 0 else RED
            if on:
                f.configure(highlightbackground=ACCENT)
            title = x.title({'name': k[0], 'set': k[1]})
            self.face(f, groups[k][-1], title, (f'{n} แมพ · เฉลี่ยต่อแมพ', DIM), lambda k=k, on=on: self.pick(None if on else k), (('', x.signed(t.net / n), ink), ('ต้นทุน', x.money(t.cost / n) + ('+' if t.missing else ''), TEXT), ('ได้', x.money(t.gain / n), TEXT), ('กำไร/ชม.', x.signed(t.net / hours) if hours > 1 / 12 else '–', ink)))
            w = tk.Frame(f, bg=CARD)
            w.pack(fill='x', pady=(6, 0))
            theme.Button(w, text='ได้อะไรบ้าง', command=lambda k=k, title=title: self.go((title, groups[k])), size=10, pady=3, padx=9).pack(side='left')
            theme.Button(w, text='ดูทั้งหมด' if on else 'กรอง', command=lambda k=k, on=on: self.pick(None if on else k), size=10, pady=3, padx=9, bg=SOFT, fg=GOLD if on else TEXT).pack(side='left', padx=4)
        if best:
            tk.Label(self.frame, text='แต่ละแมพ', bg=BG, fg=ACCENT, font=(FONT, 12, 'bold')).pack(anchor='w', pady=(0, 4))
        for f, r in zip(self.grid(len(shown)), shown):
            d, live = r.d, r is store.live
            wait = any(q['state'] == 'wait' for q in d['defer'])
            when = 'กำลังวิ่ง' if live else time.strftime('%d/%m %H:%M', time.localtime(d['start']))
            self.face(f, r, d['map'] if self.every else x.title(d), (when if self.every else f'{cut(d["map"], 14)} · {when}', GOLD if live else DIM), lambda r=r: self.go(r), (('', x.signed(r.net), GREEN if r.net >= 0 else RED), ('ต้นทุน', x.money(r.cost) + ('+' if r.missing else ''), TEXT), ('ได้', x.money(r.gain) + ('*' if wait else ''), TEXT), ('เวลา', clock(d['time']), TEXT), ('ทอง', gold(d['gold']), TEXT)))

    def days(self, recs):
        """The sum of each day; a click shows what that day gave and cost."""
        x, by = self.rounds, {}
        for r in recs:
            by.setdefault(date(r), []).append(r)
        if self.day not in by:
            self.day = None
        row = tk.Frame(self.frame, bg=BG)
        row.pack(fill='x', pady=(0, 8))
        last = sorted(by, reverse=True)
        shown = last[:DAYS] if self.day in (None, *last[:DAYS]) else [*last[:DAYS - 1], self.day]
        for i, d in enumerate(shown):
            row.columnconfigure(i, weight=1, uniform='d')
            t, on = runs.total(by[d]), d == self.day
            back = theme.MARKED if on else CARD
            c = theme.card(row, padx=14, pady=8, bg=back, highlightbackground=ACCENT if on else EDGE)
            c.grid(row=0, column=i, sticky='nsew', padx=(0 if not i else 4, 0 if i == len(shown) - 1 else 4))
            title = called(d)
            hours = t.d['active'] / 3600
            tk.Label(c, text=f'{title} · {t.d["count"]} แมพ', bg=back, fg=GOLD if i == 0 else TEXT, font=(FONT, 12, 'bold')).pack(anchor='w')
            tk.Label(c, text=x.signed(t.net), bg=back, fg=GREEN if t.net >= 0 else RED, font=(FONT, 19, 'bold')).pack(anchor='w')
            tk.Label(c, text=f'ได้ {x.money(t.gain)} · ทุน {x.money(t.cost)}', bg=back, fg=TEXT, font=(FONT, 11)).pack(anchor='w')
            tk.Label(c, text=f'ทอง {gold(t.d["gold"])}' + (f' · {x.signed(t.net / hours)}/ชม.' if hours > 1 / 12 else ''), bg=back, fg=DIM, font=(FONT, 11)).pack(anchor='w')
            tk.Label(c, text='✕ ดูทุกวัน' if on else 'ดูของและทุน', bg=back, fg=GOLD if on else ACCENT, font=(FONT, 10)).place(relx=1, rely=0, anchor='ne')
            for w in (c, *c.winfo_children()):
                w.configure(cursor='hand2')
                w.bind('<Button-1>', lambda _, d=d, on=on: self.pick_day(None if on else d, not on))
        for i in range(len(shown), 3):      # a single day does not fill the page
            row.columnconfigure(i, weight=1, uniform='d')

    def sums(self, recs):
        """All that the maps gave and cost, with pictures, on the place of the maps."""
        hold = tk.Frame(self.frame, bg=BG)
        hold.pack(fill='both', expand=True)
        c = tk.Canvas(hold, bg=BG, highlightthickness=0, height=100, yscrollincrement=44)
        side = ttk.Scrollbar(hold, orient='vertical', command=c.yview)
        body = tk.Frame(c, bg=BG)
        inside = c.create_window(0, 0, window=body, anchor='nw')
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, minsize=350)
        self.got(body, gains(recs))
        self.paid(body, spendings(recs), runs.total(recs))

        def moved(a, b):
            side.set(a, b)
            if c.winfo_height() > 1:
                self.seen = c.canvasy(0)

        def fit(_):
            long = body.winfo_reqheight() > c.winfo_height()
            c.itemconfigure(inside, width=c.winfo_width())
            c.configure(scrollregion=(0, 0, 1, max(body.winfo_reqheight(), c.winfo_height())))
            if long and not side.winfo_ismapped():
                side.pack(side='right', fill='y', padx=(6, 0), before=c)
            elif not long and side.winfo_ismapped():
                side.pack_forget()
        c.pack(side='left', fill='both', expand=True)
        body.update_idletasks()
        was = self.seen
        fit(None)
        c.yview_moveto(was / max(1, body.winfo_reqheight()))
        c.configure(yscrollcommand=moved)
        c.bind('<Configure>', fit)

        def wheel(w):
            w.bind('<MouseWheel>', lambda e: c.yview_scroll(-2 if e.delta > 0 else 2, 'units'))
            for x in w.winfo_children():
                wheel(x)
        wheel(c)

    def got(self, body, its):
        x = self.rounds
        f = theme.card(body, padx=14, pady=8)
        f.grid(row=0, column=0, sticky='nsew', padx=(0, 8))
        tk.Label(f, text=f'ของที่ได้ทั้งหมด {len(its)} ชนิด', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).grid(row=0, column=0, columnspan=3, sticky='w', pady=(0, 4))
        f.columnconfigure((0, 1, 2), weight=1, uniform='g')
        if not its:
            tk.Label(f, text='ยังไม่มี', bg=CARD, fg=DIM, font=(FONT, 12)).grid(row=1, column=0, sticky='w')
        for i, (n, (count, value, put, wait)) in enumerate(sorted(its.items(), key=lambda e: -e[1][1])):
            t = tk.Frame(f, bg=CARD)
            t.grid(row=1 + i // 3, column=i % 3, sticky='ew', pady=1, padx=(0, 14 if i % 3 < 2 else 0))
            x.page.picture(t, n or None, 36).pack(side='left', padx=(0, 6))
            tk.Label(t, text=x.text(value) if value else 'ไม่มีราคา', bg=CARD, fg=GOLD if value else RED, font=(FONT, 13 if value else 10, 'bold')).pack(side='right')
            w = tk.Frame(t, bg=CARD)
            w.pack(side='left')
            tk.Label(w, text=cut(x.name(n), 22), bg=CARD, fg=TEXT, font=(FONT, 12)).pack(anchor='w')
            tk.Label(w, text=f'×{count:g}' + (f' · รอดึง {wait:g}' if wait else f' · ผ่อน {put:g}' if put else ''), bg=CARD, fg=ACCENT if wait else DIM, font=(FONT, 11)).pack(anchor='w')

    def paid(self, body, its, t):
        x, n = self.rounds, max(1, t.d['count'])
        f = theme.card(body, padx=14, pady=8)
        f.grid(row=0, column=1, sticky='nsew')
        tk.Label(f, text='ทุนที่เสียไป', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(anchor='w', pady=(0, 4))
        if not its:
            tk.Label(f, text='ไม่มีต้นทุนที่บันทึกไว้', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
        for name, how, value, bad in its:
            r = tk.Frame(f, bg=CARD)
            r.pack(fill='x', pady=3)
            x.page.picture(r, name, 36).pack(side='left', padx=(0, 6))
            tk.Label(r, text=x.money(value) + ('+' if bad else '') if value or not bad else 'ไม่มีราคา', bg=CARD, fg=RED if bad else TEXT, font=(FONT, 13, 'bold')).pack(side='right')
            w = tk.Frame(r, bg=CARD)
            w.pack(side='left')
            tk.Label(w, text=cut(x.name(name), 22), bg=CARD, fg=TEXT, font=(FONT, 12)).pack(anchor='w')
            tk.Label(w, text=how, bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')
        tk.Frame(f, bg=EDGE, height=1).pack(fill='x', pady=6)
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x')
        tk.Label(r, text='รวม', bg=CARD, fg=TEXT, font=(FONT, 13, 'bold')).pack(side='left')
        tk.Label(r, text=x.money(t.cost) + ('+' if t.missing else ''), bg=CARD, fg=GOLD, font=(FONT, 15, 'bold')).pack(side='right')
        tk.Label(r, text=f'เฉลี่ย {x.money(t.cost / n)}/แมพ', bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='right', padx=10)

    def show_waits(self):
        self.go('waits')
        if self.on_open:
            self.on_open()

    def waits(self):
        """Every deferred item that is still to be fetched, the most pressing first."""
        x, its = self.rounds, self.rounds.owed()
        b = self.bar('ของที่ผ่อนค้างใน Ritual')
        tk.Label(b, text=f'{len(its)} ชิ้น รวม {x.money(sum(v for *_, v in its))}', bg=BG, fg=TEXT, font=(FONT, 13, 'bold')).pack(side='left', padx=12)
        theme.help(b, 'ถ้าของกลับมาแล้วไม่ซื้อหรือผ่อนต่อ ราคาจะค่อยๆ ขึ้น\nขอบแดงในเกม = ครั้งสุดท้าย ไม่ซื้อหรือผ่อนต่อจะหายไปเลย')
        f = theme.card(self.frame, padx=14, pady=8)
        f.pack(fill='x')
        if not its:
            tk.Label(f, text='ไม่มีของค้าง', bg=CARD, fg=DIM, font=(FONT, 13)).pack(anchor='w')
            return
        self.table(f, (('', 40), ('ของ', 300), ('ราคาตอนนี้', 110), ('ควรทำ', 230), ('ผ่อนไว้เมื่อ', 220), ('กลับมาให้เห็น', 220), ('', 170)))
        for i, (r, d, v) in enumerate(its, 1):
            x.page.picture(f, d['name'] or None, 32).grid(row=i, column=0, sticky='w', pady=2)
            again = d.get('times', 0)
            todo = ('‼ โอกาสสุดท้าย', RED) if d.get('final') else ('ดึงก่อน', GOLD) if v >= 10 else ('เช็กราคาเอง', RED) if not v else ('ถ้ามีบรรณาการเหลือ', DIM)
            self.row(f, i, (None, (cut(x.name(d['name']), 28) + (f' ×{d["count"]}' if d['count'] > 1 else '') + (' ?' if len(d['names']) > 1 else ''), TEXT), (x.money(v) if v else 'ไม่มีราคา', GOLD if v else RED), todo,
                            (f'{time.strftime("%d/%m %H:%M", time.localtime(r.d["start"]))} · {cut(r.d["map"], 12)}', DIM), (f'{again} ครั้ง · ล่าสุด {time.strftime("%d/%m %H:%M", time.localtime(d["last"]))}' if again else 'ยังไม่เห็นอีก', DIM)))
            w = tk.Frame(f, bg=CARD)
            w.grid(row=i, column=6, sticky='e', pady=2)
            theme.Button(w, text='ได้แล้ว', command=lambda d=d: x.settle(d, 'got', self.show), size=11, pady=3, padx=9).pack(side='left', padx=2)
            theme.Button(w, text='ไม่ได้ของ', command=lambda d=d: x.settle(d, 'lost', self.show), size=11, pady=3, padx=9, bg=SOFT, fg=TEXT).pack(side='left')

    def stash_page(self, bar):
        """What the special stash tabs are worth, how that went, and whether it fits the profit of the log."""
        x, w = self.rounds, self.wealth
        theme.help(bar, 'เปิดแท็บพิเศษใน Stash เช่น Currency, Essence, Fragment แล้วกดปุ่มอ่านราคา (ปกติ Y) แท็บละ 1 ครั้ง', padx=8)
        if not w:
            tk.Label(self.frame, text='รอโหลดราคา', bg=BG, fg=DIM, font=(FONT, 13)).pack(anchor='w', pady=10)
            return
        worth, divine = x.page.prices(), x.page.rates()['divine']
        total, days = w.total(worth), w.days()
        today = days[-1][2] if days and days[-1][0] == wealth.day(time.time()) else None
        since = days[-1][4] if today is not None else time.time()       # the profit of the same hours
        noted = sum(r.net for r in x.store.all() if r.d['start'] >= since)
        ink = lambda v: GREEN if v >= 0 else RED
        top = theme.card(self.frame, padx=14, pady=8)
        top.pack(fill='x', pady=(0, 8))
        for i, (big, small, colour) in enumerate(((x.money(total) + '+' * w.unsure(), 'รวมทุกแท็บที่เคยเปิด', GOLD), (x.signed(today) if today is not None else '–', 'คลังเปลี่ยนวันนี้', ink(today or 0)), (x.signed(noted), f'กำไรในประวัติตั้งแต่ {time.strftime("%d/%m %H:%M", time.localtime(since))}', ink(noted)),
                                                 (x.signed(today - noted) if today is not None else '–', 'ต่างกัน', DIM))):
            top.columnconfigure(i, weight=1, uniform='s')
            tk.Label(top, text=big, bg=CARD, fg=colour, font=(FONT, 22, 'bold')).grid(row=0, column=i)
            tk.Label(top, text=small, bg=CARD, fg=DIM, font=(FONT, 11)).grid(row=1, column=i)
        f = theme.card(self.frame, padx=14, pady=8)
        f.pack(fill='x', pady=(0, 8))
        c = tk.Canvas(f, height=230, bg=CARD, highlightthickness=0)
        c.pack(fill='x')
        c.bind('<Configure>', lambda e: self.line(c, w.d['points']))
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill='x')
        body.columnconfigure((0, 1), weight=1, uniform='w')
        f = theme.card(body, padx=14, pady=8)
        f.grid(row=0, column=0, sticky='nsew', padx=(0, 8))
        self.table(f, (('', 0), ('แท็บ', 180), ('ชนิดของ', 90), ('มูลค่า', 110), ('ดูล่าสุด', 130), ('', 60)))
        tabs = sorted(w.d['tabs'], key=lambda k: -w.value(k, worth))
        for i, k in enumerate(tabs, 1):
            tab = w.d['tabs'][k]
            self.row(f, i, (None, (wealth.title(k), TEXT), (str(len(tab['items'])), DIM), (x.money(w.value(k, worth)), GOLD), (time.strftime('%d/%m %H:%M', time.localtime(tab['time'])), DIM)))
            b = sure(f, 'ลบ', lambda k=k: (w.forget(k, worth, divine), self.show()))
            b.grid(row=i, column=5, sticky='e', pady=1)
        r = tk.Frame(f, bg=CARD)
        r.grid(row=90, column=1, columnspan=5, sticky='w', pady=(8, 0))
        tk.Label(r, text='เงินที่อยู่ที่อื่น ใส่เอง', bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='left', padx=(0, 8))
        v, unit = farm.split(w.d['other'] or None, x.page.rates())
        e = entry(r, v, 8)
        e.pack(side='left')
        u = units(r, unit)

        def other(_=None):
            n = number(e.get() or '0')
            if n is not None and n >= 0 and (e.get(), u.get()) != (v, unit):
                w.set_other(n * x.unit(u.get()), worth, divine)
                self.show()
        e.bind('<Return>', other)
        theme.Button(r, text='บันทึก', command=other, size=11, pady=3, padx=9).pack(side='left', padx=6)
        left = [n for p, n in wealth.NAMES.items() if not any(k.startswith(p + ':') for k in tabs)]
        if left:
            tk.Label(f, text='ยังไม่เคยเปิดให้เห็น: ' + ', '.join(left), bg=CARD, fg=DIM, font=(FONT, 11), justify='left', wraplength=640).grid(row=91, column=1, columnspan=5, sticky='w', pady=(6, 0))
        f = theme.card(body, padx=14, pady=8)
        f.grid(row=0, column=1, sticky='nsew')
        tk.Label(f, text='ของที่มีค่าที่สุด', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(anchor='w')
        for n, count, v in w.items(worth)[:8]:
            x.line(f, x.name(n), f'×{count:g}', x.money(v), n, GOLD)

    def line(self, c, points):
        """The worth over time, in divines: the price of a divine moves too."""
        c.delete('all')
        wide, high = c.winfo_width(), c.winfo_height()
        if len(points) < 2:
            c.create_text(wide / 2, high / 2, text='กราฟจะขึ้นเมื่ออ่านแท็บใน Stash อย่างน้อยสองครั้งแล้วของเปลี่ยน', fill=DIM, font=(FONT, 12))
            return
        ys = [(p[1] + points[-1][3] - p[3]) / (p[2] or 25) for p in points]       # a tab seen later was there before too
        t0, t1, low, top = points[0][0], points[-1][0], min(ys), max(ys)
        room = (top - low or top or 1) * .12
        low, top = max(0, low - room), top + room
        px = lambda t: 64 + (wide - 84) * (t - t0) / max(1, t1 - t0)
        py = lambda v: high - 30 - (high - 46) * (v - low) / (top - low or 1)
        for i in range(4):
            v = low + (top - low) * i / 3
            c.create_line(64, py(v), wide - 20, py(v), fill=EDGE)
            c.create_text(56, py(v), text=f'{v:.3g}d', anchor='e', fill=DIM, font=(FONT, 10))
        last, at = None, 0
        for p in points:
            d = wealth.day(p[0])
            if d != last and (last is None or px(p[0]) - at > 60):
                last, at = d, px(p[0])
                c.create_line(at, 16, at, high - 30, fill=EDGE, dash=(2, 4))
                c.create_text(at, high - 14, text=f'{d[8:]}/{d[5:7]}', fill=DIM, font=(FONT, 10))
        line = [(px(p[0]), py(v)) for p, v in zip(points, ys)]
        c.create_polygon([(line[0][0], high - 30), *line, (line[-1][0], high - 30)], fill=SOFT, outline='')
        c.create_line(line, fill=ACCENT, width=2)
        for q in line if len(line) < 40 else line[-1:]:
            c.create_oval(q[0] - 3, q[1] - 3, q[0] + 3, q[1] + 3, fill=GOLD, outline='')

    def turn(self, every):
        self.every, self.day, self.only, self.at, self.seen = every, None, None, 0, 0
        self.show()

    def pick_day(self, day, whole=False):
        self.day, self.at, self.whole, self.seen = day, 0, whole, 0
        self.show()

    def pick(self, only):
        self.only, self.at = only, 0
        self.show()

    @staticmethod
    def table(f, columns):
        for i, (name, w) in enumerate(columns):
            f.columnconfigure(i, minsize=w, weight=int(i == 1))
            tk.Label(f, text=name, bg=CARD, fg=ACCENT, font=(FONT, 11, 'bold')).grid(row=0, column=i, sticky='w')

    @staticmethod
    def row(f, i, cells):
        for c, cell in enumerate(cells):
            if cell is None:        # a picture is there
                continue
            text, ink = cell
            tk.Label(f, text=text, bg=CARD, fg=ink, font=(FONT, 12)).grid(row=i, column=c, sticky='w', pady=1)


def gains(recs):
    """{name: [pieces, chaos, of them deferred, 0]} of all that the maps gave"""
    all = {}
    for r in recs:
        for n, (count, value) in r.d['loot'].items():
            e = all.setdefault(n, [0, 0, 0, 0])
            e[0] += count
            e[1] += value
        for x in r.d['defer']:
            if x['state'] == 'got':
                e = all.setdefault(x['name'], [0, 0, 0, 0])
                e[0] += x['count']
                e[1] += x['chaos']
                e[2] += x['count']
        for text, v in r.d['extra']:
            if v > 0:
                e = all.setdefault(text, [0, 0, 0, 0])
                e[0] += 1
                e[1] += v
    return all


def spendings(recs):
    """[[name, how, chaos, some price is missing]] of all that the maps cost, dearest first"""
    set_, used, more = {}, {}, {}
    for r in recs:
        for i in {i for i, n, _ in r.d['cost'] if n}:
            e = set_.setdefault(i, [0, 0, False])
            e[0] += r.d['count']
            for j, n, p in r.d['cost']:
                if i == j and n:
                    e[1] += n * (p or 0) * r.d['count']
                    e[2] |= p is None
        for n, (count, value) in r.spent.items():
            e = used.setdefault(n, [0, 0])
            e[0] += count
            e[1] += value
        for text, v in r.d['extra']:
            if v < 0:
                e = more.setdefault(text, [0, 0])
                e[0] += 1
                e[1] -= v
    its = [[i, f'ใช้ {n} แมพ', v, bad] for i, (n, v, bad) in set_.items()]
    its += [[n, f'ใช้ในแมพ ×{c:g}', v, False] for n, (c, v) in used.items()]
    its += [[n, 'จ่ายเพิ่ม' + (f' {c} ครั้ง' if c > 1 else ''), v, False] for n, (c, v) in more.items()]
    return sorted(its, key=lambda x: -x[2])


def called(day):
    """A date as it is spoken of"""
    now = time.time()
    near = {time.strftime('%Y-%m-%d', time.localtime(now)): 'วันนี้', time.strftime('%Y-%m-%d', time.localtime(now - 86400)): 'เมื่อวาน'}
    return near.get(day) or f'{day[8:]}/{day[5:7]}/{day[:4]}'


def date(r):
    return time.strftime('%Y-%m-%d', time.localtime(r.d['start']))


def sure(parent, text, go):
    """A button that asks once more."""
    b = theme.Button(parent, text=text, size=11, pady=3, padx=9, bg=SOFT, fg=RED)
    b.command = lambda: go() if b['text'] == 'แน่ใจ?' else b.configure(text='แน่ใจ?')
    return b


def gold(n):
    """Short: 12.3k"""
    a = abs(n)
    return ('−' if n < 0 else '+' if n else '') + (f'{a / 1e6:.2f}M' if a >= 1e6 else f'{a / 1e3:.1f}k' if a >= 1000 else f'{a:.0f}')


def number(text):
    try:
        v = float(text.replace(',', '.').replace('−', '-'))
    except ValueError:
        return None
    return v if abs(v) <= 1e6 else None     # also not nan


def units(parent, unit, side='left'):
    u = theme.Combobox(parent, state='readonly', values=list(farm.UNITS), width=4, font=(FONT, 11))
    u.set(unit)
    u.pack(side=side)
    return u


def put(label, text, colour=None):
    if label['text'] != text or colour and label['fg'] != colour:
        label.configure(text=text, **({'fg': colour} if colour else {}))


def cut(text, n):
    return text if len(text) <= n else text[:n - 1] + '…'


def entry(parent, text, width):
    e = theme.entry(parent, 12, width=width)
    e.insert(0, text)
    return e
