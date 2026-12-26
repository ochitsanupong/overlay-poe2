"""The first page: today at a glance, the profit of the last days, which farm pays the player, and a goal. All from the log and the stash; nothing is asked."""
import math
import time
import tkinter as tk

import farm
import runs
import runwin
import theme
import wealth
from journal import clock
from theme import ACCENT, BG, CARD, DIM, EDGE, FONT, GOLD, GREEN, RED, SOFT, TEXT

SPAN = 14       # days in the chart
ENOUGH = 10     # maps before an average says anything
RECENT = 20     # maps that tell how fast a goal comes nearer


def ink(v):
    return GREEN if v >= 0 else RED


def trust(nets):
    """(text, colour) on how far the average of these profits a map can be believed: is it further from nothing than twice its error?"""
    n = len(nets)
    if n < ENOUGH:
        return f'ข้อมูลน้อย วิ่งอีก {ENOUGH - n} แมพ', DIM
    mean = sum(nets) / n
    spread = math.sqrt(sum((v - mean) ** 2 for v in nets) / (n - 1))
    if abs(mean) > 2 * spread / math.sqrt(n):
        return ('กำไรจริง', GREEN) if mean > 0 else ('ขาดทุนจริง', RED)
    more = (2 * spread / abs(mean)) ** 2 - n if mean else 99
    return f'ยังแกว่งมาก วิ่งอีก {"30+" if more > 30 else "~" + str(max(1, math.ceil(more)))} แมพ', GOLD


class Dash:
    def __init__(self, frame, rounds, log, begin, open_day):
        """begin(farm, set) opens the start page; open_day(date) the maps of a day, or of all with None"""
        self.stage = theme.Stage(frame)
        self.stage.pack(fill='both', expand=True)
        self.rounds, self.log, self.begin, self.open_day = rounds, log, begin, open_day
        self.frame, self.drawn, self.looked = None, None, 0

    def state(self):
        x, w = self.rounds, self.log.wealth
        return len(x.store.past), x.store.live and round(x.store.live.net, 1), w and len(w.d['points']), w and w.d['points'][-1:], round(x.page.rates()['divine'], 1)

    def tick(self):
        """Draws again when something changed, but not under the hands of someone who types."""
        t = time.monotonic()
        if t - self.looked > 3:
            self.looked = t
            if self.state() != self.drawn and not isinstance(self.stage.focus_get(), tk.Entry):
                self.show()

    def show(self):
        x, self.drawn = self.rounds, self.state()
        self.frame = f = self.stage.fresh()
        recs, today = x.store.all(), wealth.day(time.time())
        by = {}
        for r in recs:
            by.setdefault(runwin.date(r), []).append(r)
        self.numbers(f, by, today)
        for left, right in (((self.chart, by, today), (self.goal, recs)), ((self.farms, recs), (self.finds, by.get(today, []))), ((self.latest, recs), None)):
            row = tk.Frame(f, bg=BG)
            row.pack(fill='x', pady=(8, 0))
            row.columnconfigure(0, weight=1)
            for i, what in enumerate((left, right)):
                if what:
                    c = theme.card(row, padx=14, pady=8)
                    c.grid(row=0, column=i, sticky='nsew', padx=(8 if i else 0, 0))
                    if i:
                        row.columnconfigure(1, minsize=440)
                    what[0](c, *what[1:])
        self.stage.done(True)

    def head(self, parent, text, more=None, go=None):
        r = tk.Frame(parent, bg=CARD)
        r.pack(fill='x', pady=(0, 4))
        tk.Label(r, text=text, bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(side='left')
        if more:
            theme.Button(r, text=more, command=go, size=10, pady=3, padx=10, bg=SOFT, fg=TEXT).pack(side='right')
        return r

    def numbers(self, parent, by, today):
        x, w = self.rounds, self.log.wealth
        t = runs.total(by.get(today, []))
        n, hours = t.d['count'] if today in by else 0, t.d['active'] / 3600
        before = [runs.total(rs).net for d, rs in by.items() if d != today]
        worth = x.page.prices()
        days = w.days() if w else []
        moved = days[-1][2] if days and days[-1][0] == today else None
        rates = x.page.rates()
        cells = [('กำไรวันนี้', x.signed(t.net) if n else '–', ink(t.net) if n else DIM, f'เฉลี่ยวันก่อนๆ {x.signed(sum(before) / len(before))}' if before else f'ได้ {x.money(t.gain)} · ทุน {x.money(t.cost)}' if n else 'ยังไม่ได้วิ่ง'),
                 ('แมพวันนี้', str(n), TEXT, f'อยู่ในแมพ {clock(t.d["time"])}' if n else 'เข้าแมพแล้วจะนับเอง'),
                 ('กำไรต่อชั่วโมง', x.signed(t.net / hours) if hours > 1 / 12 else '–', ink(t.net) if hours > 1 / 12 else DIM, f'ทอง {runwin.gold(t.d["gold"])}' if n else 'ของวันนี้'),
                 ('มูลค่าคลัง', x.money(w.total(worth)) if w and w.d['tabs'] else '–', GOLD, f'วันนี้ {x.signed(moved)}' if moved is not None else 'เปิดแท็บพิเศษใน Stash เพื่อจด'),
                 ('1 Divine', f'{rates["divine"]:.4g}c', TEXT, f'{rates["divine"] / rates["exalted"]:.0f} Exalted' if rates['exalted'] else '')]
        row = tk.Frame(parent, bg=BG)
        row.pack(fill='x')
        for i, (name, big, colour, small) in enumerate(cells):
            row.columnconfigure(i, weight=1, uniform='n')
            c = theme.card(row, padx=14, pady=6)
            c.grid(row=0, column=i, sticky='nsew', padx=(0 if not i else 4, 0 if i == len(cells) - 1 else 4))
            for text, fg, font in ((name, DIM, (FONT, 11)), (big, colour, (FONT, 21, 'bold')), (small, DIM, (FONT, 11))):
                tk.Label(c, text=text, bg=CARD, fg=fg, font=font).pack(anchor='w')

    # ---- profit by day

    def chart(self, parent, by, today):
        self.head(parent, f'กำไรรายวัน {SPAN} วันล่าสุด', 'ดูทุกวัน', lambda: self.open_day(None))
        noon = time.mktime(time.strptime(today + ' 12', '%Y-%m-%d %H'))
        days = [wealth.day(noon - 86400 * i) for i in range(SPAN - 1, -1, -1)]
        nets = [runs.total(by[d]).net if d in by else None for d in days]
        c = tk.Canvas(parent, height=190, bg=CARD, highlightthickness=0)
        c.pack(fill='x')
        c.bind('<Configure>', lambda e: self.bars(c, days, nets, by))

    def bars(self, c, days, nets, by):
        c.delete('all')
        x, wide, high = self.rounds, c.winfo_width(), c.winfo_height()
        top, low = max([0, *(v for v in nets if v)]), min([0, *(v for v in nets if v)])
        unit = (high - 62) / ((top - low) or 1)
        zero, step = 22 + top * unit, wide / len(days)
        c.create_line(0, zero, wide, zero, fill=EDGE)
        for i, (d, v) in enumerate(zip(days, nets)):
            m = step * (i + .5)
            c.create_text(m, high - 10, text='วันนี้' if i == len(days) - 1 else f'{d[8:]}/{d[5:7]}', fill=GOLD if i == len(days) - 1 else DIM, font=(FONT, 10))
            if v is None:
                continue
            y = zero - v * unit
            c.create_rectangle(m - step * .3, min(y, zero - 2), m + step * .3, max(y, zero + (v < 0) * 2), fill=ink(v), outline='', tags=f'd{i}')
            c.create_text(m, y - 10 if v >= 0 else y + 10, text=x.signed(v), fill=ink(v), font=(FONT, 10, 'bold'), tags=f'd{i}')
            c.tag_bind(f'd{i}', '<Button-1>', lambda _, d=d: self.open_day(d))
            c.tag_bind(f'd{i}', '<Enter>', lambda _: c.configure(cursor='hand2'))
            c.tag_bind(f'd{i}', '<Leave>', lambda _: c.configure(cursor=''))

    # ---- a goal

    def goal(self, parent, recs):
        x, w = self.rounds, self.log.wealth
        g, divine = x.page.settings().get('goal') or {}, x.page.rates()['divine']
        self.head(parent, 'เป้าหมาย')
        r = tk.Frame(parent, bg=CARD)
        r.pack(fill='x')
        name, much = runwin.entry(r, g.get('name', ''), 16), runwin.entry(r, f'{g["div"]:g}' if g else '', 6)
        name.configure(justify='left')
        tk.Label(r, text='อยากได้', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left', padx=(0, 6))
        name.pack(side='left')
        much.pack(side='left', padx=(6, 4))
        tk.Label(r, text='div', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left')

        def keep(_=None):
            n = runwin.number(much.get() or '0')
            if n is None or n < 0:
                return
            same = g and g['div'] == n
            x.page.save_settings(goal={'name': name.get().strip()[:40], 'div': n, 'at': g['at'] if same else time.time()} if n else None)
            parent.focus_set()
            self.show()
        for e in (name, much):
            e.bind('<Return>', keep)
        theme.Button(r, text='ตั้ง', command=keep, size=11, pady=3, padx=12).pack(side='right')
        if not g:
            tk.Label(parent, text='ใส่ชื่อของกับราคา แล้วจะบอกว่า\nเหลืออีกประมาณกี่แมพ', bg=CARD, fg=DIM, font=(FONT, 12), justify='left').pack(anchor='w', pady=(14, 0))
            return
        by_stash = bool(w and w.d['tabs'])
        have = (w.total(x.page.prices()) if by_stash else sum(r.net for r in recs if r.d['start'] >= g['at'])) / divine
        part = max(0, min(1, have / g['div']))
        tk.Label(parent, text=f'{max(0, have):.3g} / {g["div"]:g} div', bg=CARD, fg=GOLD, font=(FONT, 19, 'bold')).pack(anchor='w', pady=(8, 2))
        c = tk.Canvas(parent, height=14, bg=SOFT, highlightthickness=0)
        c.pack(fill='x', pady=(0, 6))
        c.bind('<Configure>', lambda e: (c.delete('all'), c.create_rectangle(0, 0, e.width * part, 14, fill=GREEN if part >= 1 else ACCENT, outline='')))
        last = [r for r in recs if r.d['count'] == 1][-RECENT:]
        each = sum(r.net for r in last) / len(last) / divine if last else 0
        left = g['div'] - have
        tk.Label(parent, text='ถึงเป้าแล้ว!' if left <= 0 else f'เหลือ {left:.3g} div ≈ {math.ceil(left / each):,} แมพ' if each > 0 else f'เหลือ {left:.3g} div', bg=CARD, fg=GREEN if left <= 0 else TEXT, font=(FONT, 13, 'bold')).pack(anchor='w')
        tk.Label(parent, text=('นับจากมูลค่าคลัง' if by_stash else 'นับกำไรตั้งแต่ตั้งเป้า') + (f' · คิดจาก {len(last)} แมพล่าสุด' if last and left > 0 else ''), bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')

    # ---- which farm pays

    def farms(self, parent, recs):
        x, groups = self.rounds, {}
        for r in recs:
            if r.d['farm'] != farm.AUTO.key:
                groups.setdefault((r.d['farm'], r.d['set']), []).append(r)
        self.head(parent, 'ฟาร์มไหนคุ้มสำหรับคุณ')
        if not groups:
            tk.Label(parent, text='กดเริ่มฟาร์มในแท็บฟาร์ม แล้วจะเทียบให้จากผลจริงของคุณ', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
            return
        f = tk.Frame(parent, bg=CARD)
        f.pack(fill='x')
        self.log.table(f, (('', 36), ('ฟาร์ม · ชุด', 210), ('แมพ', 60), ('กำไร/แมพ', 110), ('กำไร/ชม.', 110), ('เชื่อได้แค่ไหน', 240), ('', 80)))
        t = {k: runs.total(rs) for k, rs in groups.items()}
        for i, k in enumerate(sorted(groups, key=lambda k: -t[k].net / max(1, t[k].d['count']))[:5], 1):
            rs, n, hours = groups[k], max(1, t[k].d['count']), t[k].d['active'] / 3600
            self.log.icon(f, rs[-1], 28).grid(row=i, column=0, sticky='w')
            self.log.row(f, i, (None, (x.title(rs[-1].d), TEXT), (str(n), TEXT), (x.signed(t[k].net / n), ink(t[k].net)), (x.signed(t[k].net / hours) if hours > 1 / 12 else '–', ink(t[k].net)),
                                trust([r.net / r.d['count'] for r in rs for _ in range(r.d['count'])])))
            if k[0] in farm.CONTENT:
                theme.Button(f, text='เปิด', command=lambda k=k: self.begin(*k), size=11, pady=3, padx=12).grid(row=i, column=6, sticky='e', pady=2)

    # ---- loot of today, latest maps

    def finds(self, parent, recs):
        x = self.rounds
        self.head(parent, 'ของแพงที่ได้วันนี้')
        its = sorted(((n, e) for n, e in runwin.gains(recs).items() if e[1]), key=lambda i: -i[1][1])[:5]
        for n, (count, value, _, wait) in its:
            x.line(parent, x.name(n), f'×{count:g}' + (' รอดึง' if wait else ''), x.money(value), n, GOLD)
        if not its:
            tk.Label(parent, text='ยังไม่มี', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')

    def latest(self, parent, recs):
        x = self.rounds
        self.head(parent, 'แมพล่าสุด', 'ดูของวันนี้', lambda: self.open_day(wealth.day(time.time())))
        f = tk.Frame(parent, bg=CARD)
        f.pack(fill='x')
        self.log.table(f, (('', 36), ('แมพ', 210), ('ฟาร์ม · ชุด', 210), ('เมื่อ', 130), ('เวลา', 90), ('ต้นทุน', 110), ('ได้', 110), ('กำไร', 110)))
        for i, r in enumerate(list(reversed(recs))[:8], 1):
            d, live = r.d, r is x.store.live
            self.log.icon(f, r, 28).grid(row=i, column=0, sticky='w', pady=1)
            self.log.row(f, i, (None, (runwin.cut(d['map'], 22), TEXT), (x.title(d), DIM), ('กำลังวิ่ง' if live else time.strftime('%d/%m %H:%M', time.localtime(d['start'])), GOLD if live else DIM),
                                (clock(d['time']), TEXT), (x.money(r.cost), TEXT), (x.money(r.gain), TEXT), (x.signed(r.net), ink(r.net))))
