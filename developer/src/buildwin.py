"""The page with the versions of the character: takes one in from a link or the clipboard, and a side by side view of two of them."""
import pathlib
import threading
import time
import tkinter as tk
import webbrowser

from PIL import Image, ImageTk

import builds
import deathwin
import prices
import theme
from runwin import cut, entry, sure
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

ROWS = 12       # versions in the list at once
HOW = 'ช่องลิงก์รับ: pobb.in, maxroll, pob.codes, poe2db, pastebin หรือโค้ด PoB\n\nตัวละครใน poe.ninja: เปิดหน้านั้น กดคัดลอกโค้ด PoB แล้วมาวางที่นี่'
NINJA = 'poe.ninja ไม่เปิดให้โปรแกรมอื่นดึง build จากลิงก์: เปิดหน้านั้น กดคัดลอกโค้ด Path of Building แล้ววางโค้ดในช่องนี้แทน'
RARE = {'unique': '#d98b4a', 'relic': '#d98b4a', 'rare': '#e8dc6a', 'magic': '#8f9bff', 'normal': '#d5d0df'}
VIEWS = (('stats', 'ค่าพลัง'), ('gear', 'ของสวมใส่'), ('skills', 'สกิล'), ('nodes', 'Passive'))
A, B = '#7fc4ff', '#ffb46b'      # colours of the two sides


ICON = 22       # px


class Page:
    def __init__(self, frame, settings, save_settings):
        self.stage = theme.Stage(frame)
        self.stage.pack(fill='both', expand=True)
        self.frame, self.settings, self.save_settings = frame, settings, save_settings
        self.duel, self.part, self.every, self.pair = False, 'stats', False, [None, None]       # duel: the side by side view; part: of VIEWS; every: also what is the same
        self.typed = {}         # {side: what is in its box}, kept when it did not work
        self.details = {}       # {time of a version: builds.detail()}
        self.store, self.view, self.other, self.at = builds.Store(), None, None, 0      # view, other: versions that are compared
        self.said, self.busy = ('', DIM), False
        self.falling = False        # the deaths are shown
        sheet = Image.open(pathlib.Path(__file__).parent / 'stats.png')     # one square for each of STATS, and one for skills; drawn for this program
        n = sheet.height
        keys = [s[0] for s in builds.STATS] + ['skill']
        self.icons = {k: ImageTk.PhotoImage(sheet.crop((i * n, 0, i * n + n, n)).resize((ICON, ICON), Image.LANCZOS)) for i, k in enumerate(keys)}
        self.falls = deathwin.Falls(self)
        self.show()

    def say(self, text, colour):
        self.said = text, colour
        if colour == GREEN:
            self.typed = {}
        self.show()

    def paste(self):
        try:
            text = self.frame.clipboard_get()
        except tk.TclError:
            text = ''
        self.load(text)

    def load(self, text, side=None):
        """A link, a code or the text of a page. side: 0 or 1 for a side of the comparison, else it is a version of the player's own."""
        text = text.strip()
        self.typed = {side: text}
        link = builds.PROFILE.search(text) if len(text) < 500 else None
        raw = builds.site(text)
        if raw and not self.busy:
            self.busy = True
            self.say('กำลังโหลด build จากลิงก์…', GOLD)
            box = []
            threading.Thread(target=self.fetch, args=(raw, box), daemon=True).start()
            self.wait(box, text, side)
        elif link and not builds.read(text):
            self.save_settings(profile=link[0])
            self.say(NINJA + ' (จำลิงก์ตัวละครไว้ที่ปุ่ม "เปิด poe.ninja" แล้ว)', GOLD)
        elif 'poe.ninja' in text[:60]:
            self.say(NINJA, GOLD)
        elif text.startswith('http') and len(text) < 300 and not raw:
            self.say('ยังไม่รองรับเว็บนี้ ลองหาปุ่มคัดลอกโค้ด Path of Building ในหน้านั้น แล้ววางโค้ดแทน', RED)
        elif text:
            self.take(text, '', side)

    @staticmethod
    def fetch(url, box):
        try:
            box.append(prices.get(url, 5_000_000).decode('utf-8', 'replace'))
        except Exception as e:      # any trouble with the site
            print('build not loaded:', e)
            box.append(None)

    def wait(self, box, link, side=None):
        if not box:
            self.stage.after(150, lambda: self.wait(box, link, side))
            return
        self.busy = False
        if box[0] is None:
            self.say('โหลดจากลิงก์ไม่ได้ ลองคัดลอกโค้ด PoB มาวางแทน', RED)
        else:
            self.take(box[0], link, side)

    def take(self, text, link='', side=None):
        got = builds.read(text)
        if not got:
            self.say('อ่านไม่ได้: ต้องเป็นข้อความทั้งหน้าจาก poe.ninja หรือโค้ด PoB2 ที่คำนวณ stat ไว้แล้ว', RED)
            return
        if side is not None:
            v = next((o for o in self.store.all if o['stats'] == got['stats'] and o['code'] == got.get('code', '')), None)
            if not v:
                name = (got.get('class') or 'Build') + (' · ' + link.split('//')[-1].split('?')[0] if link else ' · จากโค้ด')
                v = self.store.add({**got, 'guide': True}, name, link)
            self.pair[side] = v
            self.say(f'โหลดแล้ว: {v["name"]}', GREEN)
            return
        last = next((v for v in self.store.all if not v.get('guide')), None)
        if last and last['stats'] == got['stats']:
            self.say('เหมือนเวอร์ชันล่าสุดทุกค่า จึงไม่ได้เพิ่ม', GOLD)
            return
        page = builds.PROFILE.search(text) if got['source'] == 'poe.ninja' else None
        self.view, self.other, self.at = self.store.add(got, '', link or (page[0] if page else (self.settings().get('profile') or next((v['link'] for v in self.store.all if builds.PROFILE.match(v['link'])), '')) if got['source'] == 'poe.ninja' else '')), None, 0
        self.say(f'บันทึกแล้ว อ่านได้ {len(got["stats"])} ค่า {len(got["skills"])} สกิล · ตั้งชื่อเวอร์ชันได้ด้านล่าง', GREEN)

    def pick(self, v):
        self.view, self.other = v, None
        self.show()

    def address(self, parent, go, text, button, width, side=None):
        """A box for a link or code, and its button. Enter does the same."""
        e = entry(parent, '', width)
        e.configure(justify='left')
        e.pack(side='left', fill='x', expand=True, ipady=6)
        e.insert(0, self.typed.get(side) or text)
        e.configure(fg=GOLD if self.typed.get(side) else DIM)

        def into(_):
            if e.get() == text:
                e.delete(0, 'end')
                e.configure(fg=GOLD)
        e.bind('<FocusIn>', into)
        run = lambda _=None: e.get().strip() not in ('', text) and go(e.get())
        e.bind('<Return>', run)
        theme.Button(parent, text=button, command=run, size=12, pady=6, padx=16).pack(side='left', padx=(6, 0))
        return e

    def show(self):
        self.frame = self.stage.fresh()
        self.build()
        now = self.duel, self.part, self.falling
        self.stage.done(now == getattr(self, 'was', None))
        self.was = now

    def turn(self, duel, falling):
        self.duel, self.falling = duel, falling
        self.show()

    def build(self):
        all = self.store.all
        if self.view not in all:
            self.view = all[0] if all else None
        bar = tk.Frame(self.frame, bg=BG)
        bar.pack(fill='x', pady=(0, 6))
        tk.Label(bar, text='Build', bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left', padx=(0, 14))
        for text, duel, falling in (('เวอร์ชันของฉัน', False, False), ('โหมดเทียบ', True, False), ('บันทึกการตาย', False, True)):
            on = (duel, falling) == (self.duel, self.falling)
            theme.Button(bar, text=text, command=lambda duel=duel, falling=falling: self.turn(duel, falling), size=13, pady=5, padx=16, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        theme.help(bar, deathwin.HOW if self.falling else HOW, padx=4)
        if self.falling:
            return self.falls.draw(self.frame)
        profile = self.settings().get('profile') or next((v['link'] for v in all if builds.PROFILE.match(v['link'])), None)
        if profile:
            theme.Button(bar, text='เปิด poe.ninja ↗', command=lambda: webbrowser.open(profile), size=12, pady=6, bg=SOFT, fg=TEXT).pack(side='right', padx=(6, 0))
        if not self.duel:
            row = tk.Frame(self.frame, bg=BG)
            row.pack(fill='x', pady=(0, 4))
            self.address(row, self.load, 'วางลิงก์หรือโค้ด PoB ของคุณที่นี่', 'เพิ่ม', 60)
            theme.Button(row, text='วางจากที่คัดลอกไว้', command=self.paste, size=12, pady=6, padx=14, bg=SOFT, fg=TEXT).pack(side='left', padx=6)
        if self.said[0]:
            tk.Label(self.frame, text=self.said[0], bg=BG, fg=self.said[1], font=(FONT, 12), anchor='w', justify='left', wraplength=1380).pack(fill='x', pady=(0, 8))
        if self.duel:
            return self.side_by_side(all)
        if not all:
            return
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill='both', expand=True)
        body.columnconfigure(1, weight=1)
        self.versions(body, all)
        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, sticky='new', padx=(8, 0))
        i = all.index(self.view)
        if self.other not in all or self.other is self.view:
            self.other = next((o for o in all[i + 1:] if not o.get('guide')), None)
        self.head(right, self.view, all)
        self.compare(right, self.view, self.other)

    # ---- side by side

    def side_by_side(self, all):
        own = [v for v in all if not v.get('guide')]
        a, b = (v if v in all else None for v in self.pair)
        a = a or next((v for v in own if v is not b), None) or next((v for v in all if v is not b), None)
        b = b or next((v for v in all if v is not a and v.get('guide')), None) or next((v for v in all if v is not a), None)
        self.pair = [a, b]
        top = tk.Frame(self.frame, bg=BG)
        top.pack(fill='x', pady=(0, 8))
        top.columnconfigure((0, 2), weight=1, uniform='s')
        for i, (v, letter, ink) in enumerate(((a, 'A', A), (b, 'B', B))):
            self.corner(top, i, v, letter, ink, all)
        theme.Button(top, text='⇄', command=lambda: (self.pair.reverse(), self.show()), size=16, pady=8, padx=12, bg=SOFT, fg=TEXT).grid(row=0, column=1, padx=8)
        if not a or not b:
            tk.Label(self.frame, text='ใส่ build ทั้งสองฝั่งก่อน: เลือกจากที่มีอยู่ หรือวางลิงก์ / โค้ด PoB', bg=BG, fg=DIM, font=(FONT, 14)).pack(pady=30)
            return
        row = tk.Frame(self.frame, bg=BG)
        row.pack(fill='x', pady=(0, 8))
        for key, text in VIEWS:
            on = key == self.part
            theme.Button(row, text=text, command=lambda key=key: (setattr(self, 'part', key), self.show()), size=13, pady=5, padx=18, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        if self.part in ('gear', 'skills'):
            theme.Button(row, text='แสดงเฉพาะที่ต่าง' if self.every else 'แสดงที่เหมือนกันด้วย', command=lambda: (setattr(self, 'every', not self.every), self.show()), size=11, pady=5, bg=SOFT, fg=TEXT).pack(side='right')
        if self.part == 'gear':
            theme.help(row, '◆ มีฝั่งเดียว\n≠ มีทั้งคู่แต่ตัวเลขต่าง\nสีเทา = เหมือนกัน')
        if self.part == 'stats':
            return self.stats(row, a, b)
        da, db = (self.detail(v) for v in (a, b))
        if not da or not db:
            who = ' และ '.join(n for n, d in (('A', da), ('B', db)) if not d)
            tk.Label(self.frame, text=f'ฝั่ง {who} ไม่มีโค้ด PoB เลยเทียบได้แค่ค่าพลัง · ถ้าอยากเทียบส่วนนี้ ให้ใส่เป็นลิงก์หรือโค้ด PoB', bg=BG, fg=GOLD, font=(FONT, 13)).pack(anchor='w', pady=14)
            return
        {'gear': self.gear, 'skills': self.skills, 'nodes': self.nodes}[self.part](da, db)

    def detail(self, v):
        if v['time'] not in self.details:
            self.details[v['time']] = builds.detail(v)
        return self.details[v['time']]

    def corner(self, top, i, v, letter, ink, all):
        """One side: which build it is, or a link to another one."""
        f = theme.card(top, padx=14, pady=8)
        f.grid(row=0, column=i * 2, sticky='nsew')
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x')
        tk.Label(r, text=letter, bg=CARD, fg=ink, font=(FONT, 20, 'bold')).pack(side='left', padx=(0, 10))
        if all:
            names = [f'{cut(o["name"], 34)}  ({time.strftime("%d/%m %H:%M", time.localtime(o["time"]))})' for o in all]
            u = theme.Combobox(r, state='readonly', values=names, font=(FONT, 12), width=44)
            if v:
                u.current(next(n for n, o in enumerate(all) if o is v))
            u.pack(side='left', fill='x', expand=True, ipady=3)

            def pick(_):
                new = all[u.current()]
                if new is self.pair[1 - i]:
                    self.pair[1 - i] = self.pair[i]
                self.pair[i] = new
                self.show()
            u.bind('<<ComboboxSelected>>', pick)
            u.bind('<MouseWheel>', lambda e: 'break')       # else scrolling the page over it changes the build
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x', pady=(6, 4))
        self.address(r, lambda text: self.load(text, i), 'หรือวางลิงก์ / โค้ด PoB ของ build อื่น', 'โหลด', 30, i)
        if v:
            who = ' '.join(x for x in (v['class'], f'เลเวล {v["level"]}' if v['level'] else '') if x)
            tk.Label(f, text=' · '.join(x for x in (who, 'จาก ' + v['source'], 'build ของคนอื่น' if v.get('guide') else '') if x), bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')

    def stats(self, row, a, b):
        """All numbers of both, and how far B is from A."""
        x, y = a['stats'], b['stats']
        better = [0, 0]
        for key, *_ in builds.STATS:
            if key in x and key in y and abs(x[key] - y[key]) > max(1e-6, abs(x[key]) * 5e-4):
                better[y[key] > x[key]] += 1
        tk.Label(row, text=f'A สูงกว่า {better[0]} ค่า', bg=BG, fg=A, font=(FONT, 13, 'bold')).pack(side='left', padx=(16, 0))
        tk.Label(row, text=f'B สูงกว่า {better[1]} ค่า', bg=BG, fg=B, font=(FONT, 13, 'bold')).pack(side='left', padx=12)
        if a['source'] != b['source']:
            tk.Label(row, text='⚠ มาจากคนละที่ DPS กับ Effective HP อาจต่างเพราะวิธีคิด', bg=BG, fg=GOLD, font=(FONT, 11)).pack(side='left')
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill='x')
        body.columnconfigure((0, 1), weight=1, uniform='c')
        columns = [tk.Frame(body, bg=BG) for _ in range(2)]
        for i, c in enumerate(columns):
            c.grid(row=0, column=i, sticky='new', padx=(0, 4) if not i else (4, 0))
        for group, at in {'พลังโจมตี': 0, 'ป้องกัน': 0, 'ฟื้นฟู': 0, 'ต้านทาน': 1, 'ทั่วไป': 1}.items():
            its = [s for s in builds.STATS if s[2] == group and (s[0] in x or s[0] in y)]
            if not its:
                continue
            f = theme.card(columns[at], padx=14, pady=6)
            f.pack(fill='x', pady=(0, 8))
            f.columnconfigure(1, weight=1)
            for i, (text, ink, w) in enumerate(((group, ACCENT, 0), ('', DIM, 0), ('A', A, 95), ('B', B, 95), ('B ต่างจาก A', DIM, 150))):
                f.columnconfigure(i, minsize=w)
                if text:
                    tk.Label(f, text=text, bg=CARD, fg=ink, font=(FONT, 12, 'bold')).grid(row=0, column=i, columnspan=2 if not i else 1, sticky='w' if i < 2 else 'e')
            for n, (key, name, _, _, percent, _) in enumerate(its, 1):
                p, q = x.get(key), y.get(key)
                tk.Label(f, image=self.icons[key], bg=CARD, bd=0).grid(row=n, column=0, sticky='w', padx=(0, 8))
                tk.Label(f, text=name, bg=CARD, fg=TEXT, font=(FONT, 12)).grid(row=n, column=1, sticky='w')
                text, ink = self.change(q, p, percent)
                for i, (value, mine) in enumerate(((p, p is not None and q is not None and p > q), (q, p is not None and q is not None and q > p)), 2):
                    tk.Label(f, text=builds.short(value, percent) if value is not None else '–', bg=CARD, fg=(A, B)[i - 2] if mine and text != '=' else TEXT, font=(FONT, 12, 'bold' if mine and text != '=' else 'normal')).grid(row=n, column=i, sticky='e')
                tk.Label(f, text=text, bg=CARD, fg=ink, font=(FONT, 11, 'bold')).grid(row=n, column=4, sticky='e')

    def pair_of(self, parent, title, left, right):
        """A row with a title and what each side has; left, right: draw(frame)"""
        f = theme.card(parent, padx=14, pady=6)
        f.pack(fill='x', pady=(0, 6))
        f.columnconfigure(0, minsize=150)
        f.columnconfigure((1, 2), weight=1, uniform='p')
        tk.Label(f, text=title, bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold'), wraplength=145, justify='left').grid(row=0, column=0, sticky='nw')
        for i, draw in enumerate((left, right), 1):
            w = tk.Frame(f, bg=CARD)
            w.grid(row=0, column=i, sticky='new', padx=(8, 0))
            draw(w)

    def titles(self):
        f = tk.Frame(self.frame, bg=BG, padx=14)
        f.pack(fill='x')
        f.columnconfigure(0, minsize=150)
        f.columnconfigure((1, 2), weight=1, uniform='p')
        for i, (v, letter, ink) in enumerate(((self.pair[0], 'A', A), (self.pair[1], 'B', B)), 1):
            tk.Label(f, text=f'{letter} · {cut(v["name"], 44)}', bg=BG, fg=ink, font=(FONT, 13, 'bold')).grid(row=0, column=i, sticky='w', padx=(8, 0))

    def gear(self, da, db):
        """Slot by slot, with the lines that only one side has."""
        self.titles()
        x, y = da['gear'], dict(db['gear'])
        for p, q in (('Ring 1', 'Ring 2'), ('Charm 1', 'Charm 2'), ('Flask 1', 'Flask 2'), ('Weapon 1 Swap', 'Weapon 2 Swap')):       # the same two the other way round
            if x.get(p) != y.get(p) and x.get(q) != y.get(q) and (x.get(p) and x.get(p) == y.get(q) or x.get(q) and x.get(q) == y.get(p)):
                y[p], y[q] = y.get(q), y.get(p)
        rows = [(name, x.get(s), y.get(s)) for s, name in builds.SLOTS.items() if x.get(s) or y.get(s)]
        same = [r for r in rows if r[1] == r[2]]
        ja, jb = [j for j in da['jewels'] if j not in db['jewels']], [j for j in db['jewels'] if j not in da['jewels']]
        rows += [(f'Jewel {i + 1}', ja[i] if i < len(ja) else None, jb[i] if i < len(jb) else None) for i in range(max(len(ja), len(jb)))]
        rows += [('Jewel', j, j) for j in da['jewels'] if j in db['jewels']] if self.every else []

        def draw(it, marks, only):
            def go(w):
                if not it:
                    tk.Label(w, text='– ไม่มี –', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
                    return
                tk.Label(w, text=it['name'] + (f'   {it["base"]}' if it['base'] else ''), bg=CARD, fg=RARE.get(it['rarity'], TEXT), font=(FONT, 12, 'bold')).pack(anchor='w')
                for line, mark in marks:
                    tk.Label(w, text=('◆ ' if mark == 'only' else '≠ ' if mark == 'changed' else '   ') + line, bg=CARD, fg=only if mark == 'only' else GOLD if mark == 'changed' else DIM, font=(FONT, 11), wraplength=560, justify='left').pack(anchor='w')
            return go
        for name, p, q in rows:
            if p == q and not self.every:
                continue
            mp, mq = builds.differ(p['mods'] if p else [], q['mods'] if q else [])
            self.pair_of(self.frame, name + ('\nเหมือนกัน' if p == q else ''), draw(p, mp, A), draw(q, mq, B))
        if not self.every:
            tk.Label(self.frame, text=(f'อีก {len(same)} ช่องใส่ของเหมือนกัน: ' + ', '.join(r[0] for r in same) if same else 'ไม่มีช่องไหนเหมือนกัน'), bg=BG, fg=DIM, font=(FONT, 11), wraplength=1380, justify='left').pack(anchor='w', pady=(2, 0))

    def skills(self, da, db):
        """Skill gems with their supports."""
        self.titles()
        x, y = da['skills'], db['skills']

        def draw(s, o, only):
            def go(w):
                if not s:
                    tk.Label(w, text='– ไม่มี –', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w')
                    return
                off = o and (s['level'], s['quality']) != (o['level'], o['quality'])
                tk.Label(w, text=f'เลเวล {s["level"]}' + (f' · คุณภาพ {s["quality"]}%' if s['quality'] != '0' else ''), bg=CARD, fg=GOLD if off else TEXT, font=(FONT, 12, 'bold')).pack(anchor='w')
                r = None
                for i, g in enumerate(s['with']):
                    if i % 3 == 0:
                        r = tk.Frame(w, bg=CARD)
                        r.pack(anchor='w')
                    new = not o or g not in o['with']
                    chip = tk.Label(r, text=('+ ' if new else '') + g, bg=SOFT if new else CARD, fg=only if new else DIM, font=(FONT, 11), padx=6)
                    new and theme.round_off(chip, 6, edge='')
                    chip.pack(side='left', padx=(0, 5), pady=1)
            return go
        order = [n for n in x if n in y] + [n for n in x if n not in y] + [n for n in y if n not in x]
        alike = lambda p, q: p and q and (p['level'], p['quality'], sorted(p['with'])) == (q['level'], q['quality'], sorted(q['with']))
        same = [n for n in order if alike(x.get(n), y.get(n))]
        for n in order:
            if self.every or n not in same:
                self.pair_of(self.frame, n + ('\nเหมือนกัน' if n in same else ''), draw(x.get(n), y.get(n), A), draw(y.get(n), x.get(n), B))
        if same and not self.every:
            tk.Label(self.frame, text='เหมือนกัน: ' + ', '.join(same), bg=BG, fg=DIM, font=(FONT, 11)).pack(anchor='w')

    def nodes(self, da, db):
        """Passive points that only one side took; the notables by name."""
        x, y = da['nodes'], db['nodes']
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill='x', pady=(4, 0))
        body.columnconfigure((0, 1), weight=1, uniform='n')
        for i, (mine, other, ink, who) in enumerate(((x, y, A, 'A'), (y, x, B, 'B'))):
            f = theme.card(body, padx=14, pady=8)
            f.grid(row=0, column=i, sticky='nsew', padx=(0, 4) if not i else (4, 0))
            only = mine - other
            names = sorted({builds.NOTABLES[n] for n in only if n in builds.NOTABLES})
            tk.Label(f, text=f'{who} · {cut(self.pair[i]["name"], 28)}:  ใช้ {len(mine)} จุด · ไม่มีในอีกฝั่ง {len(only)} จุด', bg=CARD, fg=ink, font=(FONT, 14, 'bold')).grid(row=0, column=0, columnspan=2, sticky='w', pady=(0, 4))
            f.columnconfigure((0, 1), weight=1, uniform='m')
            for n, name in enumerate(names):
                tk.Label(f, text='◆ ' + name, bg=CARD, fg=TEXT, font=(FONT, 12)).grid(row=1 + n // 2, column=n % 2, sticky='w')
            if not names:
                tk.Label(f, text='ไม่มี notable ที่ต่าง', bg=CARD, fg=DIM, font=(FONT, 12)).grid(row=1, column=0, sticky='w')
        shared = sorted({builds.NOTABLES[n] for n in x & y if n in builds.NOTABLES})
        tk.Label(self.frame, text=f'เหมือนกัน {len(x & y)} จุด รวม {len(shared)} notable: ' + ', '.join(shared), bg=BG, fg=DIM, font=(FONT, 11), wraplength=1380, justify='left').pack(anchor='w', pady=(8, 0))

    def versions(self, body, all):
        f = tk.Frame(body, bg=BG)
        f.grid(row=0, column=0, sticky='nw')
        self.at = max(0, min(self.at, (len(all) - 1) // ROWS * ROWS))
        for v in all[self.at:self.at + ROWS]:
            on, s = v is self.view, v['stats']
            c = theme.card(f, padx=12, pady=5, bg=theme.ON if on else CARD)
            c.pack(fill='x', pady=(0, 5))
            tk.Label(c, text=('◇ ' if v.get('guide') else '') + cut(v['name'], 26), bg=c['bg'], fg='#ffffff' if on else TEXT, font=(FONT, 12, 'bold'), width=28, anchor='w').pack(anchor='w')
            tk.Label(c, text=time.strftime('%d/%m %H:%M', time.localtime(v['time'])) + f' · Life {builds.short(s.get("life", 0))} · DPS {builds.short(s.get("dps", 0))}', bg=c['bg'], fg='#d9c9ff' if on else DIM, font=(FONT, 10)).pack(anchor='w')
            for w in (c, *c.winfo_children()):
                w.configure(cursor='hand2')
                w.bind('<Button-1>', lambda _, v=v: self.pick(v))
        for text, step, ok in (('เก่ากว่า ↓', ROWS, self.at + ROWS < len(all)), ('ใหม่กว่า ↑', -ROWS, self.at > 0)):
            if ok:
                theme.Button(f, text=text, command=lambda step=step: (setattr(self, 'at', self.at + step), self.show()), size=11, pady=4, bg=SOFT, fg=TEXT).pack(fill='x', pady=(0, 4))

    def head(self, right, v, all):
        """Name and note, and with which version it is compared."""
        f = theme.card(right, padx=14, pady=8)
        f.pack(fill='x', pady=(0, 8))
        a = tk.Frame(f, bg=CARD)
        a.pack(fill='x')
        for key, label, w in (('name', 'ชื่อ', 26), ('note', 'โน้ต', 40)):
            tk.Label(a, text=label, bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left', padx=(0, 6))
            e = entry(a, v[key], w)
            e.configure(justify='left')
            e.pack(side='left', padx=(0, 14))
            for event in ('<Return>', '<FocusOut>'):
                e.bind(event, lambda _, e=e, key=key: self.rename(v, key, e.get()))
        sure(a, 'ลบ', lambda: (all.remove(v), self.store.save(), self.show())).pack(side='right')
        if v['code']:
            b = theme.Button(a, text='คัดลอก PoB', size=11, pady=3, padx=9, bg=SOFT, fg=TEXT)
            b.command = lambda: (self.frame.clipboard_clear(), self.frame.clipboard_append(v['code']), b.configure(text='คัดลอกแล้ว'))
            b.pack(side='right', padx=4)
        if v['link'].startswith('https://'):
            theme.Button(a, text='ลิงก์ ↗', command=lambda: webbrowser.open(v['link']), size=11, pady=3, padx=9, bg=SOFT, fg=TEXT).pack(side='right')
        a = tk.Frame(f, bg=CARD)
        a.pack(fill='x', pady=(6, 0))
        who = ' '.join(x for x in (v['class'], f'เลเวล {v["level"]}' if v['level'] else '') if x)
        tk.Label(a, text=' · '.join(x for x in (who, time.strftime('%d/%m/%Y %H:%M', time.localtime(v['time'])), 'จาก ' + v['source']) if x), bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='left')
        rest = [o for o in all if o is not v]
        if rest:
            names = [f'{cut(o["name"], 26)}  ({time.strftime("%d/%m %H:%M", time.localtime(o["time"]))})' for o in rest]
            u = theme.Combobox(a, state='readonly', values=names, width=38, font=(FONT, 11))
            if self.other:
                u.current(rest.index(self.other))
            u.pack(side='right')
            u.bind('<<ComboboxSelected>>', lambda _: (setattr(self, 'other', rest[u.current()]), self.show()))
            tk.Label(a, text='เทียบกับ', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='right', padx=6)
        if self.other and self.other['source'] != v['source']:
            tk.Label(f, text='⚠ สองเวอร์ชันมาจากคนละที่ (PoB กับ poe.ninja) DPS และ Effective HP อาจต่างเพราะวิธีคิด ไม่ใช่เพราะของ', bg=CARD, fg=GOLD, font=(FONT, 11)).pack(anchor='w', pady=(4, 0))

    def rename(self, v, key, text):
        if text.strip() != v[key] and (text.strip() or key == 'note'):
            v[key] = text.strip()
            self.store.save()
            self.stage.after_idle(self.show)

    def compare(self, right, v, o):
        """All numbers in groups, with the change from the other version."""
        body = tk.Frame(right, bg=BG)
        body.pack(fill='x')
        body.columnconfigure((0, 1), weight=1, uniform='c')
        columns = [tk.Frame(body, bg=BG) for _ in range(2)]
        for i, c in enumerate(columns):
            c.grid(row=0, column=i, sticky='new', padx=(0, 4) if not i else (4, 0))
        new, old = v['stats'], o['stats'] if o else {}
        side = {'พลังโจมตี': 0, 'ป้องกัน': 0, 'ฟื้นฟู': 0, 'ต้านทาน': 1, 'ทั่วไป': 1}
        for group, at in side.items():
            its = [s for s in builds.STATS if s[2] == group and (s[0] in new or s[0] in old)]
            if not its and group != 'พลังโจมตี':
                continue
            f = theme.card(columns[at], padx=14, pady=6)
            f.pack(fill='x', pady=(0, 8))
            tk.Label(f, text=group, bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold')).pack(anchor='w')
            for key, name, _, more, percent, _ in its:
                self.line(f, key, name, new.get(key), old.get(key), percent)
            if group == 'พลังโจมตี':
                was = {s['name']: s for s in o['skills']} if o else {}
                for s in v['skills'][:6]:
                    b = was.get(s['name'])
                    self.line(f, 'skill', cut(s['name'], 24) + (' (ต่อครั้ง)' if s['hit'] else ''), s['dps'], b['dps'] if b and b['hit'] == s['hit'] else None, '', cut(s['info'], 58))

    @staticmethod
    def change(new, old, percent):
        """(text, colour) of how a number differs from the old one"""
        if new is None or old is None:
            return '', DIM
        change = new - old
        if abs(change) <= max(1e-6, abs(old) * 5e-4):
            return '=', DIM
        part = f' ({change / abs(old):+.0%})' if old and not percent else ''
        return ('▲ +' if change > 0 else '▼ −') + builds.short(abs(change), percent) + part, GREEN if change > 0 else RED

    def line(self, f, icon, name, new, old, percent, small=''):
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x')
        text, colour = self.change(new, old, percent)
        tk.Label(r, text=text, bg=CARD, fg=colour, font=(FONT, 11, 'bold'), width=17, anchor='e').pack(side='right')
        tk.Label(r, text=builds.short(new, percent) if new is not None else '–', bg=CARD, fg=TEXT, font=(FONT, 12, 'bold'), width=9, anchor='e').pack(side='right')
        tk.Label(r, image=self.icons[icon], bg=CARD, bd=0).pack(side='left', padx=(0, 8))
        tk.Label(r, text=name, bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='left')
        if small:
            tk.Label(f, text=small, bg=CARD, fg=DIM, font=(FONT, 10)).pack(anchor='w', padx=(ICON + 8, 0))
