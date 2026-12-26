"""The page with the versions of the character: takes one in from the clipboard, and compares two."""
import pathlib
import threading
import time
import tkinter as tk
import webbrowser
from tkinter import ttk

from PIL import Image, ImageTk

import builds
import prices
import theme
from runwin import cut, entry, sure
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

ROWS = 12       # versions in the list at once
HOW = 'หน้า poe.ninja: กด Ctrl+A แล้ว Ctrl+C   ·   PoB: คัดลอกโค้ด หรือลิงก์ pobb.in   แล้วกด "วาง build"'


ICON = 22       # px


class Page:
    def __init__(self, frame, settings, save_settings):
        self.frame, self.settings, self.save_settings = frame, settings, save_settings
        self.store, self.view, self.other, self.at = builds.Store(), None, None, 0      # view, other: versions that are compared
        self.said, self.busy = (HOW, DIM), False
        sheet = Image.open(pathlib.Path(__file__).parent / 'stats.png')     # one square for each of STATS, and one for skills; drawn for this program
        n = sheet.height
        keys = [s[0] for s in builds.STATS] + ['skill']
        self.icons = {k: ImageTk.PhotoImage(sheet.crop((i * n, 0, i * n + n, n)).resize((ICON, ICON), Image.LANCZOS)) for i, k in enumerate(keys)}
        self.show()

    def say(self, text, colour):
        self.said = text, colour
        self.show()

    def paste(self):
        try:
            text = self.frame.clipboard_get()
        except tk.TclError:
            text = ''
        link = builds.PROFILE.search(text) if len(text) < 500 else None
        raw = builds.site(text)
        if raw and not self.busy:
            self.busy = True
            self.say('กำลังโหลด build จากลิงก์…', GOLD)
            box = []
            threading.Thread(target=self.fetch, args=(raw, box), daemon=True).start()
            self.wait(box, text.strip())
        elif link and not builds.read(text):
            self.save_settings(profile=link[0])
            self.say('จำลิงก์ตัวละครไว้แล้ว · โปรแกรมดึงจากลิงก์นี้เองไม่ได้: กด "เปิด poe.ninja" แล้ว Ctrl+A, Ctrl+C ในหน้านั้น กลับมากด "วาง build"', GOLD)
        else:
            self.take(text)

    @staticmethod
    def fetch(url, box):
        try:
            box.append(prices.get(url, 5_000_000).decode('utf-8', 'replace'))
        except Exception as e:      # any trouble with the site
            print('build not loaded:', e)
            box.append(None)

    def wait(self, box, link):
        if not box:
            self.frame.after(150, lambda: self.wait(box, link))
            return
        self.busy = False
        if box[0] is None:
            self.say('โหลดจากลิงก์ไม่ได้ ลองคัดลอกโค้ด PoB มาวางแทน', RED)
        else:
            self.take(box[0], link)

    def take(self, text, link=''):
        got = builds.read(text)
        if not got:
            self.say('อ่านไม่ได้: ต้องเป็นข้อความทั้งหน้าจาก poe.ninja หรือโค้ด PoB2 ที่คำนวณ stat ไว้แล้ว', RED)
            return
        if self.store.all and self.store.all[0]['stats'] == got['stats']:
            self.say('เหมือนเวอร์ชันล่าสุดทุกค่า จึงไม่ได้เพิ่ม', GOLD)
            return
        page = builds.PROFILE.search(text) if got['source'] == 'poe.ninja' else None
        self.view, self.other, self.at = self.store.add(got, '', link or (page[0] if page else (self.settings().get('profile') or next((v['link'] for v in self.store.all if builds.PROFILE.match(v['link'])), '')) if got['source'] == 'poe.ninja' else '')), None, 0
        self.say(f'บันทึกแล้ว อ่านได้ {len(got["stats"])} ค่า {len(got["skills"])} สกิล · ตั้งชื่อเวอร์ชันได้ด้านล่าง', GREEN)

    def pick(self, v):
        self.view, self.other = v, None
        self.show()

    def show(self):
        for c in self.frame.winfo_children():
            c.destroy()
        all = self.store.all
        if self.view not in all:
            self.view = all[0] if all else None
        bar = tk.Frame(self.frame, bg=BG)
        bar.pack(fill='x', pady=(0, 4))
        tk.Label(bar, text='Build', bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left')
        theme.Button(bar, text='วาง build', command=self.paste, size=13, pady=6, padx=22).pack(side='right')
        profile = self.settings().get('profile') or next((v['link'] for v in all if builds.PROFILE.match(v['link'])), None)
        if profile:
            theme.Button(bar, text='เปิด poe.ninja ↗', command=lambda: webbrowser.open(profile), size=12, pady=6, bg=SOFT, fg=TEXT).pack(side='right', padx=6)
        tk.Label(self.frame, text=self.said[0], bg=BG, fg=self.said[1], font=(FONT, 12), anchor='w', justify='left', wraplength=1380).pack(fill='x', pady=(0, 8))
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
            self.other = all[i + 1] if i + 1 < len(all) else None
        self.head(right, self.view, all)
        self.compare(right, self.view, self.other)

    def versions(self, body, all):
        f = tk.Frame(body, bg=BG)
        f.grid(row=0, column=0, sticky='nw')
        self.at = max(0, min(self.at, (len(all) - 1) // ROWS * ROWS))
        for v in all[self.at:self.at + ROWS]:
            on, s = v is self.view, v['stats']
            c = theme.card(f, padx=12, pady=5, bg=theme.ON if on else CARD)
            c.pack(fill='x', pady=(0, 5))
            tk.Label(c, text=cut(v['name'], 28), bg=c['bg'], fg='#ffffff' if on else TEXT, font=(FONT, 12, 'bold'), width=28, anchor='w').pack(anchor='w')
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
            u = ttk.Combobox(a, state='readonly', values=names, width=38, font=(FONT, 11))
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
            self.frame.after_idle(self.show)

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

    def line(self, f, icon, name, new, old, percent, small=''):
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x')
        change = new - old if new is not None and old is not None else None
        text, colour = '', DIM
        if change is not None and abs(change) > max(1e-6, abs(old) * 5e-4):
            part = f' ({change / abs(old):+.0%})' if old and not percent else ''
            text, colour = ('▲ +' if change > 0 else '▼ −') + builds.short(abs(change), percent) + part, GREEN if change > 0 else RED
        elif change is not None:
            text = '='
        tk.Label(r, text=text, bg=CARD, fg=colour, font=(FONT, 11, 'bold'), width=17, anchor='e').pack(side='right')
        tk.Label(r, text=builds.short(new, percent) if new is not None else '–', bg=CARD, fg=TEXT, font=(FONT, 12, 'bold'), width=9, anchor='e').pack(side='right')
        tk.Label(r, image=self.icons[icon], bg=CARD, bd=0).pack(side='left', padx=(0, 8))
        tk.Label(r, text=name, bg=CARD, fg=TEXT, font=(FONT, 12)).pack(side='left')
        if small:
            tk.Label(f, text=small, bg=CARD, fg=DIM, font=(FONT, 10)).pack(anchor='w', padx=(ICON + 8, 0))
