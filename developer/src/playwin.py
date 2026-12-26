"""The view for playing: one page over the whole window with only what is needed at a glance."""
import time
import tkinter as tk

import runs
import theme
from board import KINDS
from journal import clock
from runwin import cut, gold, put
from theme import BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

LINES = 4       # of the live log


class Play:
    def __init__(self, root, rounds, board):
        self.root, self.rounds, self.board = root, rounds, board
        self.frame, self.size, self.next = None, None, 0

    def open(self):
        self.close()
        self.root.update_idletasks()
        w, h = self.size = self.root.winfo_width(), self.root.winfo_height()
        k = max(.5, min(w / 1920, h / 1000))        # everything is as large as the window lets it
        big = lambda n: max(9, round(n * k))
        px = lambda n: round(n * k)
        f = self.frame = tk.Frame(self.root, bg=BG, padx=px(40), pady=px(24))
        f.place(x=0, y=0, relwidth=1, relheight=1)
        top = tk.Frame(f, bg=BG)
        top.pack(fill='x')
        self.what = tk.Label(top, bg=BG, fg=GOLD, font=(FONT, big(22), 'bold'))
        self.what.pack(side='left')
        theme.Button(top, text='✕ ออกจากโหมดเล่น', command=self.close, size=big(14), pady=px(8), bg=SOFT, fg=TEXT).pack(side='right')
        self.stop = theme.Button(top, text='■ จบฟาร์ม', command=lambda: (self.close(), self.rounds.finish()), size=big(14), pady=px(8), bg='#a83256')
        self.hold = theme.Button(top, text='พัก', command=self.rounds.pause, size=big(14), pady=px(8))
        self.do = tk.Label(f, bg=SOFT, font=(FONT, big(34), 'bold'), pady=px(22))
        theme.round_off(self.do, 16, edge='')
        self.do.pack(fill='x', pady=px(24))
        mid = tk.Frame(f, bg=BG)
        mid.pack(fill='x')
        mid.columnconfigure((0, 1), weight=1, uniform='m')
        self.big = []
        for i in range(2):
            c = theme.card(mid, padx=px(24), pady=px(16))
            c.grid(row=0, column=i, sticky='nsew', padx=(0, px(10)) if not i else (px(10), 0))
            name = tk.Label(c, bg=CARD, fg=DIM, font=(FONT, big(20)))
            value = tk.Label(c, bg=CARD, fg=TEXT, font=(FONT, big(72), 'bold'))
            under = tk.Label(c, bg=CARD, fg=TEXT, font=(FONT, big(20)))
            for x in (name, value, under):
                x.pack()
            self.big.append((name, value, under))
        row = theme.card(f, padx=px(24), pady=px(10))
        row.pack(fill='x', pady=px(20))
        self.small = []
        for i, name in enumerate(('เวลาแมพนี้', 'แมพ', 'กำไรต่อ ชม.', 'ทอง', 'ตายวันนี้')):
            row.columnconfigure(i, weight=1, uniform='s')
            v = tk.Label(row, bg=CARD, fg=TEXT, font=(FONT, big(34), 'bold'))
            v.grid(row=0, column=i)
            tk.Label(row, text=name, bg=CARD, fg=DIM, font=(FONT, big(16))).grid(row=1, column=i)
            self.small.append(v)
        self.last = tk.Label(f, bg=BG, fg=RED, font=(FONT, big(24), 'bold'))      # deferred items that come for the last time
        self.last.pack(fill='x')
        self.lines = [tk.Label(f, bg=BG, fg=TEXT, font=(FONT, big(20)), anchor='w') for _ in range(LINES)]
        for l in self.lines:
            l.pack(fill='x')
        theme.settle(f)
        f.lift()
        self.next = 0
        self.tick()

    def close(self):
        if self.frame:
            self.frame.destroy()
            self.frame = None

    def tick(self):
        """From the window's own loop."""
        if not self.frame or time.monotonic() < self.next:
            return
        self.next = time.monotonic() + .5
        w, h = self.root.winfo_width(), self.root.winfo_height()
        if abs(w - self.size[0]) > 40 or abs(h - self.size[1]) > 40:
            return self.open()
        x, n, j = self.rounds, self.rounds.now, self.board.journal
        put(self.what, x.title(n) if n else 'ยังไม่ได้บันทึก')
        put(self.do, *(x.advice() if n else ('รอเปิดเกม' if not x.playing() else 'ยังไม่ได้บันทึก: เปิด "เล่นทั่วไป" ในหน้าฟาร์ม', DIM)))
        own = bool(n) and not x.by_itself
        for b, there in ((self.stop, own), (self.hold, bool(n))):
            if there != bool(b.winfo_manager()):
                b.pack(side='right', padx=(0, 10)) if there else b.pack_forget()
        put(self.hold, 'พัก' if n and n['going'] else 'ต่อ')
        r, got = x.store.live if n else None, x.store.session() if n else []
        t = runs.total(got) if got else None
        hours = t.d['active'] / 3600 if t else 0
        ink = lambda v: GREEN if v >= 0 else RED
        name, value, under = self.big[0]
        put(name, 'กำไรแมพนี้' if j.in_map or not r else 'กำไรแมพล่าสุด')
        put(value, x.signed(r.net) if r else '–', ink(r.net) if r else DIM)
        put(under, cut(r.d['map'], 30) + f' · ได้ {x.money(r.gain)} · ทุน {x.money(r.cost)}' if r else 'เข้าแมพแล้วจะนับเอง')
        name, value, under = self.big[1]
        put(name, 'กำไรรวมรอบนี้')
        put(value, x.signed(t.net) if t else '–', ink(t.net) if t else DIM)
        put(under, f'เฉลี่ย {x.signed(t.net / max(1, t.d["count"]))}/แมพ' if t else '')
        for v, text in zip(self.small, (clock(r.d['time']) if r else '–', str(t.d['count']) if t else '0', x.signed(t.net / hours) if hours > 1 / 12 else '–', gold(t.d['gold']) if t else '–', str(j.deaths))):
            put(v, text)
        final = [d for _, d, _ in x.owed() if d.get('final')]
        put(self.last, '‼ Ritual โอกาสสุดท้าย: ' + ', '.join(cut(x.name(d['name']), 24) for d in final[:3]) if final else '')
        for l, line in zip(self.lines, [*self.board.recent, *[('', 'note', '')] * LINES]):
            put(l, f'{line[0]}  {line[2]}' if line[0] else '', KINDS.get(line[1], DIM))
