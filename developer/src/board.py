"""The live part of the window: map and time, loot, price moves of the day, and a running log."""
import collections
import time
import tkinter as tk
from tkinter import filedialog

import farm
import journal
import runs
import runwin
import theme
from theme import ACCENT, BLUE, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

WIDTH = 450
KINDS = {'loot': GREEN, 'rich': GOLD, 'map': BLUE, 'area': DIM, 'death': RED, 'level': ACCENT, 'price': theme.ink('#c9b8ee'), 'note': DIM}
LINES = 500
SETTLE = 5      # s after coming into a map from town: what the bag shows then was put there in town


class Board:
    def __init__(self, root, frame, price_text, thai, settings, save_settings, got=lambda name, chaos: None):
        """thai: {English name: Thai name}; got: called for everything new in the bag"""
        self.got, self.rounds = got, None       # rounds: runwin.Rounds
        self.root, self.text_of, self.thai, self.save_settings = root, price_text, thai, save_settings
        self.journal, self.loot, self.history = journal.Journal(self.say), journal.Loot(), None
        self.town, self.entered = True, 0
        self.next, self.divine, self.started, self.drawn = 0, 0, time.time(), None
        self.recent = collections.deque(maxlen=5)       # (time, kind, text) of the latest lines
        frame.configure(width=WIDTH)
        frame.columnconfigure(0, weight=1, minsize=WIDTH)
        frame.rowconfigure(5, weight=1)
        self.build(frame)
        saved = settings().get('log')
        found = saved if saved and journal.pathlib.Path(saved).is_file() else journal.find_log()
        if found:
            self.journal.open(found)
            self.say('note', 'อ่าน log ของเกม: เฉพาะการเข้าโซน การตาย และเลเวล')
        else:
            self.say('note', 'ไม่พบไฟล์ log ของเกม กด "เลือก log" แล้วเลือก logs\\Client.txt ในโฟลเดอร์ Path of Exile 2')

    def card(self, frame, row, title, **grid):
        c = theme.card(frame, padx=14, pady=8)
        c.grid(row=row, column=0, sticky='nsew', pady=(0, 8), **grid)
        top = tk.Frame(c, bg=CARD)
        top.pack(fill='x')
        tk.Label(top, text=title, bg=CARD, fg=ACCENT, font=(FONT, 10, 'bold')).pack(side='left')
        return c, top

    def numbers(self, card, names):
        """A row of big numbers with small names under them."""
        row, out = tk.Frame(card, bg=CARD), []
        row.pack(fill='x', pady=(2, 0))
        for i, n in enumerate(names):
            row.columnconfigure(i, weight=1, uniform='n')
            v = tk.Label(row, text='–', bg=CARD, fg=TEXT, font=(FONT, 15, 'bold'))
            v.grid(row=0, column=i)
            tk.Label(row, text=n, bg=CARD, fg=DIM, font=(FONT, 9)).grid(row=1, column=i)
            out.append(v)
        return out

    def build(self, f):
        self.live, top = self.card(f, 0, 'รอบฟาร์ม')     # only there while a round goes
        for text, call, colour in (('จบ', lambda: self.rounds.finish(), '#c23a4e'), ('พัก', lambda: self.rounds.pause(), theme.ON), ('เปิดดู', lambda: self.rounds.open(), SOFT)):
            b = theme.Button(top, text=text, command=call, size=10, pady=2, padx=10, bg=colour)
            b.pack(side='right', padx=(4, 0))
            if text == 'พัก':
                self.hold = b
            elif text == 'จบ':
                self.stop = b
        self.what = tk.Label(top, bg=CARD, fg=GOLD, font=(FONT, 12, 'bold'))
        self.what.pack(side='left', padx=6)
        self.score = self.numbers(self.live, ('ของที่ได้', 'ต้นทุน', 'กำไร', 'ทอง'))
        self.warn = tk.Label(self.live, bg=CARD, fg=DIM, font=(FONT, 11, 'bold'), anchor='w', justify='left', wraplength=WIDTH - 40)
        self.warn.pack(fill='x')
        self.live.grid_remove()
        c, top = self.card(f, 1, 'แมพ')
        theme.Button(top, text='เลือก log', command=self.choose, size=8, pady=1, padx=8, bg=SOFT, fg=TEXT, bold=False).pack(side='right')
        self.area = tk.Label(c, text='รอข้อมูลจากเกม', bg=CARD, fg=TEXT, font=(FONT, 13, 'bold'), anchor='w')
        self.area.pack(fill='x')
        self.map = self.numbers(c, ('เวลาแมพนี้', 'จบวันนี้', 'เฉลี่ย', 'ตายวันนี้'))
        c, top = self.card(f, 2, 'ของที่ได้ตั้งแต่เปิดโปรแกรม')
        self.extra = [c]        # only on request, see more()
        theme.Button(top, text='เริ่มนับใหม่', command=self.restart, size=8, pady=1, padx=8, bg=SOFT, fg=TEXT, bold=False).pack(side='right')
        self.gain = self.numbers(c, ('ได้เพิ่ม', 'ต่อชั่วโมงในแมพ', 'ในกระเป๋า'))
        self.chart = tk.Canvas(c, height=64, width=100, bg=CARD, highlightthickness=0)
        self.chart.pack(fill='x', pady=(6, 0))
        c, top = self.card(f, 3, 'ราคาขยับ')
        self.extra.append(c)
        self.span = tk.Label(top, bg=CARD, fg=DIM, font=(FONT, 9))
        self.span.pack(side='right')
        self.moves = tk.Text(c, height=9, width=10, bg=CARD, fg=TEXT, font=(FONT, 10), relief='flat', wrap='none', cursor='arrow', highlightthickness=0, state='disabled', tabs=(WIDTH - 140, 'right', WIDTH - 45, 'right'))
        self.moves.pack(fill='x', pady=(2, 0))
        self.waits, top = self.card(f, 4, 'ผ่อน Ritual ค้าง')       # only there while something waits
        theme.Button(top, text='ดูทั้งหมด', command=lambda: self.rounds.log.show_waits(), size=10, pady=2, padx=10, bg=SOFT, fg=TEXT).pack(side='right')
        self.owed = tk.Label(top, bg=CARD, fg=GOLD, font=(FONT, 11, 'bold'))
        self.owed.pack(side='left', padx=6)
        self.first = tk.Label(self.waits, bg=CARD, fg=TEXT, font=(FONT, 11), anchor='w', justify='left')
        self.first.pack(fill='x')
        self.waits.grid_remove()
        c, top = self.card(f, 5, 'บันทึกสด')
        self.opened = False
        self.opener = theme.Button(top, text='ดูเพิ่ม', command=self.more, size=8, pady=1, padx=8, bg=SOFT, fg=TEXT, bold=False)
        self.opener.pack(side='right', padx=(4, 0))
        for e in self.extra:
            e.grid_remove()
        theme.Button(top, text='ล้าง', command=self.clear, size=8, pady=1, padx=8, bg=SOFT, fg=TEXT, bold=False).pack(side='right')
        self.log = tk.Text(c, width=10, height=5, bg=CARD, fg=TEXT, font=(FONT, 11), relief='flat', wrap='word', highlightthickness=0, spacing1=1, spacing3=1, state='disabled', cursor='arrow')
        self.log.pack(fill='both', expand=True, pady=(2, 0))
        for w in (self.log, self.moves):
            w.tag_configure('time', foreground=theme.ink('#746e84'))
            w.tag_configure('up', foreground=GREEN)
            w.tag_configure('down', foreground=RED)
            w.tag_configure('dim', foreground=DIM)
        for k, colour in KINDS.items():
            self.log.tag_configure(k, foreground=colour, lmargin2=58)

    def more(self):
        """Shows or hides the loot since the start and the price moves."""
        self.opened = not self.opened
        self.opener.configure(text='ซ่อน' if self.opened else 'ดูเพิ่ม')
        for e in self.extra:
            e.grid() if self.opened else e.grid_remove()

    def say(self, kind, text):
        """A new line at the top."""
        self.recent.appendleft((time.strftime('%H:%M'), kind, text))
        t = self.log
        t.configure(state='normal')
        t.insert('1.0', text + '\n', kind)
        t.insert('1.0', time.strftime('%H:%M') + '  ', ('time', kind))
        if int(t.index('end').split('.')[0]) > LINES:
            t.delete(f'{LINES}.0', 'end')
        t.configure(state='disabled')

    def clear(self):
        self.log.configure(state='normal')
        self.log.delete('1.0', 'end')
        self.log.configure(state='disabled')

    def choose(self):
        f = filedialog.askopenfilename(parent=self.root, title='เลือก logs\\Client.txt ของ Path of Exile 2', filetypes=[('Client.txt', '*.txt')])
        if f:
            self.save_settings(log=f)
            self.journal.open(f)
            self.say('note', 'เปลี่ยนไฟล์ log แล้ว')

    def restart(self):
        self.loot = journal.Loot()
        self.base = self.journal.map_time(time.time())
        self.started = time.time()
        self.say('note', 'เริ่มนับของที่ได้ใหม่')

    base = None     # seconds in maps before the loot was counted

    def round(self, now):
        """Shows the map in progress; now: runs.Store.now, None: no farm goes on."""
        if not now:
            self.live.grid_remove()
            return
        self.live.grid()
        x, r = self.rounds, self.rounds.current
        auto = now['farm'] == farm.AUTO.key
        got = x.store.session() if auto else ()
        show(self.what, x.title(now) + (f' · {len(got)} แมพ' if got else ''))
        show(self.hold, 'พัก' if now['going'] else 'ต่อ')
        if auto == bool(self.stop.winfo_manager()):     # it ends by itself, with the game
            self.stop.pack_forget() if auto else self.stop.pack(side='right', padx=(4, 0), before=self.hold)
        if got:
            r = runs.total(got)
        for w, v in zip(self.score, (x.money(r.gain), x.money(r.cost), x.signed(r.net), runwin.gold(r.d['gold'])) if r else '––––'):
            show(w, v)
        self.score[2].configure(fg=TEXT if not r else GREEN if r.net >= 0 else RED)
        text, colour = x.advice()
        at = self.loot.looked
        show(self.warn, text + (time.strftime('  %H:%M', time.localtime(at)) if at and colour == GREEN else ''))
        self.warn.configure(fg=colour)

    def name(self, n):
        return self.thai.get(n, n)

    def owing(self):
        """The deferred items that are worth fetching first."""
        x = self.rounds
        its = x.owed()
        if bool(its) != bool(self.waits.winfo_manager()):
            self.waits.grid() if its else self.waits.grid_remove()
        if its:
            show(self.owed, f'{len(its)} ชิ้น · {x.money(sum(v for *_, v in its))}')
            final = [i for i in its if i[1].get('final')]
            show(self.first, '\n'.join(('‼ โอกาสสุดท้าย: ' if d.get('final') else '• ') + runwin.cut(x.name(d['name']), 26) + f'  {x.money(v)}' for _, d, v in its[:3]))
            self.first.configure(fg=RED if final else TEXT)

    def bag(self, details, blocked=()):
        known = self.journal.now is not None
        counting = self.journal.in_map or not known
        if self.journal.in_map and (self.town or time.monotonic() - self.entered < SETTLE):
            self.loot.out, counting = True, False
        for n, c, worth in sorted(self.loot.see(details, counting, blocked), key=lambda g: -g[1] * g[2]):
            new = self.rounds.got(n, c, worth) if self.rounds else c
            if new:
                self.got(n, new * worth)
            self.say('loot', f'+{c} {self.name(n)}  ({self.text_of(c * worth)})')

        if self.loot.skipped:
            its = ', '.join(f'{c} {self.name(n)}' for n, c, _ in self.loot.skipped[:4])
            self.say('note', f'ไม่นับเป็นกำไร เพราะดูเหมือนแลกหรือซื้อมา: {its}')
        for n, c, worth in self.loot.used:
            self.say('area', f'ใช้ไป {c} {self.name(n)}  ({self.text_of(c * worth)})')
            if self.rounds:
                self.rounds.lost(n, c, worth)

    def market(self):
        """The Currency Exchange is open. What the bag shows for the first time later on may come from there."""
        if not self.journal.in_map and not self.loot.out:
            self.loot.traded = True
            if self.rounds:
                self.rounds.purse.out = True        # it costs gold

    def rich(self, found):
        for n, chaos, count, _ in found:
            self.say('rich', f'Ritual มี {self.name(n)}' + (f' ×{count}' if count and count > 1 else '') + f'  ({self.text_of(chaos * (count or 1))})')

    def prices(self, league, names, divine):
        """After every download."""
        if not self.history or self.league != league:
            self.history, self.league, self.divine = journal.History(league), league, 0
        self.history.add(names)
        if self.divine and abs(divine / self.divine - 1) >= .01:
            self.say('price', f'Divine {self.divine:.1f} → {divine:.1f} chaos')
        self.divine = divine
        hours, moves = self.history.moves()
        self.span.configure(text=f'เทียบ {hours:.0f} ชม. ก่อน' if hours >= 1 else f'เทียบ {hours * 60:.0f} นาทีก่อน' if hours else '')
        t = self.moves
        t.configure(state='normal')
        t.delete('1.0', 'end')
        if not moves:
            t.insert('end', 'ยังไม่มีราคาที่ขยับเกิน 5%\n' if hours else 'เริ่มเก็บราคาแล้ว จะเทียบได้หลังรีเฟรชรอบหน้า\n', 'dim')
        for n, chaos, change in moves[:9]:
            name = self.name(n)
            t.insert('end', name if len(name) < 32 else name[:31] + '…')
            t.insert('end', f'\t{self.text_of(chaos)}', 'dim')
            t.insert('end', f'\t{change:+.0%}\n', 'up' if change > 0 else 'down')
        t.configure(state='disabled')

    def poll(self):
        """Several times a second, from the window's own loop."""
        if time.monotonic() < self.next:
            return
        self.next = time.monotonic() + 1
        j, now = self.journal, time.time()
        ok = j.poll()
        if self.base is None and ok:
            self.base = j.map_time(now)
        if self.rounds:
            self.rounds.tick()
            self.owing()
        if j.in_map and self.town:
            self.entered = time.monotonic()
        self.town = not j.in_map
        if j.in_map:
            self.loot.traded = False
            self.loot.out = False       # the next look in town shows what this map gave
        v = j.now
        show(self.area, f'{v.name} · เลเวล {v.level}' if v else 'รอเข้าโซนใหม่' if ok else 'ยังไม่ได้อ่าน log')
        show(self.map[0], ('❚❚ ' if self.rounds and self.rounds.asleep else '') + journal.clock(v.time(now)) if v and j.in_map else '–')
        show(self.map[1], str(len(j.done)))
        show(self.map[2], journal.clock(j.average()) if j.done else '–')
        show(self.map[3], str(j.deaths))
        l = self.loot
        hours = (j.map_time(now) - (self.base or 0)) / 3600 if ok else (now - self.started) / 3600
        show(self.gain[0], self.text_of(l.total) if l.total else '0')
        show(self.gain[1], self.text_of(l.total / hours) if l.total and hours > 1 / 12 else '–')
        show(self.gain[2], self.text_of(l.track[-1][1]) if l.track else '–')
        key = len(l.track), l.track[-1] if l.track else None, self.chart.winfo_width()
        if key != self.drawn:
            self.drawn = key
            self.draw([p for _, p in l.track])

    def draw(self, values):
        """Worth of the bag at every change."""
        c = self.chart
        c.delete('all')
        w, h = c.winfo_width(), 64
        if len(values) < 2:
            c.create_text(w / 2, h / 2, text='กราฟมูลค่ากระเป๋าจะขึ้นเมื่อเปิดกระเป๋า (กด i)', fill=theme.ink('#746e84'), font=(FONT, 9))
            return
        low, high = min(values), max(values)
        span = high - low or 1
        points = [(4 + (w - 8) * i / (len(values) - 1), h - 6 - (h - 14) * (v - low) / span) for i, v in enumerate(values)]
        c.create_polygon([(4, h), *points, (w - 4, h)], fill=SOFT, outline='')
        c.create_line(points, fill=ACCENT, width=2)
        x, y = points[-1]
        c.create_oval(x - 3, y - 3, x + 3, y + 3, fill=GOLD, outline='')


def show(label, text):
    if label['text'] != text:
        label.configure(text=text)
