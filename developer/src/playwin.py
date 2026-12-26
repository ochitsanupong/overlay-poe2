"""The view for playing: one page over the whole window with only what is needed at a glance."""
import time
import tkinter as tk

import logo
import runs
import theme
from journal import clock
from runwin import cut, gains, gold, put
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

WIDE, ROWS = 5, 2       # pictures of what was found


class Play:
    def __init__(self, root, rounds, board):
        self.root, self.rounds, self.board = root, rounds, board
        self.frame, self.size, self.next = None, None, 0
        self.pip = lambda: None     # opens the small window in place of this
        self.whole, self.drawn = False, None        # the loot of all maps of the session, not of this one; what is drawn of it

    def turn_on(self, on=True):
        """Opens or closes it softly."""
        if on != bool(self.frame):
            theme.fader.over(self.root, self.open if on else self.close)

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
        logo.Turning(top, px(46), still=not theme.fader.on).pack(side='left', padx=(0, px(26)))
        self.what = tk.Label(top, bg=BG, fg=GOLD, font=(FONT, big(22), 'bold'))
        self.what.pack(side='left')
        theme.Button(top, text='✕ ออกจากโหมดเล่น', command=lambda: self.turn_on(False), size=big(14), pady=px(8), bg=SOFT, fg=TEXT).pack(side='right')
        theme.Button(top, text='▫ จอเล็ก (PiP)', command=lambda: (self.close(), self.pip()), size=big(14), pady=px(8), bg=SOFT, fg=TEXT).pack(side='right', padx=(0, 10))
        self.stop = theme.Button(top, text='■ จบฟาร์ม', command=lambda: (self.close(), self.rounds.finish()), size=big(14), pady=px(8), bg='#c23a4e')
        self.hold = theme.Button(top, text='พัก', command=self.rounds.pause, size=big(14), pady=px(8))
        self.do = theme.Banner(f, big(34), big(15), 16, px(8))
        self.do.pack(fill='x', pady=px(24))
        mid = tk.Frame(f, bg=BG)
        mid.pack(fill='x')
        mid.columnconfigure((0, 1), weight=1, uniform='m')
        self.big = []
        for i in range(2):
            c = theme.card(mid, padx=px(24), pady=px(16))
            c.grid(row=0, column=i, sticky='nsew', padx=(0, px(10)) if not i else (px(10), 0))
            name = tk.Label(c, bg=CARD, fg=DIM, font=(FONT, big(20)))
            value = tk.Label(c, bg=CARD, fg=TEXT, font=(FONT, big(58), 'bold'))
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
        self.found, self.k, self.drawn = theme.card(f, padx=px(24), pady=px(14)), k, None
        self.found.pack(fill='both', expand=True)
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
        self.do.set(*(x.advice() if n else ('รอเปิดเกม' if not x.playing() else 'ยังไม่ได้บันทึก: เปิด "เล่นทั่วไป" ในหน้าฟาร์ม', DIM)), x.when() if n else '')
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
        if bool(final) != bool(self.last.winfo_manager()):
            self.last.pack(fill='x', pady=(0, 8), before=self.found) if final else self.last.pack_forget()
        self.loot(r, got)

    def turn(self, whole):
        self.whole, self.next = whole, 0
        self.tick()

    def loot(self, r, got):
        """The dearest things of the map or of the session, with their pictures. Drawn again only when something changed."""
        x = self.rounds
        its = sorted(gains(got if self.whole else [r] if r else []).items(), key=lambda i: -i[1][1])
        key = self.whole, tuple((n, *e) for n, e in its)
        if key == self.drawn:
            return
        self.drawn, f = key, self.found
        big, px = lambda n: max(9, round(n * self.k)), lambda n: round(n * self.k)
        for c in f.winfo_children():
            c.destroy()
        top = tk.Frame(f, bg=CARD)
        top.pack(fill='x', pady=(0, px(6)))
        tk.Label(top, text='ของที่ได้', bg=CARD, fg=ACCENT, font=(FONT, big(20), 'bold')).pack(side='left', padx=(0, px(14)))
        for text, whole in (('แมพนี้', False), ('ทั้งรอบ', True)):
            on = whole == self.whole
            theme.Button(top, text=text, command=lambda whole=whole: self.turn(whole), size=big(14), pady=px(5), padx=px(16), bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, px(6)))
        room = WIDE * ROWS
        if len(its) > room:
            tk.Label(top, text=f'อีก {len(its) - room} ชนิด รวม {x.money(sum(e[1] for _, e in its[room:]))}', bg=CARD, fg=DIM, font=(FONT, big(16))).pack(side='right')
        if not its:
            tk.Label(f, text='ยังไม่มี · ของจะขึ้นเมื่อกด i หลังเก็บของ', bg=CARD, fg=DIM, font=(FONT, big(18))).pack(anchor='w', pady=px(10))
        grid = tk.Frame(f, bg=CARD)
        grid.pack(fill='both', expand=True)
        for i in range(WIDE):
            grid.columnconfigure(i, weight=1, uniform='g')
        for i, (n, (count, value, _, wait)) in enumerate(its[:room]):
            c = tk.Frame(grid, bg=CARD)
            c.grid(row=i // WIDE, column=i % WIDE, sticky='ew', pady=px(8))
            x.page.picture(c, n, px(78)).pack(side='left', padx=(0, px(10)))
            w = tk.Frame(c, bg=CARD)
            w.pack(side='left')
            tk.Label(w, text=x.money(value) if value else 'ไม่มีราคา', bg=CARD, fg=GOLD if value else DIM, font=(FONT, big(26 if value else 18), 'bold')).pack(anchor='w')
            tk.Label(w, text=cut(x.name(n), 20), bg=CARD, fg=TEXT, font=(FONT, big(14))).pack(anchor='w')
            tk.Label(w, text=f'×{count:g}' + (' · ผ่อนไว้' if wait else f' · ชิ้นละ {x.money(value / count)}' if count > 1 and value else ''), bg=CARD, fg=DIM, font=(FONT, big(13))).pack(anchor='w')
        theme.settle(f)
