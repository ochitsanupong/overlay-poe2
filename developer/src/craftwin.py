"""The crafting part of the window: the copied item, the modifiers to keep and to get, and the steps. All the thinking is in craft.py."""
import tkinter as tk
from tkinter import ttk

import art
import craft
import lang
import theme
from theme import ACCENT, BG, BLUE, CARD, DIM, EDGE, FONT, GOLD, GREEN, RED, SOFT, TEXT

NIGHT = '#09090b'         # behind pictures of items
MOST = 60       # letters of a modifier in the lists


class Window:
    def __init__(self, root, frame, prices, price_text):
        """frame: where it lives; prices: () -> {English name: chaos}; price_text: (chaos) -> text"""
        self.root, self.prices, self.price_text = root, prices, price_text
        self.data = craft.Data()
        self.w, self.item = frame, None
        self.others = []        # other pages to tell about new pictures
        self.art = art.Art(root, self.pictures)
        self.empty()

    def empty(self):
        self.build()
        self.head.configure(text='ช่วยคราฟต์')
        self.hint()

    def hint(self):
        way = self.key.strip(' ()') or 'ปุ่ม "อ่านไอเทม"'
        self.sub.configure(text=f'1. ชี้ไอเทมธรรมดา เมจิก หรือแรร์ในเกม   2. กด Ctrl+Alt+C   3. กด {way} แล้วเลือกม็อดที่อยากได้ที่นี่')

    def pictures(self):
        """New pictures came: show them where they belong."""
        for f in self.others:
            f()
        if self.item and self.w and self.w.winfo_exists():
            self.face()
            at = self.plan.yview()[0]
            self.update()
            self.plan.yview_moveto(at)

    def face(self):
        b = self.data.bases[self.item.base]
        self.photo = self.art.get(b['art'], 74, 74, NIGHT)
        if self.photo:
            self.icon.configure(image=self.photo, width=74, height=74)

    def open(self, text=None):
        """Shows the item of a copied text, or the one in the clipboard."""
        try:
            text = text or self.root.clipboard_get()
        except tk.TclError:
            text = ''
        self.build()
        try:
            self.item = craft.parse(text, self.data)
        except craft.Problem as e:
            self.item = None
            self.head.configure(text='ยังไม่มีไอเทม', fg=RED)
            self.sub.configure(text=str(e))
            return
        self.wants, self.pool = [], self.data.pool(self.item)
        self.show_item()

    key = ''        # ' (F7)', the key that does the same as the button

    def key_name(self):
        if self.reads.winfo_exists():
            self.reads.configure(text='อ่านไอเทม' + self.key)
        if not self.item:
            self.hint()

    def build(self):
        for c in self.w.winfo_children():
            c.destroy()
        w = self.w
        top = theme.card(w, padx=12, pady=8)
        top.pack(fill='x', pady=(0, 8))
        self.icon = tk.Label(top, bg=CARD, bd=0)
        self.icon.pack(side='left', padx=(0, 12))
        self.reads = theme.Button(top, text='อ่านไอเทม' + self.key, command=self.open)
        self.reads.pack(side='right')
        self.head = tk.Label(top, bg=CARD, fg=ACCENT, font=(FONT, 14, 'bold'), anchor='w')
        self.head.pack(fill='x')
        self.sub = tk.Label(top, bg=CARD, fg=DIM, font=(FONT, 10), anchor='w', justify='left', wraplength=620)
        self.sub.pack(fill='x')
        body = tk.Frame(w, bg=BG)
        body.pack(fill='both', expand=True)
        body.columnconfigure(0, weight=1, uniform='x')
        body.columnconfigure(1, weight=1, uniform='x')
        body.rowconfigure(0, weight=1)
        self.left = tk.Frame(body, bg=BG)
        self.left.grid(row=0, column=0, sticky='nsew', padx=(0, 6))
        right = theme.card(body)
        right.grid(row=0, column=1, sticky='nsew', padx=(6, 0))
        bar = ttk.Scrollbar(right)
        bar.pack(side='right', fill='y')
        self.plan = tk.Text(right, bg=CARD, fg=TEXT, font=(FONT, 10), wrap='word', relief='flat', padx=14, pady=10, spacing1=2, spacing3=2, yscrollcommand=bar.set, state='disabled', highlightthickness=0)
        self.plan.pack(fill='both', expand=True)
        bar.configure(command=self.plan.yview)
        for tag, o in (('title', dict(font=(FONT, 13, 'bold'), foreground=ACCENT)), ('step', dict(font=(FONT, 11, 'bold'), foreground=TEXT, spacing1=10)), ('use', dict(foreground=BLUE, lmargin1=18, lmargin2=54)),
                       ('text', dict(lmargin1=18, lmargin2=18)), ('chance', dict(foreground=DIM, lmargin1=18, lmargin2=18)), ('risk', dict(foreground=RED, lmargin1=18, lmargin2=18)),
                       ('good', dict(foreground=GREEN, lmargin1=18, lmargin2=18)), ('dim', dict(foreground=DIM, lmargin1=8, lmargin2=18)), ('bad', dict(foreground=RED, lmargin1=8, lmargin2=18)), ('mid', dict(justify='center'))):
            self.plan.tag_configure(tag, **o)

    def label(self, text, colour=ACCENT):
        tk.Label(self.left, text=text, bg=BG, fg=colour, font=(FONT, 10, 'bold'), anchor='w').pack(fill='x', pady=(6, 2))

    def show_item(self):
        it = self.item
        n = {p: sum(m.p == p for m in it.mods) for p in (1, 0)}
        kind = {'normal': 'ธรรมดา', 'magic': 'เมจิก', 'rare': 'แรร์', 'unique': 'ยูนิค'}[it.rarity]
        self.face()
        self.head.configure(text=it.name if it.name == it.base else f'{it.name} · {it.base}')
        self.sub.configure(text=f'{kind} · เลเวลไอเทม {it.level} · พรีฟิกซ์ {n[1]}/{it.full} · ซัฟฟิกซ์ {n[0]}/{it.full}')
        self.label('ม็อดบนไอเทม — ติ๊กตัวที่อยากเก็บ')
        self.keep = []
        for m in it.mods:
            tier = f' T{m.tier}/{m.of}' if m.tier else ''
            flags = ''.join(f' [{t}]' for f, t in (('fractured', 'แตกร้าว'), ('desecrated', 'สามานย์'), ('crafted', 'คราฟท์')) if f in m.flags)
            v = tk.BooleanVar(self.w, value='fractured' in m.flags or bool(m.tier and m.tier <= 3))
            self.keep.append((m, v))
            theme.check(self.left, f'{"P" if m.p else "S" if m.p == 0 else "?"}{tier}{flags}  {short(m.text)}', v, self.update, fg=TEXT if m.p is not None else RED,
                        state='disabled' if 'fractured' in m.flags else 'normal').pack(fill='x')
        if not it.mods:
            tk.Label(self.left, text='(ไม่มีม็อดที่คราฟต์ได้)', bg=BG, fg=DIM, font=(FONT, 10), anchor='w').pack(fill='x')
        self.label('ม็อดที่อยากได้ — เลือกเทียร์ต่ำสุดที่รับได้')
        self.box = tk.Frame(self.left, bg=BG)
        self.box.pack(fill='x')
        self.label('ม็อดที่ออกกับชิ้นนี้ได้ — ดับเบิลคลิกเพื่อเลือก')
        self.find = tk.StringVar(self.w)
        self.find.trace_add('write', lambda *_: self.fill())
        e = theme.entry(self.left, 11, textvariable=self.find, bg=CARD, fg=TEXT, insertbackground=ACCENT, justify='left')
        e.pack(fill='x', pady=(0, 4), ipady=4)
        both = tk.Frame(self.left, bg=BG)
        both.pack(fill='both', expand=True)
        both.rowconfigure(1, weight=1)
        self.lists = {}
        for col, p in enumerate((1, 0)):
            both.columnconfigure(col, weight=1, uniform='l')
            tk.Label(both, text=craft.SIDE[p], bg=BG, fg=BLUE, font=(FONT, 10, 'bold'), anchor='w').grid(row=0, column=col, sticky='w')
            b = tk.Listbox(both, bg=CARD, fg=TEXT, font=(FONT, 9), relief='flat', highlightthickness=1, highlightbackground=EDGE, highlightcolor=EDGE, selectbackground=ACCENT, selectforeground=BG, activestyle='none', exportselection=False)
            b.grid(row=1, column=col, sticky='nsew', padx=(0, 4) if col == 0 else (4, 0))
            theme.round_off(b, 10)
            b.bind('<Double-Button-1>', lambda e, p=p: self.pick(p))
            b.bind('<Return>', lambda e, p=p: self.pick(p))
            self.lists[p] = b, []
        self.fill()
        self.show_wants()
        self.update()

    def fill(self):
        words = self.find.get().lower().split()
        for p, (box, shown) in self.lists.items():
            shown[:] = sorted((f for f in self.pool.values() if f.p == p and all(w in f.text.lower() for w in words)), key=lambda f: (f.special, not f.random, f.group, f.text))
            box.delete(0, 'end')
            for f in shown:
                box.insert('end', ('[สามานย์] ' if f.special else '' if f.random else '[เอสเซนส์] ') + short(f.text))
            for i, f in enumerate(shown):
                if f.special or not f.random:
                    box.itemconfigure(i, foreground=GREEN if f.special else BLUE)

    def pick(self, p):
        box, shown = self.lists[p]
        if box.curselection():
            f = shown[box.curselection()[0]]
            if all(w.family is not f for w in self.wants):
                tiers = f.random or f.mods
                tiers = sorted(tiers, key=lambda m: -m['l'])
                self.wants.append(craft.Want(f, tiers[min(2, len(tiers) - 1)]))
                self.show_wants()
                self.update()

    def show_wants(self):
        for c in self.box.winfo_children():
            c.destroy()
        if not self.wants:
            tk.Label(self.box, text='(ยังไม่ได้เลือก)', bg=BG, fg=DIM, font=(FONT, 10), anchor='w').pack(fill='x')
        for w in self.wants:
            row = tk.Frame(self.box, bg=BG)
            row.pack(fill='x', pady=1)
            theme.Button(row, text='✕', command=lambda w=w: self.drop(w), bg=SOFT, fg=RED, size=9, padx=8, pady=3).pack(side='left')
            tk.Label(row, text='P' if w.p else 'S', bg=BG, fg=BLUE, font=(FONT, 10, 'bold'), width=2).pack(side='left')
            tiers = sorted(w.family.random or w.family.mods, key=lambda m: -m['l'])
            names = [f'T{i}+ (เลเวล {m["l"]})  {short(m["t"])}' for i, m in enumerate(tiers, 1)]
            c = theme.Combobox(row, values=names, state='readonly', font=(FONT, 10))
            c.current(tiers.index(w.m))
            c.pack(side='left', fill='x', expand=True)
            c.bind('<<ComboboxSelected>>', lambda e, w=w, c=c, t=tiers: self.tier(w, t[c.current()], c))

    def result(self, planner, done):
        """A card at the top of the plan like the one in the game: the item as it will be, or as it is now."""
        it, big = self.item, self.data.bases[self.item.base]['art']
        mods = planner.keep + planner.trash if done else it.mods
        c = theme.round_off(tk.Frame(self.plan, bg=NIGHT, highlightthickness=2, highlightbackground=ACCENT, padx=12, pady=10), 14)
        photo = self.art.get(big, 120, 190, NIGHT)
        tk.Label(c, bg=NIGHT, fg='#cdbfe0', font=(FONT, 9), **({'image': photo} if photo else {'text': 'กำลังโหลดรูป...' if big and self.art.files.get(big, 0) == 0 else 'ไม่มีรูป', 'width': 14, 'height': 7})).pack(side='left', padx=(0, 12))
        side = tk.Frame(c, bg=NIGHT)
        side.pack(side='left', fill='both', expand=True)

        def line(text, colour, size=9, bold=False):
            tk.Label(side, text=text, bg=NIGHT, fg=colour, font=(FONT, size, 'bold' if bold else 'normal'), wraplength=300, justify='left', anchor='w').pack(fill='x')
        line('ตัวอย่างไอเทมที่จะได้' if done else 'ไอเทมตอนนี้', '#b9a6e6', 9)
        line(it.base, GOLD, 13, True)
        for m in sorted(mods, key=lambda m: -(m.p or 0)):
            old = any(m is o for o in it.mods)
            spare = done and any(m is o for o in planner.trash)
            line(('  ' if old else '✦ ') + short(m.text, 90) + ('  (ติดมา ไม่ได้เลือก)' if spare else ''), '#7d778c' if spare else '#cfd6ff' if old else '#c9a2ff', 9, not old)
        if not mods:
            line('ยังไม่มีม็อด', '#7d778c')
        self.plan.window_create('end', window=c, padx=0, pady=4)
        self.plan.insert('end', '\n')

    def tier(self, w, m, box):
        box.selection_clear()
        self.wants[self.wants.index(w)] = craft.Want(w.family, m)
        self.show_wants()
        self.update()

    def drop(self, w):
        self.wants.remove(w)
        self.show_wants()
        self.update()

    def update(self):
        planner = craft.Planner(self.data, self.item, [m for m, v in self.keep if v.get()], self.wants)
        plan = planner.make()
        t = self.plan
        t.configure(state='normal')
        t.delete('1.0', 'end')

        def say(text, tag):
            t.insert('end', text + '\n', tag)
        self.result(planner, bool(plan.steps) and not plan.problems)
        if plan.problems:
            say('ทำตามนี้ยังไม่ได้', 'title')
            for p in plan.problems:
                say('• ' + p, 'bad')
        elif not plan.steps:
            say('เลือกม็อดที่อยากได้ทางซ้าย แล้วขั้นตอนจะขึ้นที่นี่', 'title')
        if plan.steps and not plan.problems:
            plan.other = [lang.tidy(x) for x in plan.other]
            prices = self.prices()
            total, none = craft.cost(plan, prices)
            say(f'ความยาก: {craft.grade(plan)}', 'title')
            say(f'ค่าของถ้าทำผ่านทุกขั้นในครั้งเดียว: {self.price_text(total)}' + (' ขึ้นไป' if none else ''), 'good')
            say('ถ้าพลาดและต้องลองใหม่ ค่าใช้จ่ายจะเพิ่มตามจำนวนครั้ง', 'dim')
            for i, s in enumerate(plan.steps, 1):
                say(f'{i}. {s.title}', 'step')
                for n, c in s.uses:
                    th = self.data.names.get(n, n)
                    icon = self.art.get(self.data.art.get(n), 28, 28, CARD)
                    t.insert('end', '' if icon else '• ', 'use')
                    if icon:
                        t.image_create('end', image=icon, padx=4)
                        t.tag_add('use', 'end-2c')
                    say(th + (f' ({n})' if th != n else '') + (f' ×{c}' if c > 1 else '') + '  —  ' + (self.price_text(prices[n]) if n in prices else 'ไม่มีราคา'), 'use')
                if s.text:
                    say(s.text, 'risk' if s.risk else 'text')
                if s.chance:
                    say('โอกาส: ' + s.chance, 'chance')
        if plan.other and not plan.problems:
            say('ทางเลือกอื่น', 'step')
            for o in dict.fromkeys(plan.other):
                say('• ' + o, 'dim')
        if plan.steps and not plan.problems:
            say('หมายเหตุ', 'step')
            for n in dict.fromkeys(plan.notes):
                say('• ' + n, 'dim')
            say(f'• ข้อมูลม็อดของแพตช์ {self.data.version} ยังไม่รวม Alloy และอารมณ์กลั่นของจิวเวล ก่อนคราฟต์ของแพงควรลองใน Craft of Exile ก่อน', 'dim')
        t.configure(state='disabled')


def short(text, most=MOST):
    text = text.replace('\n', ' / ')
    return text if len(text) <= most else text[:most - 1] + '…'
