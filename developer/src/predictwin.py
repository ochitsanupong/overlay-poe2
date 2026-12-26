"""The page of price guesses: how far to trust them today, the items, and what the player bought. The numbers come from predict.py."""
import time
import tkinter as tk

from tkinter import simpledialog, ttk

import predict
import theme

from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

SORT = {'น่าจะขึ้น': 'up', 'น่าจะลง (ควรขาย)': 'down', 'ราคานิ่ง': 'calm', 'ซื้อขายเยอะ': 'trade'}
PRICE = {'ทุกราคา': 1e9, 'ไม่เกิน 10 div': 10, 'ไม่เกิน 1 div': 1, 'ไม่เกิน 0.2 div': .2}
COLOUR = {'up': GREEN, 'down': RED, 'risk': '#ffb454', 'flat': DIM}
TRUST = {'some': ('วันนี้ตัวคาดการณ์พอมีสัญญาณ', GREEN), 'weak': ('วันนี้สัญญาณอ่อน อย่าลงหนัก', '#ffb454'), 'none': ('วันนี้เดาไม่ได้ดีกว่า "ราคาเท่าเดิม" อย่าเก็งตาม', RED)}
ROWS = 9


class Page:
    def __init__(self, frame, price_text, thai, settings, save_settings, art, pictures):
        self.frame, self.text_of, self.thai, self.save_settings, self.art, self.pictures = frame, price_text, thai, save_settings, art, pictures
        self.forecast = self.record = None
        self.divine, self.league = 25, 'Conquerors of Wraeclast'
        saved = settings()
        top = theme.card(frame, padx=14, pady=8)
        top.pack(fill='x', pady=(0, 8))
        self.head = tk.Label(top, bg=CARD, fg=DIM, font=(FONT, 14, 'bold'), anchor='w')
        self.head.pack(fill='x')
        self.sub = tk.Label(top, bg=CARD, fg=TEXT, font=(FONT, 10), anchor='w', justify='left', wraplength=940)
        self.sub.pack(fill='x')
        row = tk.Frame(top, bg=CARD)
        row.pack(fill='x', pady=(6, 0))
        self.boxes = {}
        for key, name, values, width in (('guess_sort', 'แสดง', SORT, 18), ('guess_price', 'ราคาต่อชิ้น', PRICE, 16)):
            tk.Label(row, text=name, bg=CARD, fg=DIM, font=(FONT, 10)).pack(side='left', padx=(0, 6))
            b = self.boxes[key] = ttk.Combobox(row, state='readonly', values=list(values), width=width, font=(FONT, 10))
            b.set(saved.get(key) if saved.get(key) in values else next(iter(values)))
            b.pack(side='left', padx=(0, 16))
            b.bind('<<ComboboxSelected>>', self.change)
        self.rows = tk.Frame(frame, bg=BG)
        self.rows.pack(fill='x')
        self.mine = theme.card(frame, padx=14, pady=8)
        self.mine.pack(fill='x', pady=(4, 0))
        self.foot = tk.Label(frame, bg=BG, fg=DIM, font=(FONT, 9), anchor='w', justify='left', wraplength=980,
                             text='ราคาย้อนหลัง 7 วันจาก poe.ninja วัดเป็น divine · ช่วง 80% คือช่วงที่ราคาพรุ่งนี้น่าจะตกอยู่ราว 8 ใน 10 ครั้ง · ไม่รู้ข่าวแพตช์หรือไกด์ใหม่ที่ทำให้ราคากระโดด · ยังไม่หักส่วนต่างซื้อขายและทองที่ใช้แลก')
        self.foot.pack(fill='x', pady=(4, 0))
        self.show()

    def change(self, _=None):
        for b in self.boxes.values():
            b.selection_clear()
        self.save_settings(**{k: b.get() for k, b in self.boxes.items()})
        self.show()

    def update(self, league, data, divine):
        lines = {i['name']: i for i in [i for items in data['items'].values() for i in items] + data.get('extra', [])}
        self.divine, self.league = divine, data.get('league') or self.league
        self.forecast = predict.Forecast(lines.values(), divine)
        self.record = predict.Record(league)
        self.record.see(self.forecast)
        self.show()

    def show(self):
        for box in (self.rows, self.mine):
            for c in box.winfo_children():
                c.destroy()
        f = self.forecast
        if not f:
            self.head.configure(text='รอราคาย้อนหลัง')
            self.sub.configure(text='จะขึ้นหลังโหลดราคาเสร็จ')
            tk.Label(self.mine, text='ของที่ถืออยู่', bg=CARD, fg=ACCENT, font=(FONT, 11, 'bold')).pack(anchor='w')
            return
        text, colour = TRUST[f.skill]
        self.head.configure(text=text, fg=colour)
        if f.count < 30:
            say = f'มีของที่ซื้อขายมากพอแค่ {f.count} ชนิด ยังทดสอบไม่ได้'
        else:
            say = f'ทดสอบย้อนหลังกับวันล่าสุดที่โมเดลไม่เคยเห็น: ' + (f'ทายทิศถูก {f.hits} จาก {f.tried} ครั้ง ({f.hits / f.tried:.0%})' if f.tried else 'ไม่มีชิ้นที่กล้าทาย') + f' · คลาดเคลื่อน{"น้อย" if f.edge > 0 else "มาก"}กว่าเดาว่าราคาเท่าเดิม {abs(f.edge):.0%}'
        hits, tried = self.record.score()
        say += f'\nผลจริงที่เคยทายไว้ในเครื่องนี้: ' + (f'ถูกทิศ {hits} จาก {tried} ครั้ง ({hits / tried:.0%})' if tried else 'ยังไม่มี จะเริ่มนับเมื่อเปิดโปรแกรมข้ามวัน') + ' · เดาสุ่มจะถูกราว 50%'
        self.sub.configure(text=say)
        for i in f.ranked(PRICE[self.boxes['guess_price'].get()], SORT[self.boxes['guess_sort'].get()])[:ROWS]:
            self.row(i)
        self.holdings()

    def picture(self, parent, name, size=32):
        p = self.art.get(self.pictures.get(name), size, size, CARD)
        w = tk.Label(parent, bg=CARD, bd=0, **({'image': p} if p else {'width': 4}))
        w.picture = p
        return w

    def row(self, i):
        low, mid, high = self.forecast.of(i)
        word, kind = self.forecast.verdict(i)
        f = theme.card(self.rows, padx=10, pady=3)
        f.pack(fill='x', pady=(0, 4))
        for c, w in enumerate((46, 250, 100, 130, 160, 170)):
            f.columnconfigure(c, minsize=w, weight=1 if c == 1 else 0)
        self.picture(f, i.name).grid(row=0, column=0, rowspan=2)
        name = self.thai.get(i.name, i.name)

        def put(col, a, b, colour=TEXT, size=10):
            tk.Label(f, text=a, bg=CARD, fg=colour, font=(FONT, size, 'bold'), anchor='w').grid(row=0, column=col, sticky='sw')
            tk.Label(f, text=b, bg=CARD, fg=DIM, font=(FONT, 9), anchor='w').grid(row=1, column=col, sticky='nw')
        put(1, name if len(name) < 32 else name[:31] + '…', i.name if name != i.name else 'ซื้อขาย ' + self.text_of(i.volume))
        put(2, self.text_of(i.chaos), 'ต่อชิ้น', GOLD)
        self.line(f, i).grid(row=0, column=3, rowspan=2)
        put(4, f'พรุ่งนี้ {mid:+.0%}', f'ช่วง 80%: {low:+.0%} ถึง {high:+.0%}', TEXT if abs(mid) < .03 else GREEN if mid > 0 else RED)
        put(5, word, f'7 วัน {i.levels[-1] - 1:+.0%}', COLOUR[kind])
        theme.Button(f, text='จดว่าซื้อ', command=lambda: self.buy(i), size=9, pady=3, padx=9, bg=SOFT, fg=TEXT, bold=False).grid(row=0, column=6, rowspan=2)

    def line(self, parent, i):
        w, h = 116, 34
        c = tk.Canvas(parent, width=w, height=h, bg=CARD, highlightthickness=0)
        low, high = min(i.levels), max(i.levels)
        p = [(3 + (w - 6) * k / (len(i.levels) - 1), h - 4 - (h - 8) * (v - low) / ((high - low) or 1)) for k, v in enumerate(i.levels)]
        c.create_line(p, fill=GREEN if i.levels[-1] >= 1 else RED, width=2)
        return c

    def buy(self, i):
        n = simpledialog.askinteger('จดว่าซื้อ', f'{self.thai.get(i.name, i.name)}\nซื้อกี่ชิ้น? (จดไว้เทียบราคาเท่านั้น โปรแกรมไม่ได้ซื้อให้)', parent=self.frame.winfo_toplevel(), minvalue=1, maxvalue=100000, initialvalue=1)
        if n:
            self.record.buy(i.name, i.divines, n)
            self.show()

    def holdings(self):
        now = {i.name: i for i in self.forecast.items}
        held = self.record.held
        paid = sum(h['divines'] * h['n'] for h in held if h['name'] in now)
        worth = sum(now[h['name']].divines * h['n'] for h in held if h['name'] in now)
        top = tk.Frame(self.mine, bg=CARD)
        top.pack(fill='x')
        tk.Label(top, text='ของที่ถืออยู่', bg=CARD, fg=ACCENT, font=(FONT, 11, 'bold')).pack(side='left')
        if paid:
            tk.Label(top, text=f'ลงไป {paid:.2f} div → ตอนนี้ {worth:.2f} div ({worth / paid - 1:+.0%})', bg=CARD, fg=GREEN if worth >= paid else RED, font=(FONT, 10, 'bold')).pack(side='right')
        if not held:
            tk.Label(self.mine, text='กด "จดว่าซื้อ" เพื่อติดตามกำไรขาดทุน จะลองจดโดยไม่ซื้อจริงเพื่อทดสอบก่อนก็ได้', bg=CARD, fg=DIM, font=(FONT, 10), anchor='w').pack(fill='x')
        for k, h in list(enumerate(held))[-4:]:
            r = tk.Frame(self.mine, bg=CARD)
            r.pack(fill='x', pady=1)
            self.picture(r, h['name'], 22).pack(side='left')
            i = now.get(h['name'])
            tk.Label(r, text=f'{self.thai.get(h["name"], h["name"])} ×{h["n"]}   ซื้อที่ {h["divines"]:.3g} div เมื่อ {time.strftime("%d/%m %H:%M", time.localtime(h["time"]))}', bg=CARD, fg=TEXT, font=(FONT, 10)).pack(side='left', padx=6)
            theme.Button(r, text='✕', command=lambda k=k: (self.record.drop(k), self.show()), size=8, pady=1, padx=7, bg=SOFT, fg=RED).pack(side='right')
            change = i.divines / h['divines'] - 1 if i else None
            tk.Label(r, text='ไม่มีราคา' if change is None else f'{i.divines:.3g} div  {change:+.0%}', bg=CARD, fg=DIM if change is None else GREEN if change >= 0 else RED, font=(FONT, 10, 'bold')).pack(side='right', padx=8)
