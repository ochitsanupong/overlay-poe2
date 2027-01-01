"""The page "what to farm": one card for every content. The numbers come from farm.py."""
import time
import tkinter as tk
import webbrowser

import farm
import prices
import runwin
import sales
import theme
import trade
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

COLUMNS = 4     # of cards in the list
MAPS = (1, 5, 10, 20, 30)      # to buy for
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
        self.sales, self.pasted = sales.Sales(), None       # pasted: (text, colour) about the last page of sales
        frame.winfo_toplevel().bind('<Control-KeyPress>', self.pressed, add='+')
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
        self.hero = lambda: ({}, '', ())     # the player's build: its numbers, its name, and what the last deaths were from
        self.shop = None        # the sheet with the things to buy, over the map in progress
        self.piles = None       # the sheet over the page where a price is typed
        if 'dose' not in saved:     # from before 2026.12.27.5
            noted = dict(saved.get('noted', {}))
            dose, ask = farm.moved(saved.get('used', {}), noted)
            save_settings(dose=dose, noted={k: {**v, 'ask': True} if k in ask else v for k, v in noted.items()})
        self.stage = theme.Stage(frame)
        self.stage.pack(fill='both', expand=True)
        self.told = None        # line about the record that goes by itself
        self.blank, self.was = [], None       # labels that wait for their picture; what the stage shows
        self.source = ''        # where the numbers come from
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
        if self.shop:
            return self.shop.fill()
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
            if time.time() - farm.READ > farm.STALE:
                why += ' · ไกด์ในโปรแกรมเก่ากว่า 3 สัปดาห์ อาจตกรุ่นแล้ว'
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
        if self.shop:
            self.shop.close(False)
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
            lines(bad, theme.ink('#ffb3c2'), '⚠')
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
        return noted['chaos'] if noted and not noted.get('ask') else self.prices().get(b.item) or farm.tablet((self.data or {}).get('tablets', {}), b)

    def least(self, b):
        """The price is that of any tablet of the kind: one with the wanted modifiers costs more"""
        noted = self.settings().get('noted', {}).get(b.key)
        return 'Tablet' in b.item and not b.plain and (not noted or noted.get('ask', False)) and b.item not in self.prices() and self.price(b) is not None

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
            price = self.exact(each, 1 if each >= 10 else 2) if each else '–' if missing else '0c'
            theme.Button(w, text=f'{l}  {price}', command=lambda l=l: self.pick_set(c, l), size=size, pady=6, padx=14, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        return w

    def note(self, b, chaos, offers=0, **paid):
        """chaos: for one; paid: the piles as they were typed"""
        noted = dict(self.settings().get('noted', {}))
        if chaos is None:
            noted.pop(b.key, None)
        else:
            noted[b.key] = {'chaos': chaos, 'time': time.time(), 'offers': offers, **paid}
        self.save_settings(noted=noted)

    def maps(self):
        n = self.settings().get('shop_maps', 1)
        return n if isinstance(n, int) and 1 <= n <= 500 else 1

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
        bar = tk.Frame(self.rows, bg=BG)
        bar.pack(fill='x', pady=(0, 8))
        theme.Button(bar, text='← กลับ', command=lambda: self.read(None), size=12, pady=5, bg=SOFT, fg=TEXT).pack(side='left')
        tk.Label(bar, text=c.name, bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left', padx=12)
        which = farm.GUIDE.get(c.key, 'แพง')
        theme.help(bar, 'เทรด ↗ เปิดเว็บเทรดพร้อมตัวกรองให้แล้ว\nต่อแมพ = ราคา ÷ จำนวนแมพที่ใช้ได้\nกดที่ราคาหรือที่แถว: ใส่ราคาทีละกองตามที่ซื้อจริง โปรแกรมหารให้เอง\nของที่มีอยู่แล้ว: กดแถวแล้วใส่แมพละ 0\n\n'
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
        if not self.things(c):
            tk.Label(left, text='ฟาร์มนี้ไม่ต้องซื้ออะไรก่อน', bg=BG, fg=TEXT, font=(FONT, 14)).pack(anchor='w', pady=8)
            return self.rounds.starter(left, c)
        self.rounds.starter(left, c, *self.basket(left, c))
        self.said = tk.Label(left, bg=BG, fg=TEXT, font=(FONT, 12), justify='left', anchor='w', wraplength=930)      # what came of a pasted price
        self.said.pack(fill='x', pady=(6, 0))

    def basket(self, left, c):
        """The set, the number of maps and the things to buy. Gives back the sums and a note for the line below."""
        things, n = self.things(c), self.maps()
        league = (self.data or {}).get('league') or 'Conquerors of Wraeclast'
        if c.key in farm.STYLES:
            self.kind_buttons(self.choice(left, 'เน้น'), c, lambda k: self.pick_kind(c, k)).pack(side='left')
        r = self.choice(left, 'ชุด')
        self.set_buttons(r, c, 12).pack(side='left')
        tk.Label(r, text='แมพ', bg=BG, fg=DIM, font=(FONT, 12)).pack(side='right', padx=(6, 0))
        e = entry(r, '' if n in MAPS else str(n), 4)
        e.pack(side='right', ipady=4)
        for m in reversed(MAPS):
            theme.Button(r, text=str(m), command=lambda m=m: self.set(shop_maps=m), size=12, pady=5, padx=11, bg=theme.ON if m == n else SOFT, fg='#ffffff' if m == n else DIM).pack(side='right', padx=(0, 5))

        def typed(_):
            v = e.get().strip()
            if v.isdecimal() and 1 <= int(v) <= 500 and int(v) != n:
                self.set(shop_maps=int(v))
        for event in ('<Return>', '<FocusOut>'):
            e.bind(event, typed)
        unknown = self.table(left, c, things, n, league)
        _, each, missing = self.costs(c, 1)
        cells = [(self.exact(each, 2) if each or not missing else '–', 'ต้นทุนต่อแมพ', GOLD)]
        if n > 1 and each:
            cells.append((self.exact(each * n, 1), f'ต้นทุน {n} แมพ', TEXT))
        if c.key in farm.PACE and not missing and things is farm.SHOP[c.key]:      # the guide measured its own set only
            pace, guide = farm.PACE[c.key]
            net = c.rate - (each / self.rates()['divine'] - guide) * pace
            cells.append((f'~{net:.0f} div/ชม.', 'กำไรตามไกด์', GREEN if net > 0 else RED))
        return cells, (f'ยังไม่รวมของที่ไม่มีราคา {unknown} อย่าง' if unknown else 'บางอย่างเป็นราคาเริ่มต้น ม็อดที่ต้องการอาจแพงกว่า' if missing else '')

    def pressed(self, e):
        """Ctrl+V on the page of the tablets, also while the keyboard types Thai"""
        if self.reading is farm.TABLETS and self.frame.winfo_viewable() and (e.keycode == 86 or e.keysym.lower() == 'v') and e.widget.winfo_class() not in ('Entry', 'TEntry', 'Text'):
            self.paste()

    def paste(self):
        """The page with the player's sales, as it was copied in the browser. True when it was one"""
        try:
            new, all = self.sales.add(self.frame.clipboard_get())
        except tk.TclError:
            new = all = 0
        self.pasted = (f'✓ ขายใหม่ {new} รายการ', GREEN) if all else ('ไม่เจอรายการขาย: เปิดหน้า History เป็นภาษาอังกฤษ กด Ctrl+A แล้ว Ctrl+C', RED)
        if self.reading is farm.TABLETS:
            self.show()
        return bool(all)

    def sold(self, parent, name):
        """What the last ones of a kind went for"""
        w = tk.Frame(parent, bg=CARD)
        told = self.sales.told(name)
        if not told:
            tk.Label(w, text='–', bg=CARD, fg=DIM, font=(FONT, 14)).pack(anchor='w')
            return w
        last, ago, its, fresh = told
        tk.Label(w, text=last, bg=CARD, fg=GREEN if fresh else DIM, font=(FONT, 15, 'bold')).pack(side='left')
        r = tk.Frame(w, bg=CARD)
        r.pack(side='left', padx=8)
        for text in (ago, 'ก่อนนั้น ' + ' '.join(its[1:4]) if its[1:] else ''):
            if text:
                tk.Label(r, text=text, bg=CARD, fg=DIM, font=(FONT, 10)).pack(anchor='w')
        return w

    def market(self, name, worth):
        """(sign, chaos) of the market beside what the player's last one went for, when that is far from it. Most are sold as they drop: compared with Magic"""
        its = ((self.data or {}).get('tablets') or {}).get(name, {}).get('Magic')
        if not its or its[2] < prices.FEW or worth <= 0 or abs(its[0] - worth) < max(.5, worth * .15):
            return None
        return '▲' if its[0] > worth else '▼', its[0]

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
        theme.Button(bar, text='เปิดหน้า History ↗', command=lambda: webbrowser.open(sales.URL), size=11, pady=5, padx=12, bg=SOFT, fg=TEXT).pack(side='left', padx=(16, 6))
        theme.Button(bar, text='วางราคาที่ขายได้ (Ctrl+V)', command=self.paste, size=11, pady=5, padx=12).pack(side='left')
        theme.help(bar, 'ให้โปรแกรมจำราคาที่คุณขายได้จริง\n1. กด "เปิดหน้า History" (ล็อกอินเว็บเทรดไว้ก่อน)\n2. ในหน้านั้นกด Ctrl+A แล้ว Ctrl+C\n3. กลับมาหน้านี้แล้วกด Ctrl+V\n\nรายการที่เคยวางแล้วไม่นับซ้ำ · หน้าเว็บมี 100 รายการล่าสุด และไม่บอกสีของแผ่น\nตอนตั้งขายในเกม กดปุ่มอ่านจอ การ์ดจะบอกราคาที่ขายได้ล่าสุด', side='left', padx=8)
        if self.pasted:
            tk.Label(self.rows, text=self.pasted[0], bg=BG, fg=self.pasted[1], font=(FONT, 12, 'bold')).pack(anchor='w', pady=(0, 6))
        all = d.get('tablets') or {}
        if not all:
            tk.Label(self.rows, text='ยังไม่ได้ราคา จะขึ้นเองเมื่อโหลดจาก poe.ninja เสร็จ', bg=BG, fg=DIM, font=(FONT, 13)).pack(anchor='w', pady=10)
            return
        league = d.get('league') or 'Conquerors of Wraeclast'
        f = theme.card(self.rows, padx=16, pady=10)
        f.pack(fill='x')
        for i, (text, w) in enumerate((('', 50), ('ชนิด', 200), ('Normal (ขาว)', 130), ('Magic (ฟ้า)', 130), ('Rare (เหลือง)', 130), ('คุณขายได้', 190), ('', 0))):
            f.columnconfigure(i, minsize=w, weight=1 if i in (1, 2, 3, 4, 5) else 0)
            tk.Label(f, text=text, bg=CARD, fg=theme.ink(('#d5d0df', '#8f9bff', '#e8dc6a')[i - 2]) if 2 <= i < 5 else ACCENT, font=(FONT, 12, 'bold')).grid(row=0, column=i, sticky='w', pady=(0, 6))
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
            theme.Button(f, text='ยังไม่ส่อง ↗', command=lambda name=name: webbrowser.open(trade.search(league, name, identified=False)), size=11, pady=4, padx=10, bg=SOFT, fg=TEXT).grid(row=r, column=6, sticky='e')
            self.sold(f, name).grid(row=r, column=5, sticky='w')

    def table(self, left, c, things, n, league):
        """The things to buy, a line each. Gives back the number of those without a price."""
        f = theme.card(left, padx=10, pady=6, main=True)
        f.pack(fill='x')
        f.columnconfigure(1, weight=1)
        for i, (name, w) in enumerate((('', 52), ('', 0), ('ซื้อ', 150), ('ราคาต่อชิ้น', 128), ('ต่อแมพ', 96), ('', 84))):
            f.columnconfigure(i, minsize=w)
            if name:
                tk.Label(f, text=name, bg=CARD, fg=DIM, font=(FONT, 11)).grid(row=0, column=i, sticky='e', padx=(0, 12))
        unknown = 0
        for i, b in enumerate(sorted(things, key=lambda b: not b.n)):
            r = 1 + i * 2
            p, word, put, lasts = self.price(b), b.word, self.put(c, b), self.lasts(b)
            many, each, _ = b.plan(n, put, lasts)
            least, ink = self.least(b), TEXT if many else DIM
            unknown += bool(many) and p is None
            tk.Frame(f, bg=theme.EDGE, height=1).grid(row=r, column=0, columnspan=6, sticky='ew')
            f.rowconfigure(r + 1, minsize=56)
            parts = [self.picture(f, b.item, 36)]
            parts[0].grid(row=r + 1, column=0, sticky='w', padx=(8, 0))
            w = tk.Frame(f, bg=CARD)
            w.grid(row=r + 1, column=1, sticky='ew')
            parts += [w, tk.Label(w, text=runwin.cut(self.thai.get(b.item, b.item), 30), bg=CARD, fg=ink, font=(FONT, 13, 'bold')), tk.Label(w, text=runwin.cut(b.why, 56), bg=CARD, fg=DIM, font=(FONT, 11))]
            for x in parts[2:]:
                x.pack(anchor='w')
            if b.spec and b.spec.base == 'Waystone':
                self.safe_line(w)
            if p is None:
                cost, colour = 'ใส่ราคา', RED if many else DIM
            else:
                cost, colour = ('เริ่ม ' if least else '') + self.one(p), GOLD if least else ink
            x = tk.Label(f, text=self.exact(p * each, 2) if p is not None and many else '', bg=CARD, fg=GOLD, font=(FONT, 13, 'bold'))
            x.grid(row=r + 1, column=4, sticky='e', padx=(0, 12))
            parts.append(x)
            theme.Button(f, text='เทรด ↗', command=lambda b=b: self.trade(b, league), size=11, pady=4, padx=12).grid(row=r + 1, column=5)
            w = tk.Frame(f, bg=CARD)
            w.grid(row=r + 1, column=2, sticky='e', padx=(0, 12))
            its = [tk.Label(w, text=f'{many} {word}' if many else 'มีเผื่อไว้', bg=CARD, fg=ink, font=(FONT, 13, 'bold'))]
            if many and lasts > 1:
                its.append(tk.Label(w, text=f'แมพละ {put} · อยู่ได้ {lasts} แมพ', bg=CARD, fg=DIM, font=(FONT, 10)))
            for x in its:
                x.pack(anchor='e')
            parts += [w, *its]
            theme.Button(f, text=cost, command=lambda b=b: self.open_row(c, b), size=12, pady=4, padx=12, bg=SOFT, fg=colour).grid(row=r + 1, column=3, sticky='e', padx=(0, 12))
            for x in parts:
                x.configure(cursor='hand2')
                x.bind('<Button-1>', lambda _, b=b: self.open_row(c, b))
        return unknown

    # ---- waystones without the modifiers that kill

    def avoided(self):
        """(ids of the modifiers the player does not want, revives that must be left or None)"""
        s = self.settings()
        ids = s.get('avoid')
        return list(self.suggested()) if ids is None else ids, 1 if s.get('revive') else None

    def suggested(self):
        stats, _, fell = self.hero()
        return farm.suggest(stats, fell)

    def spec(self, b):
        """What to search for, with what the player leaves out"""
        return b.spec.without(*self.avoided()) if b.spec and b.spec.base == 'Waystone' and self.settings().get('safe') else b.spec

    def trade(self, b, league):
        spec = self.spec(b)
        webbrowser.open(spec.link(league) if spec else b.find(league))

    def safe_line(self, parent):
        """The tick under a waystone"""
        r = tk.Frame(parent, bg=CARD)
        r.pack(anchor='w', pady=(3, 6))
        r.kept = v = tk.BooleanVar(r, value=bool(self.settings().get('safe')))
        theme.check(r, 'ตัดแมพที่ตายง่าย', v, lambda: self.set(safe=v.get()), size=12).pack(side='left')
        if v.get():
            n = len(self.avoided()[0]) + bool(self.avoided()[1])
            theme.Button(r, text=f'แนะนำตาม build ({n})' if self.settings().get('avoid') is None else f'เลือกเอง ({n})', command=self.open_risks, size=11, pady=3, padx=11, bg=SOFT, fg=TEXT).pack(side='left', padx=(10, 0))

    def open_risks(self):
        if not (self.piles and self.piles.winfo_exists()):
            self.piles = Risks(self)

    def one(self, chaos):
        """The price of one: 0.8c, 55c or 1.2d"""
        d = self.rates()['divine']
        return f'{chaos / d:.3g}d' if chaos >= d else f'{chaos:.2g}c' if chaos < 10 else f'{chaos:.0f}c'

    def open_shop(self):
        """What to buy for the farm that goes on, without leaving its page"""
        c = self.rounds.now and farm.CONTENT.get(self.rounds.now['farm'])
        if c and not self.shop and self.things(c):
            self.shop = Shop(self, c)

    def open_row(self, c, b):
        if not (self.piles and self.piles.winfo_exists()):
            self.piles = Piles(self, c, b)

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
        ask = tk.Label(f, text='ทุนต่อแมพ' if cost else 'ยังไม่ได้ใส่ทุนต่อแมพ', bg=CARD, fg=DIM if cost else GOLD, font=(FONT, 12))
        ask.pack(side='right', padx=(0, 6))
        late = theme.Button(f, text='', command=x.charge, size=11, pady=4, padx=12, bg=SOFT, fg=GOLD)

        def told(_=None):
            if _ is not None:
                x.set_cost(e.get())
            v, n = self.settings().get('auto_cost'), len(x.free())
            ask.configure(text='ทุนต่อแมพ' if v else 'ยังไม่ได้ใส่ทุนต่อแมพ', fg=DIM if v else GOLD)
            if v and n:
                late.configure(text=f'ใส่ให้ {n} แมพของวันนี้ด้วย')
                late.pack(side='right', padx=(0, 10))
            else:
                late.pack_forget()
        for event in ('<Return>', '<FocusOut>'):
            e.bind(event, told)
        told()
        self.strip()

    def strip(self):
        if self.told and self.told.winfo_exists():
            text, colour = self.rounds.news()
            runwin.put(self.told, text, colour)

    def card(self, at, c, trend, fits):
        """One farm; everything else about it is on its start page. at: its number in the list"""
        ink = TEXT if fits else DIM if theme.LIGHT else '#746e84'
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


class Piles(tk.Frame):
    """The sheet over the page for one thing to buy: what was paid for every pile, as it was bought, and how a map uses it.
    The program works out the price of one and what a map costs."""

    def __init__(self, page, c, b):
        root = page.frame.winfo_toplevel()
        self.page, self.b, self.farm_set = page, b, f'{page.kind(c)}/{page.level(c)}'
        self.shade = theme.shade(root)
        super().__init__(root, bg=CARD, padx=26, pady=20, highlightthickness=1, highlightbackground=theme.EDGE, highlightcolor=theme.EDGE)
        noted, self.put, self.lasts = page.settings().get('noted', {}).get(b.key), page.put(c, b), page.lasts(b)
        self.many = b.plan(page.maps(), self.put, self.lasts)[0]
        top = tk.Frame(self, bg=CARD)
        top.pack(fill='x')
        page.picture(top, b.item, 48).pack(side='left', padx=(0, 14))
        w = tk.Frame(top, bg=CARD)
        w.pack(side='left')
        tk.Label(w, text=page.thai.get(b.item, b.item), bg=CARD, fg=TEXT, font=(FONT, 17, 'bold')).pack(anchor='w')
        tk.Label(w, text=b.why, bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
        theme.Button(top, text='✕', command=self.close, size=12, pady=4, padx=11, bg=SOFT, fg=TEXT).pack(side='right', anchor='n', padx=(30, 0))
        tk.Label(self, text='ซื้อมากองละเท่าไร', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(anchor='w', pady=(16, 4))
        self.box = tk.Frame(self, bg=CARD)
        self.box.pack(fill='x')
        self.rows = []          # (number, price, unit, frame, its title) of every pile
        kept = self.kept(noted)
        for got, pay, unit in kept or [('1' if 'Tablet' in b.item else f'{max(self.many, 1)}', '', 'c')] * (min(max(self.put, 1), 3) if 'Tablet' in b.item else 1):
            self.pile(got, pay, unit)
        r = tk.Frame(self, bg=CARD)
        r.pack(fill='x', pady=(6, 0))
        theme.Button(r, text='+ เพิ่มกอง', command=self.more, size=12, pady=5, padx=14, bg=SOFT, fg=TEXT).pack(side='left')
        theme.Button(r, text='วางราคาจากเว็บเทรด', command=self.paste, size=12, pady=5, padx=14, bg=SOFT, fg=TEXT, bold=False).pack(side='left', padx=8)
        self.said = tk.Label(self, bg=CARD, fg=DIM, font=(FONT, 11), wraplength=560, justify='left')
        self.said.pack(anchor='w', pady=(6, 0))
        p = page.price(b)
        if noted and noted.get('ask'):
            self.said.configure(text='ราคาที่เคยใส่หารต่อแมพไว้แล้ว ใส่ใหม่เป็นราคาที่ซื้อจริงทั้งกอง', fg=GOLD)
        elif not noted and p is not None:
            self.said.configure(text=f'ตอนนี้ใช้{"ราคาเริ่มต้น ยังไม่เลือกม็อด" if page.least(b) else "ราคากลาง"} {page.one(p)}')
        tk.Label(self, text='ใช้ยังไง', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(anchor='w', pady=(12, 4))
        r = tk.Frame(self, bg=CARD)
        r.pack(fill='x')
        self.uses = []
        for before, value, after in (('ใส่แมพละ', self.put, b.word), ('1 อันใช้ได้', self.lasts, 'แมพ')):
            self.word(r, before)
            self.uses.append(self.entry(r, f'{value:g}', 5))
            self.word(r, after, (0, 28))
        if b.share < 1:
            self.word(r, f'ใส่ 1 ใน {1 / b.share:g} แมพ')
        f = tk.Frame(self, bg=theme.RAISED, padx=20, pady=12)
        f.pack(fill='x', pady=(18, 0))
        theme.round_off(f, 12, CARD, edge='')
        self.sums = []
        for i in range(2):
            f.columnconfigure(i, weight=1, uniform='sum')
            its = [tk.Label(f, bg=f['bg'], fg=GOLD if i else TEXT, font=(FONT, 19, 'bold')), tk.Label(f, bg=f['bg'], fg=DIM, font=(FONT, 11))]
            for at, x in enumerate(its):
                x.grid(row=at, column=i)
            self.sums.append(its)
        r = tk.Frame(self, bg=CARD)
        r.pack(fill='x', pady=(18, 0))
        theme.Button(r, text='บันทึก', command=self.save, size=14, pady=8, padx=34).pack(side='right')
        theme.Button(r, text='ยกเลิก', command=self.close, size=13, pady=8, padx=18, bg=SOFT, fg=TEXT, bold=False).pack(side='right', padx=8)
        if noted:
            theme.Button(r, text='ล้างราคา', command=self.forget, size=11, pady=6, padx=12, bg=SOFT, fg=TEXT, bold=False).pack(side='left', padx=(0, 6))
        if b.spec:
            copy_button(r, 'คัดลอก regex', lambda: page.spec(b).brief(page.labels())[0], size=11, pady=6, padx=12).pack(side='left')
        theme.round_off(self, 16, BG)
        self.count()
        self.shade.bind('<Button-1>', lambda _: self.close())
        self.place(relx=.5, rely=.47, anchor='center')
        self.lift()
        first = next((x[1] for x in self.rows if not x[1].get()), self.rows[0][1])
        first.focus_force()
        first.selection_range(0, 'end')

    @staticmethod
    def kept(noted):
        """The piles as they were typed: [(number, price, unit)]"""
        if not noted or noted.get('ask'):
            return []
        if noted.get('piles'):
            return [tuple(x) for x in noted['piles']]
        if 'pay' in noted:      # from before 2026.12.27.15
            return [(f'{noted.get("got", 1):g}', noted['pay'], noted['unit'])]
        return [('1', f'{noted["chaos"]:.3g}', 'c')]

    def word(self, parent, text, padx=0):
        w = tk.Label(parent, text=text, bg=CARD, fg=TEXT, font=(FONT, 13))
        w.pack(side='left', padx=padx)
        return w

    def entry(self, parent, text, width):
        e = theme.entry(parent, 14, width=width)
        e.insert(0, text)
        e.pack(side='left', padx=8, ipady=5)
        e.bind('<KeyRelease>', self.count)
        e.bind('<Return>', lambda _: self.save())
        e.bind('<Escape>', lambda _: self.close())
        return e

    def pile(self, got, pay, unit):
        r = tk.Frame(self.box, bg=CARD)
        r.pack(fill='x', pady=3)
        name = self.word(r, '')
        name.configure(fg=DIM, width=8, anchor='w')
        number = self.entry(r, got, 5)
        self.word(r, self.b.word, (0, 18))
        self.word(r, 'ทั้งกองจ่าย')
        price = self.entry(r, pay, 8)
        units = theme.Combobox(r, state='readonly', values=list(farm.UNITS), width=3, font=(FONT, 13))
        units.set(unit)
        units.bind('<<ComboboxSelected>>', self.count)
        units.pack(side='left')
        row = number, price, units, r, name
        theme.Button(r, text='✕', command=lambda: self.drop(row), size=10, pady=3, padx=9, bg=CARD, fg=DIM).pack(side='left', padx=(12, 0))
        self.rows.append(row)
        self.names()

    def names(self):
        for i, x in enumerate(self.rows, 1):
            x[4].configure(text=f'กองที่ {i}')

    def more(self):
        got, _, unit = (x.get() for x in self.rows[-1][:3])
        if len(self.rows) < 8:
            self.pile(got, '', unit)
            self.rows[-1][1].focus_set()

    def drop(self, row):
        if len(self.rows) == 1:
            row[1].delete(0, 'end')
        else:
            self.rows.remove(row)
            row[3].destroy()
            self.names()
        self.count()

    def typed(self):
        """([(number, price, unit)] of the piles with a price, the price of one or None)"""
        its, chaos, all_ = [], 0, 0
        for got, pay, unit, *_ in self.rows:
            many, paid = (runwin.number(x.get().strip().replace(',', '.')) for x in (got, pay))
            if many and many > 0 and paid is not None and paid >= 0 and pay.get().strip():
                its.append((f'{many:g}', f'{paid:g}', unit.get()))
                chaos += paid * (1 if unit.get() == 'c' else self.page.rates()[farm.UNITS[unit.get()]])
                all_ += many
        return its, chaos / all_ if all_ else None

    def usage(self):
        put, lasts = (x.get().strip() for x in self.uses)
        return int(put) if put.isdecimal() and int(put) <= 100 else self.put, int(lasts) if lasts.isdecimal() and 1 <= int(lasts) <= 1000 else self.lasts

    def count(self, _=None):
        page, b = self.page, self.b
        its, p = self.typed()
        if p is None:
            p = page.price(b)
        each = b.plan(1, *self.usage())[1]
        show = lambda x, digits: page.exact(x, digits) if p is not None else '–'
        for (big, small), text, what in zip(self.sums, (page.one(p) if p is not None else '–', show((p or 0) * each, 2)), (f'เฉลี่ย{b.word}ละ', 'ตกแมพละ')):
            runwin.put(big, text, big['fg'])
            runwin.put(small, what, DIM)

    def paste(self):
        """Prices out of the page of the trade site that the player copied."""
        try:
            text = self.clipboard_get()
        except tk.TclError:
            text = ''
        chaos, n = farm.read_prices(text, self.page.rates())
        if chaos is None:
            self.said.configure(text=f'อ่านราคาไม่ได้ (เจอ {n} ประกาศ ต้องมีอย่างน้อย 3) ลองรอให้ผลค้นหาขึ้นครบ แล้ว Ctrl+A, Ctrl+C ในหน้าเว็บอีกครั้ง หรือพิมพ์ราคาเอง', fg=RED)
            return
        pay, unit = farm.split(chaos, self.page.rates())
        while len(self.rows) > 1:
            self.drop(self.rows[-1])
        got, price, units, *_ = self.rows[0]
        for w, x in ((got, '1'), (price, pay)):
            w.delete(0, 'end')
            w.insert(0, x)
        units.set(unit)
        self.said.configure(text=f'ราคากลางของ 10 ประกาศที่ถูกสุด (อ่านได้ {n} ประกาศ)', fg=GREEN)
        self.count()

    def save(self):
        page, b, s = self.page, self.b, self.page.settings()
        put, lasts = self.usage()
        if put != self.put:
            dose = dict(s.get('dose', {}))
            dose[self.farm_set] = {**dose.get(self.farm_set, {}), b.key: put}
            page.save_settings(dose=dose)
        if lasts != self.lasts:
            page.save_settings(lasts={**s.get('lasts', {}), b.key: lasts})
        its, chaos = self.typed()
        old = s.get('noted', {}).get(b.key)
        if chaos is not None and its != self.kept(old):
            page.note(b, chaos, piles=its)
        elif chaos is None and old and not old.get('ask'):
            page.note(b, None)
        self.close()
        page.show()

    def forget(self):
        self.page.note(self.b, None)
        self.close()
        self.page.show()

    def close(self):
        self.shade.destroy()
        self.destroy()


class Shop(tk.Frame):
    """The sheet with the things to buy, over the map in progress: the farm goes on behind it."""
    WATCHED = 'noted', 'dose', 'lasts', 'sets', 'kinds'     # settings that a map's cost comes from

    def __init__(self, page, c):
        root = page.frame.winfo_toplevel()
        self.page, self.c, self.body, self.shade = page, c, None, theme.shade(root)
        super().__init__(root, bg=BG, padx=22, pady=16, highlightthickness=1, highlightbackground=theme.EDGE, highlightcolor=theme.EDGE)
        self.was = self.state()
        top = tk.Frame(self, bg=BG)
        top.pack(fill='x', pady=(0, 10))
        tk.Label(top, text='ซื้อของ', bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left')
        self.name = tk.Label(top, bg=BG, fg=DIM, font=(FONT, 13))
        self.name.pack(side='left', padx=12)
        theme.Button(top, text='✕', command=self.close, size=12, pady=4, padx=11, bg=SOFT, fg=TEXT).pack(side='right')
        tk.Frame(self, bg=BG, width=940).pack()
        self.fill()
        theme.round_off(self, 16, BG)
        self.shade.bind('<Button-1>', lambda _: self.close())
        self.bind('<Escape>', lambda _: self.close())
        self.place(relx=.5, rely=.49, anchor='center')
        self.lift()
        self.focus_force()

    def state(self):
        s = self.page.settings()
        return [s.get(k) for k in self.WATCHED]

    def fill(self):
        page, old = self.page, self.body
        self.body = f = tk.Frame(self, bg=BG)
        self.name.configure(text=farm.named(self.c.key, page.kind(self.c)))
        cells, note = page.basket(f, self.c)
        row = tk.Frame(f, bg=BG)
        row.pack(fill='x', pady=(12, 0))
        for big, small, colour in cells:
            w = tk.Frame(row, bg=BG)
            w.pack(side='left', padx=(0, 36))
            tk.Label(w, text=big, bg=BG, fg=colour, font=(FONT, 20, 'bold')).pack(anchor='w')
            tk.Label(w, text=small, bg=BG, fg=DIM, font=(FONT, 11)).pack(anchor='w')
        theme.Button(row, text='ฟาร์มต่อ', command=self.close, size=15, pady=9, padx=30).pack(side='right')
        tk.Label(f, text='แก้ราคาหรือชุด: ใช้กับแมพถัดไป' + (f' · {note}' if note else ''), bg=BG, fg=DIM, font=(FONT, 11)).pack(anchor='w', pady=(8, 0))
        if old:
            old.destroy()
        f.pack(fill='x')

    def close(self, again=True):
        """again: draws the page behind once more"""
        page, page.shop = self.page, None
        if self.state() != self.was:
            page.rounds.reprice(self.c)
        self.shade.destroy()
        self.destroy()
        if again:
            page.show()


class Risks(tk.Frame):
    """The sheet with the modifiers of waystones to leave out, for the trade site and the search box of the stash"""

    def __init__(self, page):
        root = page.frame.winfo_toplevel()
        self.page, self.shade = page, theme.shade(root)
        super().__init__(root, bg=CARD, padx=26, pady=20, highlightthickness=1, highlightbackground=theme.EDGE, highlightcolor=theme.EDGE)
        ids, revive = page.avoided()
        self.good = page.suggested()
        top = tk.Frame(self, bg=CARD)
        top.pack(fill='x')
        w = tk.Frame(top, bg=CARD)
        w.pack(side='left')
        tk.Label(w, text='ม็อดแมพที่ไม่เอา', bg=CARD, fg=TEXT, font=(FONT, 17, 'bold')).pack(anchor='w')
        tk.Label(w, text='ติ๊กอันที่ build ของคุณแพ้ทาง ปุ่มเทรดกับ regex จะตัดให้ · ยิ่งตัดเยอะ ของยิ่งน้อยและแพงขึ้น', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
        theme.Button(top, text='✕', command=self.close, size=12, pady=4, padx=11, bg=SOFT, fg=TEXT).pack(side='right', anchor='n', padx=(30, 0))
        grid = tk.Frame(self, bg=CARD)
        grid.pack(fill='x', pady=(14, 0))
        self.picked = {}
        for column, (group, its) in enumerate(farm.RISKS):
            f = tk.Frame(grid, bg=CARD)
            f.grid(row=0, column=column, sticky='nw', padx=(0 if not column else 26, 0))
            tk.Label(f, text=group, bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(anchor='w', pady=(0, 4))
            for i, what in its:
                v = self.picked[i] = tk.BooleanVar(self, value=i in ids)
                theme.check(f, what, v, self.count, size=12).pack(anchor='w', pady=2)
        self.revive = tk.BooleanVar(self, value=bool(revive))
        theme.check(self, 'ต้องตายได้อย่างน้อย 1 ครั้ง (แมพ 6 ม็อดตายครั้งเดียวจบ แต่ต้อง 6 ม็อดถึงใส่แท็บเล็ตได้ 3 ใบ)', self.revive, self.count, size=12).pack(anchor='w', pady=(14, 0))
        name = page.hero()[1]
        names = {i: what for _, its in farm.RISKS for i, what in its}
        why = '  ·  '.join(f'{names[i]} ({x})' for i, x in self.good.items() if x)
        self.why = tk.Label(self, bg=CARD, fg=GREEN, font=(FONT, 12), wraplength=790, justify='left')
        self.why.words = (f'แนะนำจาก build "{name}" ให้แล้ว' if name else 'ยังไม่มี build ของคุณ จึงแนะนำอันที่อันตรายกับทุก build · เพิ่มที่หน้า Build เพื่อให้ตรงขึ้น') + (f'\nเพิ่มจากชุดปกติ: {why}' if why else '')
        self.why.pack(anchor='w', pady=(12, 0))
        self.said = tk.Label(self, bg=CARD, font=(FONT, 11))
        self.said.pack(anchor='w', pady=(6, 0))
        r = tk.Frame(self, bg=CARD)
        r.pack(fill='x', pady=(12, 0))
        theme.Button(r, text='บันทึก', command=self.save, size=14, pady=8, padx=34).pack(side='right')
        theme.Button(r, text='ยกเลิก', command=self.close, size=13, pady=8, padx=18, bg=SOFT, fg=TEXT, bold=False).pack(side='right', padx=8)
        theme.Button(r, text='แนะนำตาม build', command=lambda: self.pick(self.good), size=11, pady=6, padx=12, bg=SOFT, fg=TEXT, bold=False).pack(side='left')
        theme.Button(r, text='เอาออกหมด', command=lambda: self.pick(()), size=11, pady=6, padx=12, bg=SOFT, fg=TEXT, bold=False).pack(side='left', padx=6)
        theme.round_off(self, 16, BG)
        self.count()
        self.shade.bind('<Button-1>', lambda _: self.close())
        self.bind('<Escape>', lambda _: self.close())
        self.place(relx=.5, rely=.47, anchor='center')
        self.lift()
        self.focus_force()

    def ids(self):
        return [i for i, v in self.picked.items() if v.get()]

    def pick(self, ids):
        for i, v in self.picked.items():
            v.set(i in ids)
        self.count()

    def count(self):
        n, same = len(self.ids()), set(self.ids()) == set(self.good)
        self.why.configure(text=self.why.words if same else 'เลือกเองอยู่ · กด "แนะนำตาม build" เพื่อให้โปรแกรมเลือกให้', fg=GREEN if same else DIM)
        no_room = farm.Spec('Waystone', tier=16, props={'pack': 20}, corrupted=True).without(self.ids()).brief(self.page.labels())[1]
        self.said.configure(text=f'ตัด {n} ม็อด' + (' · ของอาจเหลือน้อยมาก' if n > 10 else '') + (f' · ช่องค้นหาในคลังสั้น regex ใส่ได้แค่ {n - no_room} ม็อดแรก' if no_room else ''), fg=GOLD if n > 10 else DIM)

    def save(self):
        self.page.save_settings(avoid=None if set(self.ids()) == set(self.good) else self.ids(), revive=self.revive.get())
        self.close()
        self.page.show()

    def close(self):
        self.shade.destroy()
        self.destroy()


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
