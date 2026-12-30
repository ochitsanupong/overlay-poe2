"""The deaths of the player on the Build page: what did the damage, and what that says about the build. The numbers come from deaths.py."""
import time
import tkinter as tk

from PIL import Image, ImageTk

import deaths
import theme
from runwin import cut, entry, sure
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

ROWS = 11       # deaths in the list at once
WIDE = 640      # px of the picture
BARS = {'phys': '#d5c9a8', 'fire': '#ff7a4d', 'cold': '#7fc4ff', 'lightning': '#ffe066', 'chaos': '#c98bff'}
INK = {k: theme.ink(v) for k, v in BARS.items()}
ICONS = {'phys': 'hit_phys', 'fire': 'fire', 'cold': 'cold', 'lightning': 'lightning', 'chaos': 'chaos'}       # of the Build page
HOW = 'ตายแล้วกดปุ่มกราฟ ข้างปุ่มคืนชีพ รอหน้า "สรุปผลการตาย" ขึ้นครบ แล้วกดปุ่มอ่าน (ปกติ Y) 1 ครั้ง · ชี้เมาส์ที่วงของผู้โจมตีแล้วกดอีกครั้ง จะได้ภาพว่าใครฆ่า'


class Falls:
    def __init__(self, page):
        self.page, self.store = page, deaths.Store()
        self.view, self.at, self.killer = None, 0, False        # the death that is shown; first in the list; its second picture

    def pick(self, d):
        self.view, self.killer = d, False
        self.page.show()

    def draw(self, frame):
        all = self.page.deaths_now()
        if not all:
            tk.Label(frame, text=HOW, bg=BG, fg=TEXT, font=(FONT, 13), anchor='w', justify='left', wraplength=1380).pack(fill='x', pady=(8, 0))
            tk.Label(frame, text='ยังไม่มีบันทึก', bg=BG, fg=DIM, font=(FONT, 15)).pack(pady=40)
            return
        if self.view not in all:
            self.view = all[0]
        self.summary(frame, all[:20])
        body = tk.Frame(frame, bg=BG)
        body.pack(fill='both', expand=True)
        body.columnconfigure(1, weight=1)
        self.list(body, all)
        right = tk.Frame(body, bg=BG)
        right.grid(row=0, column=1, sticky='new', padx=(8, 0))
        self.one(right, self.view)

    def summary(self, frame, some):
        """What did the damage in the latest deaths together."""
        f = theme.card(frame, padx=14, pady=8)
        f.pack(fill='x', pady=(0, 8))
        took, worst = deaths.sums(some)
        whole = sum(took.values()) or 1
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x')
        tk.Label(r, text=f'{len(some)} ครั้งล่าสุด', bg=CARD, fg=ACCENT, font=(FONT, 14, 'bold')).pack(side='left', padx=(0, 16))
        for t in sorted((t for t in took if took[t]), key=lambda t: -took[t]):
            tk.Label(r, image=self.page.icons[ICONS[t]], bg=CARD, bd=0).pack(side='left', padx=(0, 4))
            tk.Label(r, text=f'{deaths.NAMES[t]} {took[t] / whole:.0%}', bg=CARD, fg=INK[t], font=(FONT, 14, 'bold')).pack(side='left')
            tk.Label(r, text=f'หนักสุด {worst[t]} ครั้ง' if worst[t] else '', bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='left', padx=(5, 16))
        fast = sum(d['sec'] is not None and d['sec'] <= 1.5 for d in some)
        tk.Label(r, text=f'ตายภายใน 1.5 วิ {fast}/{len(some)} ครั้ง', bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='right')
        bar = tk.Frame(f, bg=SOFT, height=10)
        bar.pack(fill='x', pady=(6, 0))
        x = 0
        for t in sorted(took, key=lambda t: -took[t]):
            if took[t]:
                tk.Frame(bar, bg=BARS[t]).place(relx=x, rely=0, relwidth=took[t] / whole, relheight=1)
                x += took[t] / whole
        there = [BARS[t] for t in sorted(took, key=lambda t: -took[t]) if took[t]] or [SOFT]
        theme.round_off(bar, 5, CARD, '', (there[0], there[-1]))

    def list(self, body, all):
        left = tk.Frame(body, bg=BG, width=290)
        left.grid(row=0, column=0, sticky='nw')
        self.at = max(0, min(self.at, len(all) - 1))
        for d in all[self.at:self.at + ROWS]:
            on, t = d is self.view, deaths.main(d)
            back = theme.ON if on else CARD
            c = theme.card(left, bg=back, padx=12, pady=5, cursor='hand2', width=286, height=58)
            c.pack_propagate(False)
            c.pack(pady=(0, 5))
            tk.Label(c, text=f'{d["total"] or sum(d["took"].values()):,}  {deaths.NAMES[t]}' + (f' · {d["sec"]:g} วิ' if d['sec'] is not None else ''), bg=back, fg='#ffffff' if on else INK[t], font=(FONT, 12, 'bold')).pack(anchor='w')
            tk.Label(c, text=time.strftime('%d/%m %H:%M', time.localtime(d['time'])) + (f' · {cut(d["map"], 22)}' if d.get('map') else ''), bg=back, fg='#ffeaf6' if on and theme.LIGHT else '#e4dcff' if on else DIM, font=(FONT, 11)).pack(anchor='w')
            for w in (c, *c.winfo_children()):
                w.bind('<Button-1>', lambda _, d=d: self.pick(d))
        if len(all) > ROWS:
            r = tk.Frame(left, bg=BG)
            r.pack(fill='x')
            for text, step, can in (('← ใหม่กว่า', -ROWS, self.at > 0), ('เก่ากว่า →', ROWS, self.at + ROWS < len(all))):
                if can:
                    theme.Button(r, text=text, command=lambda step=step: (setattr(self, 'at', self.at + step), self.page.show()), size=11, pady=4, bg=SOFT, fg=TEXT).pack(side='left', padx=(0, 6))

    def one(self, right, d):
        total = d['total'] or sum(d['took'].values())
        top = theme.card(right, padx=14, pady=8)
        top.pack(fill='x', pady=(0, 8))
        r = tk.Frame(top, bg=CARD)
        r.pack(fill='x')
        tk.Label(r, text=f'โดน {total:,}' + (f' ใน {d["sec"]:g} วินาที' if d['sec'] is not None else '') + (f' · {d["hits"]} ครั้ง' if d['hits'] else ''), bg=CARD, fg=RED, font=(FONT, 17, 'bold')).pack(side='left')
        sure(r, 'ลบ', lambda: (self.store.drop(d), self.page.show())).pack(side='right')
        where = d.get('map', '') + (f' (เลเวล {d["level"]})' if d.get('level') else '')
        tk.Label(top, text=' · '.join(x for x in (time.strftime('%d/%m/%Y %H:%M', time.localtime(d['time'])), where, d.get('farm'), f'build: {d["build"]}' if d.get('build') else '') if x), bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')
        r = tk.Frame(top, bg=CARD)
        r.pack(fill='x', pady=(4, 0))
        tk.Label(r, text='โน้ต', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left', padx=(0, 6))
        e = entry(r, d['note'], 50)
        e.configure(justify='left')
        e.pack(side='left', fill='x', expand=True, ipady=2)

        def keep(_):
            if d in self.store.all and e.get().strip() != d['note']:
                d['note'] = e.get().strip()
                self.store.save()
        e.bind('<Return>', keep)
        e.bind('<FocusOut>', keep)

        body = tk.Frame(right, bg=BG)
        body.pack(fill='x')
        body.columnconfigure(0, weight=1)
        a = tk.Frame(body, bg=BG)
        a.grid(row=0, column=0, sticky='new', padx=(0, 8))
        f = theme.card(a, padx=14, pady=8)
        f.pack(fill='x', pady=(0, 8))
        f.columnconfigure(1, weight=1)
        for i, text in enumerate(('ดาเมจที่โดน', '', 'โดนจริง', 'กันไว้ได้')):
            if text:
                tk.Label(f, text=text, bg=CARD, fg=ACCENT, font=(FONT, 12, 'bold')).grid(row=0, column=i, columnspan=2 if not i else 1, sticky='w' if not i else 'e', padx=(0 if not i else 14, 0))
        for n, t in enumerate(sorted(d['took'], key=lambda t: -d['took'][t]), 1):
            c = d['cut'].get(t)
            tk.Label(f, image=self.page.icons[ICONS[t]], bg=CARD, bd=0).grid(row=n, column=0, sticky='w', padx=(0, 8))
            tk.Label(f, text=f'{deaths.NAMES[t]}  {d["took"][t] / max(1, sum(d["took"].values())):.0%}', bg=CARD, fg=INK[t], font=(FONT, 13, 'bold')).grid(row=n, column=1, sticky='w')
            tk.Label(f, text=f'{d["took"][t]:,}', bg=CARD, fg=TEXT, font=(FONT, 13, 'bold')).grid(row=n, column=2, sticky='e')
            tk.Label(f, text=f'~{c:.0%}' if c is not None else '–', bg=CARD, fg=DIM if c is None else GREEN if c >= .7 else GOLD, font=(FONT, 13)).grid(row=n, column=3, sticky='e')
        if not d['ok']:
            tk.Label(f, text='⚠ ผลรวมไม่ตรงกับยอดบนสุด อาจอ่านเลขผิดบางตัว ดูรูปประกอบ', bg=CARD, fg=GOLD, font=(FONT, 11), wraplength=400, justify='left').grid(row=9, column=0, columnspan=4, sticky='w')
        f = theme.card(a, padx=14, pady=8)
        f.pack(fill='x')
        tk.Label(f, text='เอาไปปรับ build', bg=CARD, fg=ACCENT, font=(FONT, 13, 'bold')).pack(anchor='w', pady=(0, 2))
        for text, weak in deaths.advice(d):
            r = tk.Frame(f, bg=CARD)
            r.pack(fill='x', pady=2)
            tk.Label(r, text='!' if weak else '•', bg=CARD, fg=RED if weak else DIM, font=(FONT, 12, 'bold'), width=2).pack(side='left', anchor='n')
            tk.Label(r, text=text, bg=CARD, fg=TEXT, font=(FONT, 12), justify='left', anchor='w', wraplength=380).pack(side='left', fill='x')
        if not d.get('stats'):
            tk.Label(f, text='ยังไม่มี build ของคุณตอนที่ตาย เพิ่มที่ "เวอร์ชันของฉัน" แล้วครั้งหน้าจะเทียบให้ละเอียดขึ้น', bg=CARD, fg=GOLD, font=(FONT, 11), wraplength=400, justify='left').pack(anchor='w', pady=(4, 0))

        p = theme.card(body, padx=6, pady=6)
        p.grid(row=0, column=1, sticky='ne')
        if d.get('killer'):
            r = tk.Frame(p, bg=CARD)
            r.pack(fill='x', pady=(0, 6))
            for text, on in (('หน้าสรุป', False), ('ตอนชี้ผู้โจมตี', True)):
                theme.Button(r, text=text, command=lambda on=on: (setattr(self, 'killer', on), self.page.show()), size=11, pady=4, bg=theme.ON if on == self.killer else SOFT, fg='#ffffff' if on == self.killer else DIM).pack(side='left', padx=(0, 6))
        try:
            with Image.open(self.store.folder / d['killer' if self.killer and d.get('killer') else 'picture']) as im:
                im = im.convert('RGB').resize((WIDE, round(im.height * WIDE / im.width)), Image.LANCZOS)
            w = tk.Label(p, bg=CARD, bd=0)
            w.photo = ImageTk.PhotoImage(im)
            w.configure(image=w.photo)
            w.pack()
        except (OSError, KeyError):
            tk.Label(p, text='ไม่มีรูปของครั้งนี้', bg=CARD, fg=DIM, font=(FONT, 12)).pack(padx=40, pady=40)
