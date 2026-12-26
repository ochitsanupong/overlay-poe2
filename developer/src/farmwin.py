"""The page "what to farm": one card for every content. The numbers come from farm.py."""
import time
import tkinter as tk
import webbrowser

import farm
import prices
import runwin
import theme
import trade
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

COLUMNS = 3     # of cards in the list
MAPS = (5, 10, 20, 30)      # to buy for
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
        theme.help(side, lambda: self.source, side='right', padx=(6, 0))
        theme.Button(side, text='ราคา Tablet', command=lambda: self.read(farm.TABLETS), size=11, pady=5, bg=SOFT, fg=TEXT).pack(side='right', padx=(6, 0))
        theme.Button(side, text='ตัวกรอง', command=self.filter, size=11, pady=5, bg=SOFT, fg=TEXT).pack(side='right')
        self.boxes = {}
        for key, name, values, width in (('farm_hard', 'ความยาก', farm.HARD, 10), ('farm_cost', 'ทุน', farm.BUDGET, 18), ('farm_sort', 'เรียงตาม', SORT, 20)):
            tk.Label(row, text=name, bg=CARD, fg=DIM, font=(FONT, 10)).pack(side='left', padx=(0, 6))
            b = self.boxes[key] = theme.Combobox(row, state='readonly', values=list(values), width=width, font=(FONT, 10))
            b.set(saved.get(key) if saved.get(key) in values else next(iter(values)))
            b.pack(side='left', padx=(0, 16))
            b.bind('<<ComboboxSelected>>', self.change)
        theme.Button(row, text='ดูตัวเลขสดบนเว็บ', command=lambda: webbrowser.open(farm.LIVE), size=9, pady=3, bg=SOFT, fg=TEXT, bold=False).pack(side='right')
        self.fields, self.takers = {}, []       # {(Buy.key, which): box} of the table; what takes over what was typed there
        if 'dose' not in saved:     # from before 2026.12.27.5
            noted = dict(saved.get('noted', {}))
            dose, ask = farm.moved(saved.get('used', {}), noted)
            save_settings(dose=dose, noted={k: {**v, 'ask': True} if k in ask else v for k, v in noted.items()})
        self.stage = theme.Stage(frame)
        self.stage.pack(fill='both', expand=True)
        self.told = None        # line about the record that goes by itself
        self.blank, self.was = [], None       # labels that wait for their picture; what the stage shows
        self.source, self.bought = '', set()        # where the numbers come from; (farm.STYLE or farm, set, Buy.key) that were bought
        self.show()

    def filter(self):
        if self.filters.winfo_ismapped():
            self.filters.pack_forget()
        else:
            self.filters.pack(side='bottom', fill='x', pady=(8, 0), before=self.filters.master.winfo_children()[-1])

    uniques = staticmethod(dict)        # gives {name of a unique item: address of its picture}

    def path(self, name):
        """(where the picture of an item is, whether it is a unique)"""
        found = self.pictures.get(name)
        url = None if found else self.uniques().get(name)
        return found or url, url is not None

    def picture(self, parent, name, size):
        """Label with the picture of an item, empty until it is there."""
        if name == farm.ICON['auto']:
            return tk.Label(parent, image=theme.badge(size, CARD), bg=CARD, bd=0)
        path, one = self.path(name)
        p = self.art.get(path, size, size, CARD, one) if self.art else None
        wait = not p and self.art and path
        if not p and one:
            p = theme.unique(size, CARD)
        w = tk.Label(parent, bg=CARD, bd=0, **({'image': p} if p else {'text': '', 'width': max(1, size // 9)}))
        w.picture = p
        if wait:
            self.blank.append((w, name, size))
        return w

    def fill(self):
        """Pictures that came go to their place; the page stays as it is."""
        wait, self.blank = self.blank, []
        for w, name, size in wait:
            if w.winfo_exists():
                p = self.art.get(*self.path(name)[:1], size, size, CARD, self.path(name)[1])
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
        self.take()
        pick = {k: b.get() for k, b in self.boxes.items()}
        ranked = farm.rank(self.data, farm.HARD[pick['farm_hard']], farm.BUDGET[pick['farm_cost']], SORT[pick['farm_sort']], self.mine)
        self.rows = self.stage.fresh()
        self.fields, self.takers = {}, []
        for i in range(COLUMNS):
            self.rows.columnconfigure(i, weight=0 if self.reading else 1, uniform='' if self.reading else 'cards')
        if not self.reading:
            self.by_itself()
        for i, (c, trend, _, _, fits) in enumerate(ranked if not self.reading else ()):
            self.card(i, c, trend, fits)
        if self.reading:
            (self.rounds.draw if self.counting == 'run' else self.tablets if self.reading is farm.TABLETS else self.count)(self.reading)
        # only the list needs the filters and the sources: more room for the rest
        if self.reading:
            self.top.pack_forget()
        elif not self.top.winfo_manager():
            self.top.pack(fill='x', pady=(0, 8), before=self.stage)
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
        self.source = (f'กำไรคือตัวเลขของคนทำไกด์ ({farm.SOURCE} {farm.SOURCE_DATE}) คุณอาจได้น้อยกว่ามาก\n\n▲▼ ราคาของที่ดรอปใน 7 วัน จาก poe.ninja ({when})')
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
        who, ready, steps, sell, bad, link = farm.STYLE.get(self.kind(c), (None,) * 5)[4] or farm.GUIDES[c.key]
        f = theme.card(parent, padx=14, pady=10)
        f.pack(fill='x')
        top = tk.Frame(f, bg=CARD)
        top.pack(fill='x', pady=(0, 6))
        for key, text in (('steps', 'วิธีฟาร์ม'), ('ready', 'เตรียมครั้งแรก'), ('sell', 'ของที่ควรเก็บ (ราคา 7 วัน)')):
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
        theme.Button(f, text='อ่านไกด์เต็ม ↗', command=lambda: webbrowser.open(link), size=11, pady=4, bg=SOFT, fg=TEXT, bold=False).pack(anchor='w', pady=(8, 0))

    def start_button(self, parent, c, size):
        now = self.rounds.now
        mine = now and now['farm'] == c.key
        return theme.Button(parent, text='กำลังฟาร์ม' if mine else 'ซื้อของ / เริ่มฟาร์ม', command=self.rounds.open if mine else lambda: self.read(c), size=size, pady=6, padx=12, bg='#2f7d5f' if mine else theme.ON)

    def price(self, b):
        """Chaos for one: what the player noted from the trade site, else the exchange price."""
        noted = self.settings().get('noted', {}).get(b.key)
        return (None if noted.get('ask') else noted['chaos']) if noted else self.prices().get(b.item) or farm.tablet((self.data or {}).get('tablets', {}), b)

    def least(self, b):
        """The price is that of any tablet of the kind: one with the wanted modifiers costs more"""
        return 'Tablet' in b.item and not b.plain and b.key not in self.settings().get('noted', {}) and b.item not in self.prices() and self.price(b) is not None

    def kind(self, c):
        """Key of the way the farm is done, of farm.STYLES; the farm's own key where there is only one."""
        k = self.settings().get('kinds', {}).get(c.key)
        return k if k in (x[0] for x in farm.STYLES.get(c.key, ())) else c.key

    def pick_kind(self, c, k):
        self.save_settings(kinds={**self.settings().get('kinds', {}), c.key: k})
        self.show()

    def kind_buttons(self, parent, c, pick, size=13):
        """What to go for in this farm."""
        w = tk.Frame(parent, bg=BG)
        for k, name, *_ in farm.STYLES[c.key]:
            on = k == self.kind(c)
            theme.Button(w, text=name, command=lambda k=k: pick(k), size=size, pady=5, padx=14, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        theme.help(w, '\n'.join(f'{x[1]}: {x[2]}' for x in farm.STYLES[c.key]))
        return w

    def level(self, c):
        """The set of the farm: cheap, middle or expensive."""
        l = self.settings().get('sets', {}).get(c.key)
        return l if l in farm.LEVELS else farm.GUIDE.get(c.key, 'กลาง')

    def things(self, c, level=None):
        return farm.sets(self.kind(c))[level or self.level(c)]

    def put(self, c, b, level=None):
        """Pieces that go in at once for a map"""
        return self.settings().get('dose', {}).get(f'{self.kind(c)}/{level or self.level(c)}', {}).get(b.key, b.n)

    def lasts(self, b):
        """Maps that one piece is good for"""
        return self.settings().get('lasts', {}).get(b.key, b.uses)

    def costs(self, c, maps, level=None):
        return farm.costs(self.things(c, level), maps, self.price, lambda b: self.put(c, b, level), self.lasts, self.least)

    def exact(self, chaos, places):
        """A sum with its decimals, in chaos below one divine"""
        d = self.rates()['divine']
        return f'{chaos / d:.{places}f}d' if chaos >= d else f'{chaos:.{places}f}c'

    def pick_set(self, c, level):
        self.save_settings(sets={**self.settings().get('sets', {}), c.key: level})
        self.show()

    def set_buttons(self, parent, c, size):
        """The three sets with what a map costs."""
        w = tk.Frame(parent, bg=parent['bg'])
        for l in farm.LEVELS:
            _, each, missing = self.costs(c, 1, l)
            on = l == self.level(c)
            price = self.exact(each, 2) + ('+' if missing else '') if each else 'ยังไม่มีราคา' if missing else '0c'
            theme.Button(w, text=f'{l}   {price}/แมพ' if each or not missing else f'{l}   {price}', command=lambda l=l: self.pick_set(c, l), size=size, pady=6, padx=14, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        return w

    def note(self, b, chaos, offers=0, **paid):
        """chaos: for one; paid: pay, unit and got, as they were typed"""
        noted = dict(self.settings().get('noted', {}))
        if chaos is None:
            noted.pop(b.key, None)
        else:
            noted[b.key] = {'chaos': chaos, 'time': time.time(), 'offers': offers, **paid}
        self.save_settings(noted=noted)

    def maps(self):
        n = self.settings().get('shop_maps', 10)
        return n if isinstance(n, int) and 1 <= n <= 500 else 10

    def set(self, **k):
        self.save_settings(**k)
        self.show()

    def choice(self, parent, name):
        r = tk.Frame(parent, bg=BG)
        r.pack(fill='x', pady=(0, 6))
        tk.Label(r, text=name, bg=BG, fg=DIM, font=(FONT, 12), width=7, anchor='w').pack(side='left')
        return r

    def count(self, c):
        """What to buy for so many maps, what a map costs, and the start of a record for who wants one."""
        things, level, n = self.things(c), self.level(c), self.maps()
        league = (self.data or {}).get('league') or 'Conquerors of Wraeclast'
        bar = tk.Frame(self.rows, bg=BG)
        bar.pack(fill='x', pady=(0, 8))
        theme.Button(bar, text='← กลับ', command=lambda: self.read(None), size=12, pady=5, bg=SOFT, fg=TEXT).pack(side='left')
        tk.Label(bar, text=c.name, bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left', padx=12)
        which = farm.GUIDE.get(c.key, 'แพง')
        theme.help(bar, 'เทรด ↗ เปิดเว็บเทรดพร้อมตัวกรองให้แล้ว\nวางราคา: ในเว็บเทรดกด Ctrl+A, Ctrl+C แล้วกลับมากด หรือพิมพ์ราคาเองก็ได้\nregex ใช้วางในช่องค้นหาของคลัง เพื่อหาของที่มีอยู่แล้ว\n\n'
                   'ใส่ต่อแมพ: ของที่มีอยู่แล้วใส่ 0\n+ คือยังไม่รู้ราคาบางอย่าง\n\n'
                   + (f'ชุด{which}มาจากไกด์ อีกสองชุดจัดเพิ่มให้' if c.key not in farm.STYLES or self.kind(c) == 'normal:tablet' else 'ชุดจัดให้ตามแนวที่เลือก') + (' · ชุดแพงคิดว่าครึ่งหนึ่งเป็นแมพทางผ่าน' if c.key == 'expedition' else ''))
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
        self.said = None
        if not things:
            tk.Label(left, text='ฟาร์มนี้ไม่ต้องซื้ออะไรก่อน', bg=BG, fg=TEXT, font=(FONT, 14)).pack(anchor='w', pady=8)
            return self.rounds.starter(left, c)
        if c.key in farm.STYLES:
            self.kind_buttons(self.choice(left, 'เน้น'), c, lambda k: self.pick_kind(c, k)).pack(side='left')
        self.set_buttons(self.choice(left, 'ชุด'), c, 13).pack(side='left')
        r = self.choice(left, 'สำหรับ')
        for m in MAPS:
            theme.Button(r, text=f'{m} แมพ', command=lambda m=m: self.set(shop_maps=m), size=13, pady=5, padx=14, bg=theme.ON if m == n else SOFT, fg='#ffffff' if m == n else DIM).pack(side='left', padx=(0, 6))
        e = entry(r, '' if n in MAPS else str(n), 5)
        e.pack(side='left', ipady=5, padx=(4, 6))
        tk.Label(r, text='แมพ', bg=BG, fg=DIM, font=(FONT, 12)).pack(side='left')

        def typed(_):
            v = e.get().strip()
            if v.isdecimal() and 1 <= int(v) <= 500 and int(v) != n:
                self.set(shop_maps=int(v))
        for event in ('<Return>', '<FocusOut>'):
            e.bind(event, typed)
        whole, rest, unknown, ready = self.table(left, c, things, level, n, league)
        _, each, missing = self.costs(c, 1)
        more = '+' if missing else ''
        cells = [(self.exact(whole, 1) + '+' * unknown if whole else '–', f'รวม {n} แมพ', GOLD), (self.exact(each, 2) + more if each or not missing else '–', 'ต้นทุนต่อ 1 แมพ', TEXT),
                 ('ครบแล้ว' if ready else self.exact(rest, 1) + '+' * unknown if rest else '–', 'ยังต้องซื้ออีก', GREEN if ready else TEXT)]
        if c.key in farm.PACE and not missing and things is farm.SHOP[c.key]:      # the guide measured its own set only
            pace, guide = farm.PACE[c.key]
            net = c.rate - (each / self.rates()['divine'] - guide) * pace
            cells.append((f'~{net:.0f} div/ชม.', 'กำไรตามไกด์ เมื่อใช้ต้นทุนคุณ', GREEN if net > 0 else RED))
        top = theme.card(left, padx=14, pady=4)
        top.pack(fill='x', pady=(8, 0))
        for i, (big, small, colour) in enumerate(cells):
            top.columnconfigure(i, weight=1, uniform='c')
            tk.Label(top, text=big, bg=CARD, fg=colour, font=(FONT, 18, 'bold')).grid(row=0, column=i)
            tk.Label(top, text=small, bg=CARD, fg=DIM, font=(FONT, 11)).grid(row=1, column=i)
        self.rounds.starter(left, c)
        self.said = tk.Label(left, bg=BG, fg=TEXT, font=(FONT, 12), justify='left', anchor='w', wraplength=930)      # what came of a pasted price
        self.said.pack(fill='x', pady=(6, 0))

    def tablets(self, _):
        """What tablets of every kind sell for, by rarity"""
        d = self.data or {}
        bar = tk.Frame(self.rows, bg=BG)
        bar.pack(fill='x', pady=(0, 8))
        theme.Button(bar, text='← กลับ', command=lambda: self.read(None), size=12, pady=5, bg=SOFT, fg=TEXT).pack(side='left')
        tk.Label(bar, text='ราคา Tablet', bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left', padx=12)
        theme.help(bar, 'ราคาจากประกาศขาย ของ poe.ninja · ลูกศรคือเทียบกับ 7 วันก่อน\n\nยังไม่ส่อง: ดูช่อง Magic หรือ Rare ตามสีของแผ่น poe.ninja ไม่ได้แยกแผ่นที่ส่องแล้วกับยังไม่ส่อง\nกด "ยังไม่ส่อง ↗" เพื่อดูราคาจริงในเว็บเทรด\n\nแผ่นที่ม็อดดีขายได้แพงกว่านี้มาก ส่องแล้วเช็กม็อดก่อนขาย')
        if d.get('time'):
            tk.Label(bar, text=time.strftime('อัปเดต %d/%m %H:%M', time.localtime(d['time'])), bg=BG, fg=DIM, font=(FONT, 11)).pack(side='right')
        all = d.get('tablets') or {}
        if not all:
            tk.Label(self.rows, text='ยังไม่ได้ราคา จะขึ้นเองเมื่อโหลดจาก poe.ninja เสร็จ', bg=BG, fg=DIM, font=(FONT, 13)).pack(anchor='w', pady=10)
            return
        league = d.get('league') or 'Conquerors of Wraeclast'
        f = theme.card(self.rows, padx=16, pady=10)
        f.pack(fill='x')
        for i, (text, w) in enumerate((('', 50), ('ชนิด', 260), ('Normal (ขาว)', 190), ('Magic (ฟ้า)', 190), ('Rare (เหลือง)', 190), ('', 0))):
            f.columnconfigure(i, minsize=w, weight=1 if i in (1, 2, 3, 4) else 0)
            tk.Label(f, text=text, bg=CARD, fg=('#d5d0df', '#8f9bff', '#e8dc6a')[i - 2] if 2 <= i < 5 else ACCENT, font=(FONT, 12, 'bold')).grid(row=0, column=i, sticky='w', pady=(0, 6))
        for r, (name, kinds) in enumerate(sorted(all.items(), key=lambda x: -(x[1].get('Rare') or [0])[0]), 1):
            self.picture(f, name, 40).grid(row=r, column=0, sticky='w', pady=6)
            w = tk.Frame(f, bg=CARD)
            w.grid(row=r, column=1, sticky='w')
            tk.Label(w, text=name, bg=CARD, fg=TEXT, font=(FONT, 13, 'bold')).pack(anchor='w')
            if self.thai.get(name, name) != name:
                tk.Label(w, text=self.thai[name], bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')
            for i, kind in enumerate(prices.KINDS, 2):
                w = tk.Frame(f, bg=CARD)
                w.grid(row=r, column=i, sticky='w')
                if kind not in kinds:
                    tk.Label(w, text='–', bg=CARD, fg=DIM, font=(FONT, 14)).pack(side='left')
                    continue
                chaos, change, offers = kinds[kind]
                few = offers < prices.FEW
                tk.Label(w, text=self.exact(chaos, 1), bg=CARD, fg=DIM if few else TEXT, font=(FONT, 15, 'bold')).pack(side='left')
                more = f'มีแค่ {offers} ประกาศ' if few else f'{"▲" if change > 0 else "▼"} {abs(change):.0f}%' if change is not None and abs(change) >= 1 else ''
                tk.Label(w, text=more, bg=CARD, fg=DIM if few else GREEN if change and change > 0 else RED, font=(FONT, 11)).pack(side='left', padx=8)
            theme.Button(f, text='ยังไม่ส่อง ↗', command=lambda name=name: webbrowser.open(trade.search(league, name, identified=False)), size=11, pady=4, padx=10, bg=SOFT, fg=TEXT).grid(row=r, column=5, sticky='e')

    def table(self, left, c, things, level, n, league):
        """The things with their prices. Gives back (chaos for all, chaos still to spend, True when a price is not known, True when all is bought)."""
        f = theme.card(left, padx=14, pady=8)
        f.pack(fill='x')
        for i, (name, w) in enumerate((('', 42), ('ของ', 156), ('ใส่ต่อแมพ', 128), ('ต้องซื้อ', 82), ('ราคา', 214), ('ต้นทุน', 112), ('', 0), ('', 0))):
            f.columnconfigure(i, minsize=w, weight=1 if i == 1 else 0)
            tk.Label(f, text=name, bg=CARD, fg=ACCENT, font=(FONT, 11, 'bold')).grid(row=0, column=i, sticky='w', pady=(0, 4))

        def cell(row, column):
            w = tk.Frame(f, bg=CARD)
            w.grid(row=row, column=column, sticky='nw', padx=(0, 6), pady=(5, 0))
            return w

        def line(parent, *its):
            """Words and boxes beside each other"""
            r = tk.Frame(parent, bg=CARD)
            r.pack(anchor='w')
            for text in its:
                if isinstance(text, str):
                    tk.Label(r, text=text, bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='left', padx=1)
                else:
                    text(r).pack(side='left', padx=1, ipady=2)

        def box(b, which, text, width, size=12):
            def make(r):
                e = self.fields[b.key, which] = theme.entry(r, size, width=width)
                e.insert(0, text)
                e.first = text
                e.bind('<Return>', self.typed)
                e.bind('<FocusOut>', self.typed)
                return e
            return make
        noted, farm_set = self.settings().get('noted', {}), f'{self.kind(c)}/{level}'
        whole, rest, unknown, ready = 0, 0, False, True
        for r, b in enumerate(sorted(things, key=lambda b: not b.n), 1):
            p, put, lasts, k, word = self.price(b), self.put(c, b), self.lasts(b), noted.get(b.key), b.word
            many, each, left_over = b.plan(n, put, lasts)
            mark = self.kind(c), level, b.key
            bought = mark in self.bought
            if many:
                whole += (p or 0) * many
                rest += 0 if bought else (p or 0) * many
                unknown |= p is None or self.least(b)
                ready &= bought
            ink = DIM if bought or not put and b.n else TEXT
            f.rowconfigure(r, minsize=74)
            self.picture(f, b.item, 36).grid(row=r, column=0, sticky='nw', pady=(6, 0))
            w = cell(r, 1)
            tk.Label(w, text=self.thai.get(b.item, b.item), bg=CARD, fg=ink, font=(FONT, 12, 'bold'), justify='left', wraplength=156).pack(anchor='w')
            tk.Label(w, text=b.why if b.n else 'มีไว้เผื่อ · ' + b.why, bg=CARD, fg=DIM, font=(FONT, 11), justify='left', wraplength=156).pack(anchor='w')
            w = cell(r, 2)
            line(w, box(b, 'put', f'{put:g}', 3), word)
            line(w, f'1 {word}ใช้{"ซ้ำ" if lasts > 1 else ""}ได้', box(b, 'lasts', f'{lasts:g}', 3, 9), 'แมพ')
            if b.share < 1:
                tk.Label(w, text=f'ใส่ 1 ใน {1 / b.share:g} แมพ', bg=CARD, fg=DIM, font=(FONT, 10)).pack(anchor='w', padx=2)
            w = cell(r, 3)
            tk.Label(w, text=f'ซื้อ {many} {word}' if many else '–', bg=CARD, fg=GOLD if many and not bought else DIM, font=(FONT, 13, 'bold')).pack(anchor='w', pady=(2, 0))
            if left_over:
                tk.Label(w, text=f'เหลือใช้ได้อีก\n{left_over} แมพ', bg=CARD, fg=DIM, font=(FONT, 10), justify='left').pack(anchor='w')
            w = cell(r, 4)
            pay, unit = (k['pay'], k['unit']) if k and 'pay' in k and not k.get('ask') else farm.split(p, self.rates())
            got = k.get('got', 1) if k and not k.get('ask') else 1

            def units(parent, b=b, unit=unit):
                y = self.fields[b.key, 'unit'] = theme.Combobox(parent, state='readonly', values=list(farm.UNITS), width=3, font=(FONT, 11))
                y.set(unit)
                y.bind('<<ComboboxSelected>>', self.typed)
                return y
            line(w, 'จ่าย', box(b, 'pay', pay, 4), units, 'ได้', box(b, 'got', f'{got:g}', 3), word)
            self.takers.append(lambda b=b, was=(f'{put:g}', f'{lasts:g}', pay, unit, f'{got:g}'): self.taken(farm_set, b, was))
            old = k and time.time() - k['time'] > 12 * 3600
            if k and k.get('ask'):
                say, colour = f'⚠ ราคาเดิม {farm.split(k["chaos"], self.rates())[0]}{farm.split(k["chaos"], self.rates())[1]} หารไว้แล้ว ให้กรอกใหม่', RED
            elif p is None:
                say, colour = 'ยังไม่มีราคา', RED
            else:
                say, colour = f'{"⚠ " if old else ""}= {word}ละ {p:.3g}c' + ('  ✕' if k else ' · ขั้นต่ำ ยังไม่เลือกม็อด' if self.least(b) else ' · ราคากลาง'), RED if old else GOLD if not k and self.least(b) else DIM
            z = tk.Label(w, text=say, bg=CARD, fg=colour, font=(FONT, 10))
            z.pack(anchor='w', padx=2)
            if k and not k.get('ask'):       # a click takes the noted price away
                z.configure(cursor='hand2')
                z.bind('<Button-1>', lambda _, b=b: self.forget(b))
            w = cell(r, 5)
            known = p is not None and many
            tk.Label(w, text=f'ตกแมพละ {self.exact(p * each, 2)}' if known else '–', bg=CARD, fg=ink if known else DIM, font=(FONT, 12, 'bold')).pack(anchor='w', pady=(2, 0))
            if known:
                tk.Label(w, text=f'ซื้อรวม {self.exact(p * many, 1)}', bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')
            w = tk.Frame(f, bg=CARD)
            w.grid(row=r, column=6, sticky='ne', pady=(5, 0))
            its = [theme.Button(w, text='เทรด ↗', command=lambda b=b: webbrowser.open(b.find(league)), size=10, pady=3, padx=8),
                   theme.Button(w, text='วางราคา', command=lambda b=b: self.paste(b), size=10, pady=3, padx=8, bg=SOFT, fg=TEXT, bold=False)]
            if b.spec:
                its.append(copy_button(w, 'regex', lambda b=b: b.spec.regex(self.labels()), done='✓', size=10, pady=3, padx=8))
            if many:
                its.append(theme.Button(w, text='✓ ซื้อแล้ว' if bought else 'ซื้อแล้ว', command=lambda mark=mark: (self.bought.symmetric_difference_update({mark}), self.show()), size=10, pady=3, padx=8, bg='#2f7d5f' if bought else SOFT, fg='#ffffff' if bought else TEXT, bold=False))
            for i, x in enumerate(its):
                x.grid(row=i // 2, column=i % 2, sticky='ew', padx=(0, 4), pady=(0, 4))
        return whole, rest, unknown, ready and whole > 0

    def typed(self, _=None):
        """Something in the table was changed: takes it over when the focus is where it goes next, and keeps it there."""
        self.frame.after(60, self.renew)

    def renew(self):
        try:
            now = self.frame.focus_get()
        except KeyError:        # the list of units is open: later
            return
        at = next((k for k, w in self.fields.items() if w is now), None)
        going = at and hasattr(now, 'first') and now.get() != now.first     # already typing in the next one
        if not self.take():
            return
        self.show()
        if at in self.fields:
            self.fields[at].focus_set()
            self.fields[at].icursor('end') if going else self.fields[at].selection_range(0, 'end')

    def take(self):
        """Takes over what was typed in the table; True when there was something."""
        takers, self.takers = self.takers, []
        changed = [f() for f in takers]
        if not any(changed):
            self.takers = takers
        return any(changed)

    def taken(self, farm_set, b, was):
        its = [self.fields.get((b.key, x)) for x in ('put', 'lasts', 'pay', 'unit', 'got')]
        if not all(w and w.winfo_exists() for w in its):
            return False
        now = tuple(w.get().strip().replace(',', '.') for w in its)
        if now == was:
            return False
        put, lasts, pay, unit, got = now
        s = self.settings()
        if put != was[0] and put.isdecimal() and int(put) <= 100:
            dose = dict(s.get('dose', {}))
            dose[farm_set] = {**dose.get(farm_set, {}), b.key: int(put)}
            self.save_settings(dose=dose)
        if lasts != was[1] and lasts.isdecimal() and 1 <= int(lasts) <= 1000:
            self.save_settings(lasts={**s.get('lasts', {}), b.key: int(lasts)})
        if now[2:] != was[2:]:
            n, many = runwin.number(pay), runwin.number(got)
            if not pay and was[2]:
                self.note(b, None)
            elif n and n > 0 and many and many > 0:
                self.note(b, n * (1 if unit == 'c' else self.rates()[farm.UNITS[unit]]) / many, pay=pay, unit=unit, got=many)
        return True

    def forget(self, b):
        self.take()
        self.note(b, None)
        self.fields = {}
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
        self.take()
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
        ink = TEXT if fits else '#746e84'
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
        w = tk.Frame(f, bg=CARD)
        w.pack(fill='x', side='bottom', pady=(10, 0))
        self.start_button(w, c, 13).pack(side='left', fill='x', expand=True)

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
    e = theme.entry(parent, 10, width=width)
    e.insert(0, text)
    return e
