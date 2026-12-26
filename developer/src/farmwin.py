"""The page "what to farm": one card for every content. The numbers come from farm.py."""
import time
import tkinter as tk
import webbrowser
from tkinter import ttk

import farm
import runwin
import theme
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

COLUMNS = 3     # of cards in the list
TIPS = 440      # width of the tips on the start page
SORT = {'กำไรตามไกด์': 'rate', 'ราคากำลังขึ้น': 'trend', 'ซื้อขายเยอะ (ขายง่าย)': 'trade', 'ที่ฉันได้จริง': 'mine'}


class Page:
    def __init__(self, frame, price_text, thai, settings, save_settings, prices=dict, art=None, pictures=None, labels=dict, rates=None):
        """prices: () -> {English name: chaos}; art: art.Art; pictures: {English name: path}; labels: () -> for mapper.Spec.regex(); rates: () -> {'divine': chaos, 'exalted': chaos}"""
        self.settings, self.rates, self.counting = settings, rates or (lambda: {'divine': 25, 'exalted': .1}), True
        self.labels, self.on_open, self.rounds = labels, None, runwin.Rounds(self)      # on_open: brings this page to the front
        self.art, self.pictures = art, pictures or {}
        self.prices, self.reading = prices, None        # content whose guide is open
        self.frame, self.text_of, self.thai, self.save_settings = frame, price_text, thai, save_settings
        self.data, self.mine, self.divine = None, farm.Mine(), 0
        saved = settings()
        top = self.top = theme.card(frame, padx=14, pady=8)
        top.pack(fill='x', pady=(0, 8))
        self.pick = tk.Label(top, bg=CARD, fg=GOLD, font=(FONT, 16, 'bold'), anchor='w', justify='left', wraplength=940)
        self.pick.pack(fill='x')
        self.why = tk.Label(top, bg=CARD, fg=TEXT, font=(FONT, 10), anchor='w', justify='left', wraplength=940)
        self.why.pack(fill='x')
        row = self.filters = tk.Frame(top, bg=CARD)
        side = tk.Frame(top, bg=CARD)
        side.pack(side='right', before=self.pick)
        theme.Button(side, text='ตัวกรอง', command=self.filter, size=11, pady=5, bg=SOFT, fg=TEXT).pack(side='right')
        self.boxes = {}
        for key, name, values, width in (('farm_hard', 'ความยาก', farm.HARD, 10), ('farm_cost', 'ทุน', farm.BUDGET, 18), ('farm_sort', 'เรียงตาม', SORT, 20)):
            tk.Label(row, text=name, bg=CARD, fg=DIM, font=(FONT, 10)).pack(side='left', padx=(0, 6))
            b = self.boxes[key] = ttk.Combobox(row, state='readonly', values=list(values), width=width, font=(FONT, 10))
            b.set(saved.get(key) if saved.get(key) in values else next(iter(values)))
            b.pack(side='left', padx=(0, 16))
            b.bind('<<ComboboxSelected>>', self.change)
        theme.Button(row, text='ดูตัวเลขสดบนเว็บ', command=lambda: webbrowser.open(farm.LIVE), size=9, pady=3, bg=SOFT, fg=TEXT, bold=False).pack(side='right')
        self.stage = theme.Stage(frame)
        self.stage.pack(fill='both', expand=True)
        self.told = None        # line about the record that goes by itself
        self.blank, self.was = [], None       # labels that wait for their picture; what the stage shows
        self.foot = tk.Label(frame, bg=BG, fg=DIM, font=(FONT, 9), anchor='w', justify='left', wraplength=980)
        self.foot.pack(fill='x', pady=(4, 0))
        self.show()

    def filter(self):
        if self.filters.winfo_ismapped():
            self.filters.pack_forget()
        else:
            self.filters.pack(side='bottom', fill='x', pady=(8, 0), before=self.filters.master.winfo_children()[-1])

    def picture(self, parent, name, size):
        """Label with the picture of an item, empty until it is there."""
        p = self.art.get(self.pictures.get(name), size, size, CARD) if self.art else None
        w = tk.Label(parent, bg=CARD, bd=0, **({'image': p} if p else {'text': '', 'width': max(1, size // 9)}))
        w.picture = p
        if not p and self.art and self.pictures.get(name):
            self.blank.append((w, name, size))
        return w

    def fill(self):
        """Pictures that came go to their place; the page stays as it is."""
        wait, self.blank = self.blank, []
        for w, name, size in wait:
            if w.winfo_exists():
                p = self.art.get(self.pictures.get(name), size, size, CARD)
                if p:
                    w.picture = p
                    w.configure(image=p, width=size)
                else:
                    self.blank.append((w, name, size))

    def change(self, _=None):
        for b in self.boxes.values():
            b.selection_clear()
        self.save_settings(**{k: b.get() for k, b in self.boxes.items()})
        self.show()

    def update(self, data, divine):
        self.data, self.divine = data, divine
        self.mine.learn(data)
        self.show()

    def got(self, name, chaos):
        """Something new in the bag."""
        self.mine.add(name, chaos)
        if self.boxes['farm_sort'].get() == 'ที่ฉันได้จริง':
            self.show()

    def show(self):
        pick = {k: b.get() for k, b in self.boxes.items()}
        ranked = farm.rank(self.data, farm.HARD[pick['farm_hard']], farm.BUDGET[pick['farm_cost']], SORT[pick['farm_sort']], self.mine)
        self.rows = self.stage.fresh()
        for i in range(COLUMNS):
            self.rows.columnconfigure(i, weight=0 if self.reading else 1, uniform='' if self.reading else 'cards')
        if not self.reading:
            self.by_itself()
        for i, (c, trend, _, _, fits) in enumerate(ranked if not self.reading else ()):
            self.card(i, c, trend, fits)
        if self.reading:
            (self.rounds.draw if self.counting == 'run' else self.count)(self.reading)
        # only the list needs the filters and the sources: more room for the rest
        if self.reading:
            self.top.pack_forget()
            self.foot.pack_forget()
        elif not self.top.winfo_manager():
            self.top.pack(fill='x', pady=(0, 8), before=self.stage)
            self.foot.pack(fill='x', pady=(4, 0))
        first = next((r for r in ranked if r[4]), None)
        if first:
            c, trend, trade, _, _ = first
            self.pick.configure(text=f'ตอนนี้น่าลอง: {c.name}')
            why = {'กำไรตามไกด์': f'คนที่จดสถิติวัดได้ราว {c.rate} div/ชม. ({farm.SOURCE_DATE})' if c.rate else 'ยังไม่มีคนวัดกำไรไว้', 'ราคากำลังขึ้น': 'ราคาของกลุ่มนี้ขึ้นมากที่สุดในรอบ 7 วัน',
                   'ซื้อขายเยอะ (ขายง่าย)': 'ของกลุ่มนี้มีการซื้อขายมากที่สุด', 'ที่ฉันได้จริง': 'ทำเงินให้คุณมากที่สุดเท่าที่บันทึกไว้'}[pick['farm_sort']]
            if trend is not None:
                why += f' · ราคาของที่ดรอป {trend:+.0f}% ใน 7 วัน' + (' ⚠ กำลังลง ระวังกำไรจริงต่ำกว่าไกด์' if trend < -15 else '')
            self.why.configure(text=why)
        else:
            self.pick.configure(text='ไม่มี content ที่เข้าเงื่อนไข')
            self.why.configure(text='ลองเพิ่มระดับความยากหรือทุนที่รับได้')
        when = time.strftime('%d/%m %H:%M', time.localtime(self.data['time'])) if self.data and self.data['time'] else 'ยังไม่มี'
        self.foot.configure(text=f'กำไรคือตัวเลขของคนทำไกด์ ({farm.SOURCE} {farm.SOURCE_DATE}) คุณอาจได้น้อยกว่ามาก · ▲▼ ราคาของที่ดรอปใน 7 วัน จาก poe.ninja ({when})')
        now = self.reading and self.reading.key, self.counting
        self.stage.done(now == self.was)
        self.was = now

    def read(self, c, counting=True):
        """c: the farm whose start page opens, None for the list; counting: 'run' for the map in progress"""
        self.reading, self.counting = c, counting
        self.show()

    tip = 'steps'       # part of the guide that the start page shows

    def pick_tip(self, key):
        self.tip = key
        self.show()

    def tips(self, parent, c):
        """The guide of a farm in short, beside its costs."""
        who, ready, steps, sell, bad, link = farm.GUIDES[c.key]
        f = theme.card(parent, padx=14, pady=10)
        f.pack(fill='x')
        top = tk.Frame(f, bg=CARD)
        top.pack(fill='x', pady=(0, 6))
        for key, text in (('steps', 'วิธีฟาร์ม'), ('ready', 'เตรียมครั้งแรก'), ('sell', 'ของที่ควรเก็บ')):
            on = key == self.tip
            theme.Button(top, text=text, command=lambda key=key: self.pick_tip(key), size=11, pady=5, padx=10, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 4))

        def lines(its, colour=TEXT, mark='•', numbered=False):
            for i, l in enumerate(its, 1):
                r = tk.Frame(f, bg=CARD)
                r.pack(fill='x', pady=2)
                tk.Label(r, text=f'{i}.' if numbered else mark, bg=CARD, fg=GOLD if numbered else DIM, font=(FONT, 12, 'bold'), width=2, anchor='nw').pack(side='left', anchor='n')
                tk.Label(r, text=l, bg=CARD, fg=colour, font=(FONT, 12), justify='left', anchor='w', wraplength=TIPS - 70).pack(side='left', fill='x')
        if self.tip == 'steps':
            lines(steps, numbered=True)
            tk.Label(f, text='ระวัง', bg=CARD, fg=RED, font=(FONT, 12, 'bold')).pack(anchor='w', pady=(8, 2))
            lines(bad, '#ffb3c2', '⚠')
        elif self.tip == 'ready':
            lines(('เหมาะกับ: ' + who, *ready))
        else:
            prices, change = self.prices(), {i['name']: i['change'] for items in (self.data or {'items': {}})['items'].values() for i in items}
            for n in sell:
                r = tk.Frame(f, bg=CARD)
                r.pack(fill='x', pady=2)
                self.picture(r, n, 28).pack(side='left', padx=(0, 6))
                tk.Label(r, text=runwin.cut(self.thai.get(n, n), 26), bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='left')
                c7 = change.get(n)
                tk.Label(r, text=f'{c7:+.0f}%' if c7 is not None else '', bg=CARD, fg=GREEN if c7 and c7 > 0 else RED, font=(FONT, 11), width=6, anchor='e').pack(side='right')
                tk.Label(r, text=self.text_of(prices[n]) if n in prices else '–', bg=CARD, fg=GOLD if n in prices else DIM, font=(FONT, 12, 'bold')).pack(side='right')
            tk.Label(f, text='% คือราคาที่เปลี่ยนใน 7 วัน', bg=CARD, fg=DIM, font=(FONT, 10)).pack(anchor='w', pady=(4, 0))
        theme.Button(f, text='อ่านไกด์เต็ม ↗', command=lambda: webbrowser.open(link), size=11, pady=4, bg=SOFT, fg=TEXT, bold=False).pack(anchor='w', pady=(8, 0))

    def start_button(self, parent, c, size):
        now = self.rounds.now
        mine = now and now['farm'] == c.key
        return theme.Button(parent, text='กำลังฟาร์ม' if mine else '▶ เริ่มฟาร์ม', command=self.rounds.open if mine else lambda: self.read(c), size=size, pady=6, padx=12, bg='#2f7d5f' if mine else theme.ON)

    def price(self, b):
        """Chaos for one: what the player noted from the trade site, else the exchange price."""
        noted = self.settings().get('noted', {}).get(b.key)
        return noted['chaos'] if noted else self.prices().get(b.item)

    def level(self, c):
        """The set of the farm: cheap, middle or expensive."""
        l = self.settings().get('sets', {}).get(c.key)
        return l if l in farm.LEVELS else farm.GUIDE.get(c.key, 'กลาง')

    def things(self, c, level=None):
        return farm.sets(c.key)[level or self.level(c)]

    def own(self, c, level=None):
        """{Buy.key: pieces a map} that the player changed"""
        return self.settings().get('used', {}).get(f'{c.key}/{level or self.level(c)}', {})

    def pick_set(self, c, level):
        self.save_settings(sets={**self.settings().get('sets', {}), c.key: level})
        self.show()

    def set_buttons(self, parent, c, size):
        """The three sets with what a map costs."""
        w = tk.Frame(parent, bg=parent['bg'])
        for l in farm.LEVELS:
            _, each, missing = farm.costs(self.things(c, l), 1, self.price, self.own(c, l))
            on = l == self.level(c)
            price = f'~{self.text_of(each)}' + ('+' if missing else '') if each else 'ยังไม่มีราคา' if missing else '0c'
            theme.Button(w, text=f'{l}   {price}/แมพ' if each or not missing else f'{l}   {price}', command=lambda l=l: self.pick_set(c, l), size=size, pady=6, padx=14, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        return w

    def note(self, b, chaos, offers=0):
        noted = dict(self.settings().get('noted', {}))
        if chaos is None:
            noted.pop(b.key, None)
        else:
            noted[b.key] = {'chaos': chaos, 'time': time.time(), 'offers': offers}
        self.save_settings(noted=noted)

    def count(self, c):
        """What a map costs with the chosen set, and the start."""
        things, own = self.things(c), self.own(c)
        league = (self.data or {}).get('league') or 'Conquerors of Wraeclast'
        bar = tk.Frame(self.rows, bg=BG)
        bar.pack(fill='x', pady=(0, 6))
        theme.Button(bar, text='← กลับ', command=lambda: self.read(None), size=10, pady=4, bg=SOFT, fg=TEXT).pack(side='left')
        tk.Label(bar, text='เริ่มฟาร์ม ' + c.name, bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left', padx=12)
        facts = ([f'~{c.rate} div/ชม. ตามไกด์'] if c.rate else []) + ([f'ความยาก {c.hard}/5'] if c.hard else [])
        tk.Label(bar, text=' · '.join(facts), bg=BG, fg=DIM, font=(FONT, 12)).pack(side='right')
        body = tk.Frame(self.rows, bg=BG)
        body.pack(fill='both', expand=True)
        body.columnconfigure(0, weight=1)
        body.columnconfigure(1, minsize=TIPS)
        left, right = tk.Frame(body, bg=BG), tk.Frame(body, bg=BG)
        left.grid(row=0, column=0, sticky='new', padx=(0, 8))
        right.grid(row=0, column=1, sticky='new')
        self.tips(right, c)
        _, each, missing = farm.costs(things, 1, self.price, own)
        if things:
            tk.Label(left, text='1. เลือกชุดตามงบ', bg=BG, fg=ACCENT, font=(FONT, 14, 'bold')).pack(anchor='w', pady=(2, 4))
            w = self.set_buttons(left, c, 13)
            w.pack(anchor='w')
            guide = farm.GUIDE.get(c.key, 'แพง')
            tk.Label(w, text=f'ชุด{guide}มาจากไกด์ · อีกสองชุดจัดเพิ่มให้', bg=BG, fg=DIM, font=(FONT, 11)).pack(side='left', padx=8)
        more = '+' if missing else ''
        cells = [(self.text_of(each) + more if each or not missing else '–', 'ต้นทุนต่อ 1 แมพ', GOLD)]
        if c.key in farm.PACE:
            pace, guide = farm.PACE[c.key]
            cells.append((self.text_of(each * pace) + more if each else '–', f'ต้นทุนต่อชั่วโมง (~{pace:.0f} แมพ)', TEXT))
            if not missing and self.things(c) is farm.SHOP[c.key]:      # the guide measured its own set only
                rest = c.rate - (each / self.rates()['divine'] - guide) * pace
                cells.append((f'~{rest:.0f} div/ชม.', 'กำไรตามไกด์ เมื่อใช้ต้นทุนคุณ', GREEN if rest > 0 else RED))
        top = theme.card(left, padx=14, pady=3)
        top.pack(fill='x', pady=8)
        for i, (big, small, colour) in enumerate(cells):
            top.columnconfigure(i, weight=1, uniform='c')
            tk.Label(top, text=big, bg=CARD, fg=colour, font=(FONT, 18, 'bold')).grid(row=0, column=i)
            tk.Label(top, text=small, bg=CARD, fg=DIM, font=(FONT, 11)).grid(row=1, column=i)

        tk.Label(left, text='2. ใส่ราคาของที่ใช้', bg=BG, fg=ACCENT, font=(FONT, 14, 'bold')).pack(anchor='w', pady=(0, 4))
        f = theme.card(left, padx=14, pady=8)
        f.pack(fill='x')
        for i, (name, w) in enumerate((('', 44), ('ของ', 230), ('ใช้ต่อแมพ', 85), ('ราคาต่อชิ้น', 165), ('ต่อแมพ', 85), ('', 0), ('', 0), ('', 0), ('', 0))):
            f.columnconfigure(i, minsize=w, weight=1 if i == 1 else 0)
            tk.Label(f, text=name, bg=CARD, fg=ACCENT, font=(FONT, 11, 'bold')).grid(row=0, column=i, sticky='w', pady=(0, 4))
        def slot(row, column, width):
            """A box of a set size, so that every row has its things at the same place whatever is in them"""
            w = tk.Frame(f, bg=CARD, width=width, height=32)
            w.pack_propagate(False)
            w.grid(row=row, column=column, sticky='nw', padx=(0, 4), pady=(5, 0))
            return w
        noted = self.settings().get('noted', {})
        for r, b in enumerate(things, 1):
            p, used = self.price(b), own.get(b.key, b.each)
            f.rowconfigure(r, minsize=60)
            self.picture(f, b.item, 34).grid(row=r, column=0, sticky='nw', pady=(8, 0))
            w = tk.Frame(f, bg=CARD)
            w.grid(row=r, column=1, sticky='nw', pady=(5, 0))
            tk.Label(w, text=self.thai.get(b.item, b.item), bg=CARD, fg=TEXT if used else DIM, font=(FONT, 12, 'bold')).pack(anchor='w')
            tk.Label(w, text=f'{b.amount} · {b.why}', bg=CARD, fg=DIM, font=(FONT, 11), justify='left', wraplength=300).pack(anchor='w')
            # a typed price may already be the share of one map; one from the trade site is always for the whole piece
            if 'Tablet' in b.item and b.each and used >= 2 * b.each and noted.get(b.key, {}).get('offers'):
                theme.Button(w, text=f'⚠ ราคาจากเว็บเป็นราคาทั้งแผ่น กดหารเป็น {b.each:.3g}', command=lambda b=b, used=used: self.set_used(c, b, str(b.each), used), size=10, pady=1, padx=6, bg=SOFT, fg=RED, bold=False).pack(anchor='w')
            u = entry(slot(r, 2, 62), f'{used:.3g}', 6)
            u.pack(fill='both', expand=True)
            for event in ('<Return>', '<FocusOut>'):
                u.bind(event, lambda _, b=b, u=u, used=used: self.set_used(c, b, u.get(), used))
            line = slot(r, 3, 150)
            value, unit = farm.split(p, self.rates())
            x = entry(line, value, 7)
            x.pack(side='left', fill='y')
            y = ttk.Combobox(line, state='readonly', values=list(farm.UNITS), width=4, font=(FONT, 11))
            y.set(unit)
            y.pack(side='left', fill='both', expand=True, padx=(4, 0))
            for event in ('<Return>', '<FocusOut>'):
                x.bind(event, lambda _, b=b, x=x, y=y, was=(value, unit): self.set_price(b, x.get(), y.get(), was))
            y.bind('<<ComboboxSelected>>', lambda _, b=b, x=x, y=y, was=(value, unit): self.set_price(b, x.get(), y.get(), was))
            k = noted.get(b.key)
            old = k and time.time() - k['time'] > 12 * 3600
            say = (('⚠ ' if old else '') + time.strftime('%d/%m %H:%M', time.localtime(k['time'])) + (f' จาก {k["offers"]} ประกาศ' if k.get('offers') else ' ใส่เอง')) if k else 'ราคากลาง (อัตโนมัติ)' if p is not None else 'ยังไม่มีราคา'
            tk.Label(f, text=say, bg=CARD, fg=RED if p is None or old else DIM, font=(FONT, 10)).grid(row=r, column=3, sticky='nw', pady=(38, 0))
            tk.Label(slot(r, 4, 80), text='ไม่นับ' if not used else self.text_of(p * used) if p is not None else '–', bg=CARD, fg=GOLD if used else DIM, font=(FONT, 12, 'bold')).pack(side='left')
            theme.Button(slot(r, 5, 68), text='เทรด ↗', command=lambda b=b: webbrowser.open(b.find(league)), size=11, pady=4, padx=4).pack(fill='x')
            theme.Button(slot(r, 6, 72), text='วางราคา', command=lambda b=b: self.paste(b), size=11, pady=4, padx=4, bg=SOFT, fg=TEXT, bold=False).pack(fill='x')
            w = slot(r, 7, 58)
            if b.spec:
                copy_button(w, 'regex', lambda b=b: b.spec.regex(self.labels()), done='✓', size=11, pady=4, padx=4).pack(fill='x')
            w = slot(r, 8, 26)
            if k:
                theme.Button(w, text='✕', command=lambda b=b: (self.note(b, None), self.show()), size=8, pady=3, padx=7, bg=SOFT, fg=RED).pack(side='left')
        self.said = tk.Label(left, bg=BG, fg=TEXT, font=(FONT, 12), justify='left', anchor='w', wraplength=930,
                             text='กด "เทรด ↗" → ในเว็บกด Ctrl+A, Ctrl+C → กลับมากด "วางราคา"   หรือพิมพ์ราคาเอง')
        self.said.pack(fill='x', pady=(8, 0))
        tk.Label(left, bg=BG, fg=DIM, font=(FONT, 11), justify='left', anchor='w', wraplength=930,
                 text='ของที่มีอยู่แล้วหรือเก็บเองได้ ใส่ 0 ในช่อง "ใช้ต่อแมพ" · แท็บเล็ตเฉลี่ยให้แล้ว (ปกติ 10 แมพ ยูนิค 5 แมพ)' + (' · คิดว่าครึ่งหนึ่งเป็นแมพทางผ่าน' if c.key == 'expedition' and self.level(c) == 'แพง' else '')).pack(fill='x')
        self.rounds.checklist(left, c, missing)

    def set_used(self, c, b, text, was):
        try:
            n = float(text.replace(',', '.'))
        except ValueError:
            return
        if 0 <= n <= 100 and f'{n:.3g}' != f'{was:.3g}':
            used = dict(self.settings().get('used', {}))
            k = f'{c.key}/{self.level(c)}'
            used[k] = {**used.get(k, {}), b.key: n}
            self.save_settings(used=used)
            self.show()

    def set_price(self, b, text, unit, was):
        try:
            n = float(text.replace(',', '.'))
        except ValueError:
            return
        if n > 0 and (text, unit) != was:
            self.note(b, n * (1 if unit == 'c' else self.rates()[farm.UNITS[unit]]))
            self.show()

    def paste(self, b):
        """Prices out of the page of the trade site that the player copied."""
        try:
            text = self.frame.clipboard_get()
        except tk.TclError:
            text = ''
        chaos, n = farm.read_prices(text, self.rates())
        if chaos is None:
            self.said.configure(text=f'อ่านราคาไม่ได้ (เจอ {n} ประกาศ ต้องมีอย่างน้อย 3) ลองรอให้ผลค้นหาขึ้นครบ แล้ว Ctrl+A, Ctrl+C ในหน้าเว็บอีกครั้ง หรือพิมพ์ราคาเอง', fg=RED)
            return
        self.note(b, chaos, n)
        self.show()
        self.said.configure(text=f'{self.thai.get(b.item, b.item)}: ใช้ราคากลางของ 10 ประกาศที่ถูกสุด = {self.text_of(chaos)} (อ่านได้ {n} ประกาศ)', fg=GREEN)

    def by_itself(self):
        """The record that needs no start: on or off, what it does, and what a map costs."""
        x = self.rounds
        f = theme.card(self.rows, padx=16, pady=7)
        f.grid(row=0, column=0, columnspan=COLUMNS, sticky='ew', pady=(0, 10))
        v = tk.BooleanVar(f, value=x.auto)
        theme.check(f, 'เล่นทั่วไป (บันทึกเอง)', v, lambda: x.set_auto(v.get()), size=13).pack(side='left')
        f.kept = v
        self.told = tk.Label(f, bg=CARD, font=(FONT, 12, 'bold'))
        self.told.pack(side='left', padx=14)
        theme.Button(f, text='ดูแมพนี้', command=lambda: x.now and x.open(), size=11, pady=4, padx=12, bg=SOFT, fg=TEXT).pack(side='right')
        theme.Button(f, text='สรุปทุกแมพ', command=x.show_play, size=11, pady=4, padx=12).pack(side='right', padx=6)
        tk.Label(f, text='c', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='right', padx=(4, 14))
        cost = self.settings().get('auto_cost') or 0
        e = entry(f, f'{cost:g}', 6)
        e.pack(side='right', ipady=3)
        for event in ('<Return>', '<FocusOut>'):
            e.bind(event, lambda _: x.set_cost(e.get()))
        tk.Label(f, text='ทุนต่อแมพ', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='right', padx=(0, 6))
        self.strip()

    def strip(self):
        if self.told and self.told.winfo_exists():
            text, colour = self.rounds.news()
            runwin.put(self.told, text, colour)

    def card(self, at, c, trend, fits):
        """One farm; everything else about it is on its start page. at: its number in the list"""
        ink = TEXT if fits else '#6b5f85'
        f = theme.card(self.rows, padx=16, pady=12)
        f.grid(row=1 + at // COLUMNS, column=at % COLUMNS, sticky='nsew', padx=(0 if at % COLUMNS == 0 else 5, 0 if at % COLUMNS == COLUMNS - 1 else 5), pady=(0, 10))
        top = tk.Frame(f, bg=CARD)
        top.pack(fill='x')
        self.picture(top, farm.ICON[c.key], 58).pack(side='left', padx=(0, 12))
        w = tk.Frame(top, bg=CARD)
        w.pack(side='left', fill='x')
        tk.Label(w, text=c.name, bg=CARD, fg=ink, font=(FONT, 16, 'bold')).pack(anchor='w')
        tk.Label(w, text=f'~{c.rate} div/ชม.' if c.rate else 'ยังไม่มีคนวัด', bg=CARD, fg=GOLD if c.rate and fits else DIM, font=(FONT, 14 if c.rate else 12, 'bold')).pack(anchor='w')
        facts = [('ความยาก', ('ง่าย', 'ง่าย', 'ปานกลาง', 'ยาก', 'ยากมาก')[c.hard - 1] if c.hard else '–', ink)]
        facts.append(('ราคาของ 7 วัน', f'{"▲" if trend > 0 else "▼"} {abs(trend):.0f}%' if trend is not None and abs(trend) > 3 else '–', DIM if trend is None or abs(trend) <= 3 or not fits else GREEN if trend > 0 else RED))
        n, net = self.rounds.average(c.key)
        facts.append((f'ของคุณ ({n} แมพ)' if n else 'ของคุณ', f'{self.rounds.signed(net)}/แมพ' if n else 'ยังไม่เคยวิ่ง', DIM if not n else GREEN if net >= 0 else RED))
        for name, value, colour in facts:
            r = tk.Frame(f, bg=CARD)
            r.pack(fill='x', pady=(8 if name == 'ความยาก' else 0, 0))
            tk.Label(r, text=name, bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left')
            tk.Label(r, text=value, bg=CARD, fg=colour, font=(FONT, 12, 'bold')).pack(side='right')
        self.start_button(f, c, 13).pack(fill='x', side='bottom', pady=(10, 0))

        def bind(w):        # a click on the card does the same as the button
            for x in (w, *w.winfo_children()):
                if not isinstance(x, theme.Button):
                    x.configure(cursor='hand2')
                    x.bind('<Button-1>', lambda e: self.rounds.open() if self.rounds.now and self.rounds.now['farm'] == c.key else self.read(c))
                    if x is not w:
                        bind(x)
        bind(f)


def copy_button(parent, text, get, done='คัดลอกแล้ว ✓', **k):
    """A button that puts get() in the clipboard and says so for a moment."""
    def go():
        parent.clipboard_clear()
        parent.clipboard_append(get())
        b.configure(text=done)
        b.after(1200, lambda: b.winfo_exists() and b.configure(text=text))
    b = theme.Button(parent, text=text, command=go, **{'size': 9, 'pady': 3, 'padx': 9, 'bg': SOFT, 'fg': TEXT, 'bold': False, **k})
    return b


def entry(parent, text, width):
    e = tk.Entry(parent, width=width, bg='#0a0710', fg=GOLD, insertbackground=GOLD, relief='flat', font=(FONT, 10), justify='center', highlightthickness=1, highlightbackground=theme.EDGE, highlightcolor=ACCENT)
    e.insert(0, text)
    return e
