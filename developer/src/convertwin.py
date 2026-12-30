"""The page that changes an amount of one currency into another, by the prices the program has. The pairs used most are one click away."""
import math
import re
import time
import tkinter as tk

import rates
import theme
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, ON, RED, SOFT, TEXT

SHORT = {'Chaos Orb': 'c', 'Divine Orb': 'dv', 'Exalted Orb': 'ex'}
UNITS = {'c': 'Chaos Orb', 'chaos': 'Chaos Orb', 'd': 'Divine Orb', 'dv': 'Divine Orb', 'div': 'Divine Orb', 'divine': 'Divine Orb', 'e': 'Exalted Orb', 'ex': 'Exalted Orb', 'exalted': 'Exalted Orb', 'exalt': 'Exalted Orb'}
PAIRS = [['Chaos Orb', 'Divine Orb'], ['Divine Orb', 'Chaos Orb'], ['Exalted Orb', 'Divine Orb'], ['Divine Orb', 'Exalted Orb'], ['Exalted Orb', 'Chaos Orb'], ['Chaos Orb', 'Exalted Orb']]
FIRST = ('Divine Orb', 'Chaos Orb', 'Exalted Orb', 'Orb of Annulment', 'Mirror of Kalandra', 'Perfect Exalted Orb', 'Greater Exalted Orb', 'Perfect Chaos Orb', 'Greater Chaos Orb', 'Fracturing Orb',
         'Vaal Orb', 'Orb of Chance', 'Regal Orb', 'Orb of Alchemy', "Artificer's Orb")       # in the list before anything is looked for
STEPS = 1, 5, 10, 50, 100, 500, 1000
ROWS, PINS = 7, 6
SPANS = {'24 ชม.': 1, '7 วัน': 7, '30 วัน': 30}


def number(v):
    """1,234 · 12.5 · 0.0384"""
    if not v:
        return '0'
    if v >= 1000:
        return f'{v:,.0f}'
    if v >= 1:
        return f'{v:.1f}'.removesuffix('.0') if v >= 100 else f'{v:.2f}'.rstrip('0').rstrip('.')
    out = f'{v:.{min(9, 2 - math.floor(math.log10(v)))}f}'
    return out.rstrip('0').rstrip('.')


def read(text):
    """(amount, name of the currency or None) of what was typed: '100', '1,250', '100c', '2.5 dv'. (None, None): not a number"""
    m = re.fullmatch(r'\s*(\d[\d,]*\.?\d*|\.\d+)\s*([a-zA-Z]*)\s*', text)
    if not m or m[2] and m[2].lower() not in UNITS:
        return None, None
    return min(float(m[1].replace(',', '')), 1e12), UNITS.get(m[2].lower())


def whole(amount, a, b):
    """(how many of b, worth b chaos each, can be bought, what stays of the amount), for whole pieces"""
    n = math.floor(amount * a / b + 1e-9)
    return n, max(0, amount - n * b / a)


def signed(v):
    return f'{v:+.0%}'.replace('-', '−')


class Page:
    book = None         # rates.Book of the league
    held = staticmethod(lambda: {})     # {currency: pieces} in the stash tabs that were read

    def __init__(self, frame, all_prices, thai, settings, save_settings, art, pictures, when, again):
        """all_prices() gives {name: chaos}; when(): the time they are from; again() asks for new ones, False when that is too soon"""
        self.frame, self.all_prices, self.thai, self.settings, self.save_settings, self.art, self.pictures, self.when, self.again = frame, all_prices, thai, settings, save_settings, art, pictures, when, again
        self.worth, self.kept = {}, {}
        d = settings().get('convert')
        d = d if isinstance(d, dict) else {}
        its = lambda x: isinstance(x, list) and len(x) == 2 and all(isinstance(i, str) for i in x)
        self.pair = list(d['pair']) if its(d.get('pair')) else list(PAIRS[0])
        self.pins = [list(p) for p in d.get('pins') or [] if its(p)][:PINS]
        self.side = 1       # the one that a click in the list changes: 0 from, 1 to
        self.amount = tk.StringVar(value=str(d.get('amount') or '100'))
        self.find = tk.StringVar()
        self.build()
        self.amount.trace_add('write', lambda *_: self.typed())
        self.find.trace_add('write', lambda *_: self.fill_list())
        self.show()

    # ---- what is there once

    def build(self):
        top = theme.card(self.frame, padx=20, pady=14, main=True)
        top.pack(fill='x', pady=(0, 8))
        head = tk.Frame(top, bg=CARD)
        head.pack(fill='x')
        tk.Label(head, text='แปลงเงิน', bg=CARD, fg=ACCENT, font=(FONT, 15, 'bold')).pack(side='left')
        self.renew = theme.Button(head, text='อัปเดตเรท', command=self.fresh, size=10, pady=4, bg=SOFT, fg=TEXT, bold=False)
        self.renew.pack(side='right')
        self.age = tk.Label(head, bg=CARD, fg=DIM, font=(FONT, 10))
        self.age.pack(side='right', padx=(0, 10))
        theme.help(head, 'เรทจากราคาซื้อขายจริงของลีกที่เลือก (poe2scout และ poe.ninja) โหลดใหม่เองทุก 30 นาที\n\nแลกจริงใน Currency Exchange อาจได้น้อยกว่านี้เล็กน้อย เพราะคนตั้งซื้อกับตั้งขายคนละราคา และต้องใช้ทอง\n\nพิมพ์หน่วยต่อท้ายได้ เช่น 100c, 2.5dv, 300ex')
        row = tk.Frame(top, bg=CARD)
        row.pack(fill='x', pady=(12, 0))
        self.box = theme.entry(row, 26, textvariable=self.amount, width=9)
        self.box.pack(side='left', ipady=4)
        self.sides = [theme.Button(row, command=lambda i=i: self.choose(i), size=15, pady=9, padx=16, bg=SOFT, fg=TEXT) for i in (0, 1)]
        self.sides[0].pack(side='left', padx=(10, 0))
        theme.Button(row, text='⇄', command=self.turn, size=17, pady=6, padx=14).pack(side='left', padx=12)
        self.result = tk.Label(row, bg=CARD, fg=GOLD, font=(FONT, 30, 'bold'))
        self.result.pack(side='left')
        self.sides[1].pack(side='left', padx=(12, 0))
        self.box.bind('<FocusIn>', lambda e: self.box.after_idle(lambda: self.box.select_range(0, 'end')))
        self.box.bind('<Return>', lambda e: self.box.select_range(0, 'end'))
        self.exact = tk.Label(top, bg=CARD, fg=TEXT, font=(FONT, 12), anchor='w')
        self.exact.pack(fill='x', pady=(10, 0))
        self.rate = tk.Label(top, bg=CARD, fg=DIM, font=(FONT, 11), anchor='w')
        self.rate.pack(fill='x')

        self.quick = theme.card(self.frame, padx=16, pady=10)
        self.quick.pack(fill='x', pady=(0, 8))

        low = tk.Frame(self.frame, bg=BG)
        low.pack(fill='x')
        low.columnconfigure(0, weight=2, uniform='c')
        low.columnconfigure(1, weight=3, uniform='c')
        t = theme.card(low, padx=18, pady=12)
        t.grid(row=0, column=0, sticky='new', padx=(0, 4))
        self.title = tk.Label(t, bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold'), anchor='w')
        self.title.pack(fill='x', pady=(0, 6))
        self.table = []
        for n in STEPS:
            r = tk.Frame(t, bg=CARD, cursor='hand2')
            r.pack(fill='x', pady=3)
            a, b = tk.Label(r, bg=CARD, fg=TEXT, font=(FONT, 13), anchor='e', width=11), tk.Label(r, bg=CARD, fg=GOLD, font=(FONT, 13, 'bold'), anchor='w')
            a.pack(side='left')
            tk.Label(r, text='=', bg=CARD, fg=DIM, font=(FONT, 13)).pack(side='left', padx=12)
            b.pack(side='left')
            for w in (r, *r.winfo_children()):
                w.bind('<Button-1>', lambda e, n=n: self.amount.set(str(n)))
            self.table.append((n, a, b))

        p = theme.card(low, padx=16, pady=12)
        p.grid(row=0, column=1, sticky='new', padx=(4, 0))
        h = tk.Frame(p, bg=CARD)
        h.pack(fill='x', pady=(0, 6))
        self.asks = tk.Label(h, bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold'))
        self.asks.pack(side='left')
        theme.entry(h, 12, textvariable=self.find, width=20, justify='left', fg=TEXT).pack(side='right', ipady=3)
        tk.Label(h, text='ค้นหา', bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='right', padx=(0, 8))
        self.none = tk.Label(p, bg=CARD, fg=DIM, font=(FONT, 11), anchor='w')
        self.lines = []
        for _ in range(ROWS):
            r = tk.Frame(p, bg=CARD, cursor='hand2')
            r.columnconfigure(1, weight=1)
            r.columnconfigure(0, minsize=38)
            r.columnconfigure(2, minsize=130)
            r.columnconfigure(3, minsize=130)
            its = [tk.Label(r, bg=CARD, bd=0), tk.Label(r, bg=CARD, fg=TEXT, font=(FONT, 12), anchor='w'), tk.Label(r, bg=CARD, fg=GOLD, font=(FONT, 12, 'bold'), anchor='e'), tk.Label(r, bg=CARD, fg=DIM, font=(FONT, 11), anchor='e')]
            for i, w in enumerate(its):
                w.grid(row=0, column=i, sticky='ew', pady=3)
            line = [r, *its, None]
            for w in (r, *its):
                w.bind('<Button-1>', lambda e, line=line: line[-1] and self.pick(line[-1]))
            self.lines.append(line)

        end = tk.Frame(self.frame, bg=BG)
        end.pack(fill='both', expand=True, pady=(8, 0))
        end.columnconfigure(0, weight=3, uniform='e')
        end.columnconfigure(1, weight=2, uniform='e')
        end.rowconfigure(0, weight=1)
        g = theme.card(end, padx=16, pady=10)
        g.grid(row=0, column=0, sticky='nsew', padx=(0, 4))
        h = tk.Frame(g, bg=CARD)
        h.pack(fill='x')
        tk.Label(h, text='1 Divine', bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold')).pack(side='left')
        self.moved = tk.Label(h, bg=CARD, font=(FONT, 12, 'bold'))
        self.moved.pack(side='left', padx=10)
        self.span, self.each, self.picks = 7, 'chaos', []
        for text, what, value in [(k, 'span', v) for k, v in reversed(SPANS.items())] + [('เป็น ex', 'each', 'exalted'), ('เป็น c', 'each', 'chaos')]:
            b = theme.Button(h, text=text, command=lambda what=what, value=value: (setattr(self, what, value), self.chart()), size=10, pady=3, padx=11, bold=False)
            b.pack(side='right', padx=((14 if what == 'span' and value == 1 else 4), 0))
            self.picks.append((b, what, value))
        self.plot = tk.Canvas(g, bg=CARD, highlightthickness=0, height=90)
        self.plot.pack(fill='both', expand=True, pady=(6, 0))
        self.plot.bind('<Configure>', lambda e: self.chart())
        self.plot.bind('<Motion>', self.point)
        self.plot.bind('<Leave>', lambda e: self.plot.delete('point'))
        self.spots = []

        k = theme.card(end, padx=16, pady=10)
        k.grid(row=0, column=1, sticky='nsew', padx=(4, 0))
        h = tk.Frame(k, bg=CARD)
        h.pack(fill='x')
        tk.Label(h, text='ควรเก็บเงินเป็นอะไร', bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold')).pack(side='left')
        theme.help(h, 'วัดว่าเงินแต่ละหน่วย "ซื้อของได้มากขึ้นหรือน้อยลง" เทียบกับของ 100 อย่างที่ซื้อขายกันมากที่สุด\n\n+10% = ซื้อของได้มากกว่าเดิม 10%\n\nดูจากที่ผ่านมาเท่านั้น ไม่ใช่การทำนาย แพตช์หรือข่าวใหม่ทำให้เรทกลับทางได้')
        self.keep = tk.Label(k, bg=CARD, fg=GOLD, font=(FONT, 17, 'bold'), anchor='w', justify='left')
        self.keep.pack(fill='x', pady=(2, 0))
        self.why = tk.Label(k, bg=CARD, fg=TEXT, font=(FONT, 11), anchor='w', justify='left', wraplength=500)
        self.why.pack(fill='x')
        k.bind('<Configure>', lambda e: self.why.configure(wraplength=max(200, e.width - 40)), add='+')
        t = tk.Frame(k, bg=CARD)
        t.pack(fill='x', pady=(6, 0))
        self.real = []
        for c, text in enumerate(('ซื้อของได้', '24 ชม.', '3 วัน', '7 วัน', 'ในคลัง')):
            t.columnconfigure(c, weight=1, uniform='r')
            tk.Label(t, text=text, bg=CARD, fg=DIM, font=(FONT, 10)).grid(row=0, column=c, sticky='w' if not c else 'e')
        for i, n in enumerate(rates.UNITS, 1):
            tk.Label(t, text=n.removesuffix(' Orb'), bg=CARD, fg=TEXT, font=(FONT, 12, 'bold')).grid(row=i, column=0, sticky='w')
            its = [tk.Label(t, bg=CARD, fg=DIM, font=(FONT, 12, 'bold')) for _ in range(4)]
            for c, w in enumerate(its, 1):
                w.grid(row=i, column=c, sticky='e')
            self.real.append((n, its))

    # ---- the worth of a divine, and what to keep

    def chart(self):
        for b, what, value in self.picks:
            on = getattr(self, what) == value
            b.configure(bg=ON if on else SOFT, fg='#ffffff' if on else DIM)
        c, unit = self.plot, 'c' if self.each == 'chaos' else 'ex'
        c.delete('all')
        self.spots = []
        w, h = c.winfo_width(), c.winfo_height()
        its = self.book.line(self.span * rates.DAY, self.each) if self.book else []
        if w < 50 or h < 40:
            return
        if len(its) < 2:
            self.moved.configure(text='')
            c.create_text(w / 2, h / 2, text='กำลังเก็บเรท กราฟจะขึ้นเมื่อมีข้อมูลพอ', fill=DIM, font=(FONT, 11))
            return
        t0, t1, low, high = its[0][0], its[-1][0], min(v for _, v in its), max(v for _, v in its)
        rise = its[-1][1] / its[0][1] - 1
        hours = (t1 - t0) / 3600
        self.moved.configure(text=f'{number(its[-1][1])} {unit}   {"▲" if rise >= 0 else "▼"} {abs(rise):.0%} ' + (f'ใน {hours:.0f} ชม.' if hours < 47 else f'ใน {hours / 24:.0f} วัน'), fg=GREEN if rise >= 0 else RED)
        room = (high - low or high * .1) * .12
        low, high = low - room, high + room
        left, right, top, foot = 8, w - 58, 8, h - 22
        x = lambda t: left + (right - left) * (t - t0) / ((t1 - t0) or 1)
        y = lambda v: foot - (foot - top) * (v - low) / (high - low)
        for i in range(3):
            v = low + (high - low) * (i + .5) / 3
            c.create_line(left, y(v), right, y(v), fill=theme.EDGE)
            c.create_text(right + 8, y(v), text=f'{v:,.0f}' if high - low > 20 else f'{v:.1f}' if high - low > .5 else number(v), fill=DIM, font=(FONT, 9), anchor='w')
        many = 4 if w < 700 else 6
        for i in range(many + 1):
            t = t0 + (t1 - t0) * i / many
            c.create_text(x(t), h - 9, text=time.strftime('%H:%M' if hours < 47 else '%d/%m', time.localtime(t)), fill=DIM, font=(FONT, 9), anchor='w' if not i else 'e' if i == many else 'center')
        spots = [(x(t), y(v)) for t, v in its]
        c.create_polygon([(spots[0][0], foot), *spots, (spots[-1][0], foot)], fill=SOFT, outline='')
        c.create_line(spots, fill=GOLD, width=2.5, joinstyle='round')
        a, b = spots[-1]
        c.create_oval(a - 4, b - 4, a + 4, b + 4, fill=GOLD, outline='')
        self.spots = [(p, q, t, v) for (p, q), (t, v) in zip(spots, its)]

    def point(self, e):
        c = self.plot
        c.delete('point')
        if not self.spots:
            return
        a, b, t, v = min(self.spots, key=lambda p: abs(p[0] - e.x))
        c.create_oval(a - 5, b - 5, a + 5, b + 5, fill=TEXT, outline='', tags='point')
        side = a > c.winfo_width() / 2
        k = c.create_text(a + (-12 if side else 12), max(16, b - 14), text=f'{time.strftime("%d/%m %H:%M", time.localtime(t))}   {number(v)} {"c" if self.each == "chaos" else "ex"}', fill=TEXT, font=(FONT, 11, 'bold'), anchor='e' if side else 'w', tags='point')
        x0, y0, x1, y1 = c.bbox(k)
        c.create_rectangle(x0 - 6, y0 - 2, x1 + 6, y1 + 2, fill=BG, outline=theme.EDGE, tags='point')
        c.tag_raise(k)

    def advice(self):
        book = self.book
        day, three, week = [book.kept(n) if book else {} for n in (1, 3, 7)]
        have = self.held()
        for n, (a, b, c, own) in self.real:
            for w, of in ((a, day), (b, three), (c, week)):
                v = of.get(n)
                w.configure(text='–' if v is None else signed(v), fg=DIM if v is None or abs(v) < .01 else GREEN if v > 0 else RED)
            own.configure(text=f'{have[n]:,}' if have.get(n) else '–', fg=TEXT if have.get(n) else DIM)
        kind, its = rates.advise(week, day)
        short = [n.removesuffix(' Orb') for n in its]
        worst = min(week, key=week.get) if week else None
        if kind == 'one':
            head, why = f'เก็บเป็น {short[0]}', f'7 วันซื้อของได้ {signed(week[its[0]])} ดีสุดใน 3 หน่วย' + (' และ 24 ชม. ล่าสุดก็ยังดีสุด' if day[its[0]] == max(day.values()) else ' ส่วน 24 ชม. ล่าสุดต่างกันนิดเดียว')
        elif kind == 'half':
            head, why = f'แบ่งครึ่ง {short[0]} กับ {short[1]}', f'7 วัน {short[0]} ดีสุด ({signed(week[its[0]])}) แต่ 24 ชม. ล่าสุด {short[1]} ดีกว่า ({signed(day[its[1]])} เทียบกับ {signed(day[its[0]])}) ยังไม่ชัดว่ากลับทางจริง'
        elif kind == 'any':
            head, why = 'หน่วยไหนก็ได้', 'ช่วงนี้ต่างกันไม่ถึง 5% เก็บหน่วยที่จะใช้ซื้อของ'
        else:
            head, why = 'รอข้อมูลเรท', 'จะขึ้นหลังโหลดราคาเสร็จ'
        if kind in ('one', 'half') and worst not in its and week[worst] < -rates.CLOSE:
            why += f' · เลี่ยง {worst.removesuffix(" Orb")} ({signed(week[worst])})'
        self.keep.configure(text=head, fg=DIM if kind == 'none' else GOLD)
        self.why.configure(text=why)

    # ---- small helpers

    def name(self, n):
        return self.thai.get(n, n)

    def unit(self, n):
        return SHORT.get(n) or self.name(n)

    def picture(self, name, size, back):
        key = name, size, back
        if not self.kept.get(key):
            self.kept[key] = self.art.get(self.pictures.get(name), size, size, back)
        return self.kept[key]

    def value(self):
        return read(self.amount.get())[0] or 0

    def save(self):
        self.save_settings(convert={'pair': self.pair, 'pins': self.pins, 'amount': number(self.value()).replace(',', '') if self.value() else '100'})

    # ---- what the player does

    def typed(self):
        n, unit = read(self.amount.get())
        if unit and unit != self.pair[0] and unit in self.worth:        # 100c says what it is
            self.pair = [unit, self.pair[0] if unit == self.pair[1] else self.pair[1]]
            self.names()
        self.count()

    def choose(self, side):
        """Which of the two the list changes"""
        self.side = side
        self.names()

    def pick(self, name):
        if name == self.pair[1 - self.side]:
            self.pair.reverse()
        else:
            self.pair[self.side] = name
        self.plain()
        self.all()

    def use(self, pair):
        self.pair, self.side = list(pair), 1
        self.plain()
        self.all()

    def plain(self):
        """Without a unit behind the amount, which would go against the pair that was picked"""
        n, unit = read(self.amount.get())
        if unit:
            self.amount.set(number(n).replace(',', ''))

    def turn(self):
        """The other way round, with the result as the new amount"""
        n = self.value() * self.factor()
        self.pair.reverse()
        self.amount.set(number(n).replace(',', '') if n else '1')
        self.all()

    def pin(self):
        self.pins = [p for p in self.pins if p != self.pair] if self.pair in self.pins else (self.pins + [list(self.pair)])[-PINS:]
        self.save()
        self.shortcuts()

    def fresh(self):
        self.renew.configure(text='กำลังอัปเดต...' if self.again() else 'เพิ่งอัปเดต รอ 1 นาที', state='disabled')
        self.frame.after(4000, lambda: self.renew.configure(text='อัปเดตเรท', state='normal'))

    # ---- drawing

    def show(self):
        self.worth = {k: v for k, v in self.all_prices().items() if v and v > 0}
        for i, n in enumerate(self.pair):       # of another league, or from an old file
            if self.worth and n not in self.worth:
                self.pair = list(PAIRS[0])
        try:
            at = self.when()
        except OSError:
            at = None
        self.age.configure(text='เรทเมื่อ ' + time.strftime('%d/%m %H:%M', time.localtime(at)) if at and self.worth else 'รอโหลดเรท')
        self.all()
        self.chart()
        self.advice()

    def all(self):
        self.names()
        self.shortcuts()
        self.count()
        if self.worth:
            self.save()

    def factor(self):
        a, b = (self.worth.get(n) for n in self.pair)
        return a / b if a and b else 0

    def names(self):
        for i, b in enumerate(self.sides):
            b.configure(text=f'{self.name(self.pair[i])}  ▾', edge=None)
            b.edge = ACCENT if i == self.side else None
            b.drawn = None
            b.paint()
        self.asks.configure(text='เลือกเงินที่มี' if self.side == 0 else 'เลือกเงินที่อยากได้')

    def shortcuts(self):
        for c in self.quick.winfo_children():
            c.destroy()
        tk.Label(self.quick, text='ทางลัด', bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold')).pack(side='left', padx=(0, 12))
        for p in PAIRS + [p for p in self.pins if p not in PAIRS]:
            on = p == self.pair
            theme.Button(self.quick, text=f'{self.short(p[0])} → {self.short(p[1])}', command=lambda p=p: self.use(p), size=12, pady=6, padx=15, bg=ON if on else SOFT, fg='#ffffff' if on else TEXT).pack(side='left', padx=(0, 6))
        if self.pair not in PAIRS:
            theme.Button(self.quick, text='เอาคู่นี้ออก' if self.pair in self.pins else '★ ปักคู่นี้', command=self.pin, size=11, pady=6, padx=13, bg=CARD, fg=GOLD, edge=GOLD).pack(side='right')
        theme.settle(self.quick)

    def short(self, n):
        t = self.unit(n)
        return t if len(t) < 17 else t[:16] + '…'

    def count(self):
        """All numbers, after each key"""
        n, k, (a, b) = self.value(), self.factor(), self.pair
        good = read(self.amount.get())[0] is not None
        self.result.configure(text='= ' + number(n * k) if k and good else '–')
        self.box.configure(fg=GOLD if good or not self.amount.get().strip() else RED)
        said, colour = '', TEXT
        if not self.worth:
            said = 'รอโหลดเรท'
        elif not good and self.amount.get().strip():
            said, colour = 'พิมพ์ตัวเลข เช่น 100 หรือ 100c, 2.5dv, 300ex', RED
        elif k and n:
            got, left = whole(n, self.worth[a], self.worth[b])
            if k < 1 and got:
                said = f'แลกเต็มใบได้ {got:,} {self.unit(b)}' + (f' เหลือ {number(round(left, 1))} {self.unit(a)}' if left >= .05 else ' พอดี')
                colour = GREEN
            elif k < 1:
                said = f'ยังไม่พอ 1 {self.unit(b)} ขาดอีก {number(round(1 / k - n, 1))} {self.unit(a)}'
        self.exact.configure(text=said, fg=colour)
        self.rate.configure(text=f'1 {self.unit(a)} = {number(k)} {self.unit(b)}   ·   1 {self.unit(b)} = {number(1 / k)} {self.unit(a)}' if k else '')
        self.title.configure(text=f'{self.short(a)} → {self.short(b)}')
        for step, x, y in self.table:
            x.configure(text=f'{step:,} {SHORT.get(a, "")}'.strip())
            y.configure(text=f'{number(step * k)} {SHORT.get(b, "")}'.strip() if k else '–')
        self.fill_list()

    def fill_list(self):
        said = self.find.get().strip().lower()
        if said:
            its = [n for n in self.worth if said in n.lower() or said in self.name(n).lower()]
            its.sort(key=lambda n: (UNITS.get(said) != n, n not in FIRST, not (n.lower().startswith(said) or self.name(n).lower().startswith(said)), -self.worth[n]))
        else:
            its = [n for n in FIRST if n in self.worth]
        have = self.value() * self.worth.get(self.pair[0], 0)
        for i, line in enumerate(self.lines):
            r, art, name, much, each, was = line
            n = its[i] if i < len(its) else None
            line[-1] = n
            if not n:
                r.pack_forget()
                continue
            picked = n in self.pair
            p = self.picture(n, 28, CARD)
            art.configure(image=p or '')
            t = self.name(n)
            name.configure(text=(t if len(t) < 40 else t[:39] + '…'), fg=ACCENT if picked else TEXT, font=(FONT, 12, 'bold' if picked else 'normal'))
            much.configure(text='= ' + number(have / self.worth[n]))
            each.configure(text=f'{number(self.worth[n])}c' if self.worth[n] >= 1 or 'Exalted Orb' not in self.worth else f'{number(self.worth[n] / self.worth["Exalted Orb"])}ex')
            if not r.winfo_manager():
                r.pack(fill='x')
        self.none.pack_forget()
        if self.worth and not its:
            self.none.configure(text='ไม่พบชื่อนี้ในรายการราคา')
            self.none.pack(fill='x')
        elif len(its) > ROWS:
            self.none.configure(text=f'มีอีก {len(its) - ROWS} รายการ พิมพ์ชื่อเพิ่มเพื่อกรอง' if said else 'พิมพ์ชื่อเพื่อหาอย่างอื่น เช่น Omen, Rune, Essence')
            self.none.pack(fill='x')
