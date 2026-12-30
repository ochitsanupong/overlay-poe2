"""The page with the versions of the character: takes one in from a link or the clipboard, and a side by side view of two of them."""
import pathlib
import threading
import time
import tkinter as tk
import webbrowser
from urllib.parse import unquote

from PIL import Image, ImageTk

import builds
import deathwin
import prices
import theme
import treewin
from runwin import cut, entry, sure
from theme import ACCENT, BG, CARD, DIM, FONT, GOLD, GREEN, RED, SOFT, TEXT

ROWS = 12       # versions in the list at once
HOW = 'เทียบกับคนอื่น: build ที่วางไว้จะถูกเก็บให้เอง และจำว่าเทียบกับเวอร์ชันไหนของคุณ\n\nช่องลิงก์รับ: pobb.in, maxroll, pob.codes, poe2db, pastebin หรือโค้ด PoB\n\nตัวละครใน poe.ninja: เปิดหน้านั้น กดคัดลอกโค้ด PoB แล้วมาวางที่นี่'
NINJA = 'poe.ninja ไม่เปิดให้โปรแกรมอื่นดึง build จากลิงก์: เปิดหน้านั้น กดคัดลอกโค้ด Path of Building แล้ววางโค้ดในช่องนี้แทน'
RARE = {'unique': theme.ink('#d98b4a'), 'relic': theme.ink('#d98b4a'), 'rare': theme.ink('#e8dc6a'), 'magic': theme.ink('#8f9bff'), 'normal': theme.ink('#d5d0df')}
VIEWS = (('stats', 'ค่าพลัง'), ('gear', 'ของสวมใส่'), ('skills', 'สกิล'), ('nodes', 'Passive'))
SIDES = '#7fc4ff', '#ffb46b', '#d9ccff'
A, B, BOTH = map(theme.ink, SIDES)      # colours of the two sides, and of what both have


ICON = 22       # px


def called(got, link):
    """A name for the build of someone else: whose it is, class, level and main skill"""
    who = unquote(link.split('//')[-1].split('?')[0].rstrip('/'))
    who = who.rpartition('/')[2] if '/character/' in who else who
    skill = next((k['name'] for k in got.get('skills') or [] if k.get('name')), '')
    return ' · '.join(x for x in (who, ' '.join(x for x in (got.get('class'), got.get('level')) if x), skill) if x) or 'Build'


class Page:
    def __init__(self, frame, settings, save_settings):
        self.stage = theme.Stage(frame)
        self.stage.pack(fill='both', expand=True)
        self.frame, self.settings, self.save_settings = frame, settings, save_settings
        self.duel, self.part, self.every = False, 'stats', False       # duel: 'self' or 'other' for a side by side view; part: of VIEWS; every: also what is the same
        self.pairs = {'self': [None, None], 'other': [None, None]}      # what is shown in each of them
        self.mapped = False     # the tree in place of the numbers, for a version by itself
        self.seen = None, None      # (pair, place in its tree) that was looked at last
        self.source = ''        # link of someone's profile that cannot be loaded: the code that is pasted next is of that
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
        self.heroes, self.naming = builds.Heroes(), False       # naming: the boxes for the name of a character are open
        if not self.heroes.all:     # from before there was more than one
            first = next((v for v in self.store.all if not v.get('guide')), None)
            self.heroes.add(first and first['class'] or 'ตัวละคร 1', fresh=not first, profile=settings().get('profile') or next((v['link'] for v in self.store.all if not v.get('guide') and builds.PROFILE.match(v['link'])), ''))
        for x, store in [(v, self.store) for v in self.store.all if not v.get('guide')] + [(d, self.falls.store) for d in self.falls.store.all]:
            if x.get('hero') not in [h['id'] for h in self.heroes.all]:
                x['hero'] = self.heroes.all[0]['id']
                store.save()
        self.how = False        # how to copy from poe.ninja is shown
        for v in self.others:       # named before 2026.12.27.10, with the address as it is written in a link
            if '%' in v['name'] and v['link'] and v['name'].endswith(v['link'].split('?')[0].rstrip('/').rpartition('/')[2]):
                v['name'] = called(v, v['link'])
                self.store.save()
        self.show()

    pair = property(lambda self: self.pairs[self.duel])
    own = property(lambda self: self.of(self.heroes.now))      # versions of the character that is chosen
    others = property(lambda self: [v for v in self.store.all if v.get('guide')])

    def belongs(self, x, h):
        """x: a version or a death. What is of nobody, as from an old copy of the file, goes to the first character."""
        ids = [o['id'] for o in self.heroes.all]
        return (x['hero'] if x.get('hero') in ids else ids[0]) == h['id']

    def of(self, h):
        return [v for v in self.store.all if not v.get('guide') and self.belongs(v, h)]

    def deaths_now(self):
        return [d for d in self.falls.store.all if self.belongs(d, self.heroes.now)]

    # ---- characters

    def pick_hero(self, h, show=True):
        self.heroes.pick(h)
        self.view = self.other = None
        self.at, self.falls.at, self.said, self.pairs['self'] = 0, 0, ('', DIM), [None, None]
        if show:
            self.show()

    def played(self, name):
        """The log of the game told the name of a character. Only one that the player gave here counts: it may be of somebody in the party."""
        h = next((h for h in self.heroes.all if h['game'] and h['game'].lower() == name.lower()), None)
        if h and h is not self.heroes.now:
            self.pick_hero(h, False)
            return h

    def new_hero(self):
        self.pick_hero(self.heroes.add(f'ตัวละคร {len(self.heroes.all) + 1}', fresh=True), False)
        self.naming = True
        self.show()

    def drop_hero(self, h):
        for v in self.of(h):
            self.store.all.remove(v)
        self.store.save()
        for d in [d for d in self.falls.store.all if self.belongs(d, h)]:
            self.falls.store.drop(d)
        self.heroes.drop(h)
        self.naming = False
        self.pick_hero(self.heroes.now)

    def name_hero(self, h, key, text):
        text = text.strip()
        if text != h[key] and (text or key != 'name'):
            h[key] = text
            h.pop('fresh' if key == 'name' else '', None)
            self.heroes.save()

    def move(self, v, h):
        """A version to another character"""
        v['hero'] = h['id']
        self.store.save()
        self.pick_hero(h, False)
        self.view = v
        self.say(f'ย้ายไปที่ {h["name"]} แล้ว', GREEN)

    def crowd(self):
        """The row with the characters"""
        row, now = tk.Frame(self.frame, bg=BG), self.heroes.now
        row.pack(fill='x', pady=(0, 6))
        tk.Label(row, text='ตัวละคร', bg=BG, fg=DIM, font=(FONT, 12)).pack(side='left', padx=(0, 8))
        for h in self.heroes.all:
            on, n = h is now, len(self.of(h))
            theme.Button(row, text=cut(h['name'], 22) + (f'  {n}' if n else ''), command=lambda h=h: self.pick_hero(h), size=12, pady=5, padx=14, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        theme.Button(row, text='+ เพิ่มตัวละคร', command=self.new_hero, size=11, pady=5, padx=12, bg=SOFT, fg=ACCENT).pack(side='left', padx=(4, 6))
        theme.Button(row, text='เสร็จ' if self.naming else 'แก้ชื่อ / ลบ', command=lambda: (setattr(self, 'naming', not self.naming), self.show()), size=11, pady=5, padx=12, bg=SOFT, fg=TEXT).pack(side='left')
        theme.help(row, 'แต่ละตัวละครมีเวอร์ชัน ลิงก์ poe.ninja และบันทึกการตายของตัวเอง\nตัวที่เลือกอยู่ใช้แนะนำแมพที่ควรเลี่ยงด้วย\n\nวาง build คนละอาชีพ โปรแกรมแยกเป็นตัวละครใหม่ให้เอง\nใส่ชื่อในเกมไว้ จะสลับตัวละครให้เองเมื่อตัวนั้นเลเวลอัปหรือตาย (log ของเกมบอกชื่อแค่ตอนนั้น)', padx=8)
        if not self.naming:
            return
        f = theme.card(self.frame, padx=14, pady=8)
        f.pack(fill='x', pady=(0, 8))
        for key, label, w in (('name', 'ชื่อที่แสดง', 24), ('game', 'ชื่อในเกม (ไม่บังคับ)', 24)):
            tk.Label(f, text=label, bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left', padx=(0, 6))
            e = entry(f, now[key], w)
            e.configure(justify='left')
            e.pack(side='left', padx=(0, 16), ipady=3)
            e.bind('<FocusOut>', lambda _, e=e, key=key: self.name_hero(now, key, e.get()))
            e.bind('<Return>', lambda _, e=e, key=key: (self.name_hero(now, key, e.get()), setattr(self, 'naming', False), self.show()))
        if len(self.heroes.all) > 1:
            sure(f, 'ลบตัวละครนี้และทุกเวอร์ชัน', lambda: self.drop_hero(now)).pack(side='right')

    def say(self, text, colour):
        self.said = text, colour
        if colour == GREEN:
            self.typed = {}
        self.show()

    def paste(self, side=None):
        try:
            text = self.frame.clipboard_get()
        except tk.TclError:
            text = ''
        if not text.strip():
            self.say('ยังไม่มีอะไรที่คัดลอกไว้', GOLD)
            return
        self.load(text, side)

    def load(self, text, side=None):
        """A link, a code or the text of a page. side: 1 for the build of someone else, or such a build itself, to load it once more; else it is a version of the player's own."""
        text = text.strip()
        self.typed = {} if isinstance(side, dict) else {side: text}
        link = builds.PROFILE.search(text) if len(text) < 500 else None
        raw = builds.site(text)
        if raw and not self.busy:
            self.busy = True
            self.say('กำลังโหลด build จากลิงก์…', GOLD)
            box = []
            threading.Thread(target=self.fetch, args=(raw, box), daemon=True).start()
            self.wait(box, text, side)
        elif link and not builds.read(text):
            if side:
                self.typed, b = {}, self.pairs['other'][1]
                if b in self.others and not b['link'] and time.time() - b['time'] < 900:       # the code came first
                    b['name'] = called(b, link[0]) if b['name'] == called(b, '') else b['name']
                    b['link'] = link[0]
                    self.store.save()
                    self.say(f'ใส่ลิงก์ต้นทางให้แล้ว: {b["name"]}', GREEN)
                else:
                    self.source = link[0]
                    self.say('ได้ลิงก์แล้ว เหลือโค้ดอีกอย่าง ทำขั้นที่ 2 ด้านล่าง', GOLD)
            else:
                self.heroes.now['profile'] = link[0]
                self.heroes.save()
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
        page = builds.PROFILE.search(text) if got['source'] == 'poe.ninja' else None
        if isinstance(side, dict):
            v = side
            if v['stats'] == got['stats'] and v['code'] == got.get('code', ''):
                self.say('ต้นทางยังเหมือนเดิม', GREEN)
                return
            v.update(got, seen=time.time())
            self.details.pop(v['time'], None)
            self.store.save()
            self.say(f'อัปเดตแล้ว: {v["name"]}', GREEN)
            return
        if side:
            link, self.source = link or (page[0] if page else self.source), ''
            v = next((o for o in self.others if o['stats'] == got['stats'] and o['code'] == got.get('code', '')), None)
            if not v:
                name = called(got, link)
                v = self.store.add({**got, 'guide': True}, name, link)
            self.pairs['other'][1], self.how = v, False
            self.meet()
            self.say(f'เก็บไว้แล้ว: {v["name"]}', GREEN)
            return
        link = link or (page[0] if page else '')
        h, more, kind = self.heroes.now, '', got.get('class') or ''
        its = lambda h: next((v['class'] for v in self.of(h) if v['class']), '')       # the class of its newest version
        same = next((v for h in self.heroes.all for v in self.of(h)[:1] if v['stats'] == got['stats']), None)
        if same:
            self.pick_hero(next(h for h in self.heroes.all if self.belongs(same, h)), False)
            self.say('เหมือนเวอร์ชันล่าสุดทุกค่า จึงไม่ได้เพิ่ม', GOLD)
            return
        if builds.other_hero(its(h), kind):
            there = next((x for x in self.heroes.all if its(x) == kind), None)
            h = there or self.heroes.add(kind)
            more = f' · คนละอาชีพกับตัวเดิม จึงเก็บไว้ที่ {h["name"]}' + ('' if there else ' (ตัวละครใหม่)') + ' ย้ายได้ที่ช่อง "ตัวละคร"'
            self.pick_hero(h, False)
        elif not self.of(h) and kind and h.get('fresh'):
            h['name'] = kind
        if page or link and builds.PROFILE.match(link):
            h['profile'] = link
        self.heroes.save()
        self.naming = False
        self.view, self.other, self.at = self.store.add({**got, 'hero': h['id']}, f'เวอร์ชัน {len(self.of(h)) + 1}', link or (h['profile'] if got['source'] == 'poe.ninja' else '')), None, 0
        self.say(f'บันทึกแล้ว อ่านได้ {len(got["stats"])} ค่า {len(got["skills"])} สกิล · ตั้งชื่อเวอร์ชันได้ด้านล่าง' + more, GREEN)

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
            else:
                e.after_idle(lambda: e.winfo_exists() and e.selection_range(0, 'end'))       # what is pasted takes its place
        e.bind('<FocusIn>', into)
        e.bind('<Button-3>', lambda _: (e.focus_set(), into(_), e.delete(0, 'end'), e.event_generate('<<Paste>>')))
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
        all = self.own
        if self.view not in all:
            self.view = all[0] if all else None
        bar = tk.Frame(self.frame, bg=BG)
        bar.pack(fill='x', pady=(0, 6))
        tk.Label(bar, text='Build', bg=BG, fg=GOLD, font=(FONT, 18, 'bold')).pack(side='left', padx=(0, 14))
        for text, duel, falling in (('เวอร์ชันของฉัน', False, False), ('เทียบเวอร์ชันของฉัน', 'self', False), ('เทียบกับคนอื่น', 'other', False), ('บันทึกการตาย', False, True)):
            on = (duel, falling) == (self.duel, self.falling)
            theme.Button(bar, text=text, command=lambda duel=duel, falling=falling: self.turn(duel, falling), size=13, pady=5, padx=16, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        theme.help(bar, deathwin.HOW if self.falling else HOW, padx=4)
        self.crowd()
        if self.falling:
            return self.falls.draw(self.frame)
        profile = self.heroes.now['profile']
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
        if self.other not in all or self.other == self.view:
            self.other = next(iter(all[i + 1:]), None)
        self.head(right, self.view, all)
        row = tk.Frame(right, bg=BG)
        row.pack(fill='x', pady=(0, 8))
        for on, text in ((False, 'ค่าพลัง'), (True, 'Passive tree')):
            theme.Button(row, text=text, command=lambda on=on: (setattr(self, 'mapped', on), self.show()), size=12, pady=5, padx=16, bg=theme.ON if on == self.mapped else SOFT, fg='#ffffff' if on == self.mapped else DIM).pack(side='left', padx=(0, 6))
        d = self.detail(self.view) if self.mapped else None
        if d:
            self.stage.update_idletasks()
            f = theme.card(right, padx=10, pady=8)
            f.pack(anchor='w')
            w, h = self.stage.winfo_width() - body.winfo_children()[0].winfo_reqwidth() - 40, self.stage.winfo_height() - self.frame.winfo_reqheight() - 60
            self.map(f, w, max(430, min(h, self.stage.winfo_height() - 270)), d['nodes'], d['nodes'], ('mine', self.view['time']), ((f'ใช้ {len(d["nodes"])} จุด', BOTH),))
        elif self.mapped:
            tk.Label(right, text='เวอร์ชันนี้ไม่มีโค้ด PoB จึงไม่มีข้อมูล Passive', bg=BG, fg=GOLD, font=(FONT, 13)).pack(anchor='w')
        else:
            self.compare(right, self.view, self.other)

    # ---- side by side

    def meet(self):
        """Which build of the player's own goes with the other one: the one that was chosen for it, else the newest."""
        pair, own = self.pairs['other'], self.own
        v = pair[1]
        pair[0] = next((o for o in own if v and o['time'] == v.get('with')), own[0] if own else None)

    def choose(self, v):
        """Another one of the player's own. It is kept for this pair; the newest stays the newest when one more comes."""
        self.pair[0], o = v, self.pair[1]
        if self.duel == 'other' and o:
            o['with'] = None if v is self.own[0] else v['time']
            self.store.save()

    def side_by_side(self, own):
        others = own if self.duel == 'self' else self.others
        a, b = self.pair
        if self.duel == 'self':
            a = a if a in own else next((v for v in own if v is not b), None)
            b = b if b in own and b is not a else next((v for v in own if v is not a), None)
            self.pair[:] = a, b
        else:
            if b not in others:
                self.pair[1] = others[0] if others else None
            self.meet()
            a, b = self.pair
        top = tk.Frame(self.frame, bg=BG)
        top.pack(fill='x', pady=(0, 8))
        top.columnconfigure((0, 2), weight=1, uniform='s')
        self.corner(top, 0, a, A, own)
        self.corner(top, 1, b, B, others)
        if self.duel == 'self':
            theme.Button(top, text='⇄', command=lambda: (self.pair.reverse(), self.show()), size=16, pady=8, padx=12, bg=SOFT, fg=TEXT).grid(row=0, column=1, padx=8)
        else:
            tk.Label(top, text='vs', bg=BG, fg=DIM, font=(FONT, 14, 'bold')).grid(row=0, column=1, padx=10)
        if self.duel == 'other' and (self.how or self.source or not b):
            self.guide()
        if not a or not b:
            tk.Label(self.frame, text='ต้องมีเวอร์ชันของคุณอย่างน้อย 2 เวอร์ชัน' if self.duel == 'self' else 'วาง build ของคนอื่นที่ฝั่ง B ก่อน' if a else 'เพิ่ม build ของคุณที่ "เวอร์ชันของฉัน" ก่อน', bg=BG, fg=DIM, font=(FONT, 14)).pack(pady=30)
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
            who = ' และ '.join(n for n, d in zip(self.names, (da, db)) if not d)
            tk.Label(self.frame, text=f'ฝั่ง {who} ไม่มีโค้ด PoB เลยเทียบได้แค่ค่าพลัง · ถ้าอยากเทียบส่วนนี้ ให้ใส่เป็นลิงก์หรือโค้ด PoB', bg=BG, fg=GOLD, font=(FONT, 13)).pack(anchor='w', pady=14)
            return
        {'gear': self.gear, 'skills': self.skills, 'nodes': self.nodes}[self.part](da, db)

    names = property(lambda self: ('A (ของเรา)', 'B (คนอื่น)') if self.duel == 'other' else ('A', 'B'))

    def guide(self):
        """How to bring a build from poe.ninja: two things to copy, with where the buttons are on that page."""
        f = theme.card(self.frame, padx=16, pady=10)
        f.pack(fill='x', pady=(0, 8))
        f.columnconfigure((0, 1), weight=1, uniform='g')
        top = tk.Frame(f, bg=CARD)
        top.grid(row=0, column=0, columnspan=2, sticky='ew', pady=(0, 6))
        tk.Label(top, text='วิธีเอา build จาก poe.ninja มาเทียบ', bg=CARD, fg=ACCENT, font=(FONT, 14, 'bold')).pack(side='left')
        tk.Label(top, text='เปิดหน้าตัวละครของคนนั้น แล้วคัดลอก 2 อย่าง ทำข้อไหนก่อนก็ได้', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left', padx=12)
        if self.source:
            theme.Button(top, text='เปิดหน้านั้น ↗', command=lambda: webbrowser.open(self.source), size=11, pady=4, padx=10).pack(side='right')
        page = '#1b1f2a'
        for i, (title, where, after) in enumerate((('1. ลิงก์', 'กด Copy link มุมขวาบนของหน้า', 'ได้ชื่อตัวละคร และปุ่ม "ดูต้นทาง"'), ('2. โค้ด', 'ใต้ IMPORT CODE FOR PATH OF BUILDING กดไอคอนข้างช่องโค้ด', 'ได้ค่าพลัง ของ สกิล และ Passive'))):
            c = tk.Frame(f, bg=CARD)
            c.grid(row=1, column=i, sticky='nsew', padx=(0, 10) if not i else (10, 0))
            done = not i and self.source
            tk.Label(c, text=title + ('  ✓ ได้แล้ว: ' + cut(called({}, self.source), 26) if done else ''), bg=CARD, fg=GREEN if done else GOLD, font=(FONT, 13, 'bold')).pack(anchor='w')
            tk.Label(c, text=where, bg=CARD, fg=TEXT, font=(FONT, 12)).pack(anchor='w')
            p = tk.Canvas(c, width=420, height=74, bg=CARD, highlightthickness=0)       # a sketch of that part of the page
            p.pack(anchor='w', pady=6)
            p.create_rectangle(0, 0, 419, 73, fill=page, outline=theme.EDGE)
            box = lambda x, y, w, h, text, fill='#262c3a', ink='#c9cfdb', line='': (p.create_rectangle(x, y, x + w, y + h, fill=fill, outline=line, width=2 if line else 1), p.create_text(x + w / 2, y + h / 2, text=text, fill=ink, font=(FONT, 10)))
            if not i:
                box(14, 20, 140, 32, 'Back to character list', '#3f8f68', '#ffffff')
                box(222, 20, 78, 32, '☆ Favorite', '#3f8f68', '#ffffff')
                box(310, 20, 92, 32, '⧉ Copy link', line=GOLD, ink='#ffffff')
            else:
                p.create_text(14, 15, text='IMPORT CODE FOR PATH OF BUILDING', fill='#9aa3b5', font=(FONT, 9, 'bold'), anchor='w')
                box(14, 30, 170, 32, 'eNrtfWtz3Day6OfVr2…', '#12151d')
                box(192, 30, 38, 32, '', line=GOLD)
                p.create_rectangle(204, 38, 218, 55, outline='#ffffff')        # a clipboard
                p.create_rectangle(208, 35, 214, 40, fill='#ffffff', outline='')
                box(238, 30, 38, 32, '↗')
                box(284, 30, 118, 32, 'Build Planner', ink='#62d39b')
            r = tk.Frame(c, bg=CARD)
            r.pack(anchor='w')
            if not done:
                theme.Button(r, text='แล้วกลับมากดตรงนี้เพื่อวาง', command=lambda: self.paste(1), size=11, pady=4, padx=12).pack(side='left', padx=(0, 10))
            tk.Label(r, text=after, bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='left')

    def detail(self, v):
        if v['time'] not in self.details:
            self.details[v['time']] = builds.detail(v)
        return self.details[v['time']]

    def corner(self, top, i, v, ink, all):
        """One side: which build it is, and a box for a new one."""
        f = theme.card(top, padx=14, pady=8)
        f.grid(row=0, column=i * 2, sticky='nsew')
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x')
        tk.Label(r, text=self.names[i], bg=CARD, fg=ink, font=(FONT, 14 if self.duel == 'other' else 20, 'bold')).pack(side='left', padx=(0, 10))
        guide = i and self.duel == 'other'
        if guide and v:
            sure(r, 'ลบ', lambda: (self.store.all.remove(v), self.store.save(), self.show())).pack(side='right', padx=(6, 0))
            if v['link'].startswith(('https://', 'http://')):
                theme.Button(r, text='ดูต้นทาง ↗', command=lambda: webbrowser.open(v['link']), size=11, pady=4, padx=10).pack(side='right', padx=(6, 0))
        if self.duel == 'other' and not i and v and v is not all[0]:
            theme.Button(r, text='ใช้เวอร์ชันล่าสุด', command=lambda: (self.choose(all[0]), self.show()), size=11, pady=4, padx=10).pack(side='right', padx=(6, 0))
        if all:
            names = [cut(o['name'], 60) for o in all] if guide else [f'{cut(o["name"], 40)}  ({time.strftime("%d/%m %H:%M", time.localtime(o.get("seen") or o["time"]))})' for o in all]
            u = theme.Combobox(r, state='readonly', values=names, font=(FONT, 12), width=30)
            if v:
                u.current(next(n for n, o in enumerate(all) if o is v))
            u.pack(side='left', fill='x', expand=True, ipady=3)

            def pick(_):
                new = all[u.current()]
                if guide:
                    self.pair[1] = new
                    self.meet()
                elif self.duel == 'other':
                    self.choose(new)
                else:
                    if new is self.pair[1 - i]:
                        self.pair[1 - i] = self.pair[i]
                    self.pair[i] = new
                self.show()
            u.bind('<<ComboboxSelected>>', pick)
            u.bind('<MouseWheel>', lambda e: 'break')       # else scrolling the page over it changes the build
        if guide:
            r = tk.Frame(f, bg=CARD)
            r.pack(fill='x', pady=(6, 4))
            self.address(r, lambda text: self.load(text, 1), 'ลิงก์ / โค้ด PoB ของคนอื่น', 'เก็บไว้เทียบ', 20, 1)
            theme.Button(r, text='วางจากที่คัดลอกไว้', command=lambda: self.paste(1), size=12, pady=6, padx=12, bg=SOFT, fg=TEXT).pack(side='left', padx=(6, 0))
            theme.Button(r, text='?', command=lambda: (setattr(self, 'how', not self.how), setattr(self, 'source', ''), self.show()), size=12, pady=6, padx=12, bg=theme.ON if self.how else SOFT, fg=TEXT).pack(side='left', padx=(6, 0))
        if not v:
            if self.duel == 'other' and not i:
                tk.Label(f, text='ยังไม่มี build ของคุณ เพิ่มได้ที่ "เวอร์ชันของฉัน"', bg=CARD, fg=DIM, font=(FONT, 12)).pack(anchor='w', pady=6)
            return
        r = tk.Frame(f, bg=CARD)
        r.pack(fill='x', pady=(4, 0))
        if guide:
            if builds.site(v['link']):
                theme.Button(r, text='โหลดจากต้นทางใหม่', command=lambda: self.load(v['link'], v), size=10, pady=3, padx=8, bg=SOFT, fg=TEXT).pack(side='right', padx=(6, 0))
            for key, label, w in (('name', 'ชื่อ', 20), ('link', 'ต้นทาง', 24)):
                tk.Label(r, text=label, bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='left', padx=(0, 4))
                e = entry(r, v[key], w)
                e.configure(justify='left')
                e.pack(side='left', padx=(0, 10), fill='x', expand=True)
                for event in ('<Return>', '<FocusOut>'):
                    e.bind(event, lambda _, e=e, key=key: self.rename(v, key, e.get()))
        who = ' '.join(x for x in (v['class'], f'เลเวล {v["level"]}' if v['level'] else '') if x)
        tk.Label(f if guide else r, text=' · '.join(x for x in (who, 'จาก ' + v['source']) if x), bg=CARD, fg=DIM, font=(FONT, 11)).pack(anchor='w')

    def stats(self, row, a, b):
        """All numbers of both, and how far B is from A."""
        x, y = a['stats'], b['stats']
        better = [0, 0]
        for key, *_ in builds.STATS:
            if key in x and key in y and abs(x[key] - y[key]) > max(1e-6, abs(x[key]) * 5e-4):
                better[y[key] > x[key]] += 1
        tk.Label(row, text=f'{self.names[0]} สูงกว่า {better[0]} ค่า', bg=BG, fg=A, font=(FONT, 13, 'bold')).pack(side='left', padx=(16, 0))
        tk.Label(row, text=f'{self.names[1]} สูงกว่า {better[1]} ค่า', bg=BG, fg=B, font=(FONT, 13, 'bold')).pack(side='left', padx=12)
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
            for i, (text, ink, w) in enumerate(((group, ACCENT, 0), ('', DIM, 0), (self.names[0], A, 95), (self.names[1], B, 95), ('คนอื่นต่างจากเรา' if self.duel == 'other' else 'B ต่างจาก A', DIM, 150))):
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
        for i, (v, letter, ink) in enumerate(((self.pair[0], self.names[0], A), (self.pair[1], self.names[1], B)), 1):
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

    def map(self, parent, w, h, x, y, looked, says):
        """The tree with a line of words over it. looked: what it is of, to come back to the same place"""
        r = tk.Frame(parent, bg=CARD)
        r.pack(fill='x', pady=(0, 6))
        for text, ink in says:
            tk.Label(r, text='● ' + text, bg=CARD, fg=ink, font=(FONT, 12, 'bold')).pack(side='left', padx=(0, 14))
        tree = treewin.View(parent, w, h, x, y, SIDES, self.seen[1] if self.seen[0] == looked else None, lambda at: setattr(self, 'seen', (looked, at)))
        tree.pack()
        theme.Button(r, text='พอดีจอ', command=tree.whole, size=11, pady=4, padx=10, bg=SOFT, fg=TEXT).pack(side='right')
        tk.Label(r, text='ลาก = เลื่อน · ล้อ = ซูม', bg=CARD, fg=DIM, font=(FONT, 11)).pack(side='right', padx=10)
        return tree

    def nodes(self, da, db):
        """The tree with the points of both, and the notables by name; a click on a name goes there."""
        x, y = da['nodes'], db['nodes']
        body = tk.Frame(self.frame, bg=BG)
        body.pack(fill='both')
        body.columnconfigure(0, weight=1)
        self.stage.update_idletasks()
        room = self.stage.winfo_width() - 380, max(430, self.stage.winfo_height() - self.frame.winfo_reqheight() - 40)
        left, right = theme.card(body, padx=10, pady=8), tk.Frame(body, bg=BG)
        left.grid(row=0, column=0, sticky='nw')
        right.grid(row=0, column=1, sticky='new', padx=(8, 0))
        tree = self.map(left, room[0] - 40, room[1] - 60, x, y, (self.duel, *(v['time'] for v in self.pair)), ((f'เฉพาะ {self.names[0]} {len(x - y)}', A), (f'เฉพาะ {self.names[1]} {len(y - x)}', B), (f'เหมือนกัน {len(x & y)}', BOTH)))
        for who, some, ink in ((f'เฉพาะ {self.names[0]}', x - y, A), (f'เฉพาะ {self.names[1]}', y - x, B), ('เหมือนกัน', x & y, BOTH)):
            names = sorted({builds.NOTABLES[n] for n in some if n in builds.NOTABLES})
            f = theme.card(right, padx=12, pady=6)
            f.pack(fill='x', pady=(0, 6))
            tk.Label(f, text=f'{who} · {len(names)} notable', bg=CARD, fg=ink, font=(FONT, 12, 'bold'), width=30, anchor='w').grid(row=0, column=0, columnspan=2, sticky='w')
            f.columnconfigure((0, 1), weight=1, uniform='m')
            for n, name in enumerate(names):
                l = tk.Label(f, text=cut(name, 20), bg=CARD, fg=TEXT, font=(FONT, 11), cursor='hand2')
                l.grid(row=1 + n // 2, column=n % 2, sticky='w')
                l.bind('<Button-1>', lambda _, name=name: tree.go(name))

    def versions(self, body, all):
        f = tk.Frame(body, bg=BG)
        f.grid(row=0, column=0, sticky='nw')
        self.at = max(0, min(self.at, (len(all) - 1) // ROWS * ROWS))
        for v in all[self.at:self.at + ROWS]:
            on, s = v is self.view, v['stats']
            c = theme.card(f, padx=12, pady=5, bg=theme.ON if on else CARD)
            c.pack(fill='x', pady=(0, 5))
            tk.Label(c, text=cut(v['name'], 26), bg=c['bg'], fg='#ffffff' if on else TEXT, font=(FONT, 12, 'bold'), width=28, anchor='w').pack(anchor='w')
            tk.Label(c, text=time.strftime('%d/%m %H:%M', time.localtime(v['time'])) + f' · Life {builds.short(s.get("life", 0))} · DPS {builds.short(s.get("dps", 0))}', bg=c['bg'], fg='#ffeaf6' if on and theme.LIGHT else '#d9c9ff' if on else DIM, font=(FONT, 10)).pack(anchor='w')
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
        sure(a, 'ลบ', lambda: (self.store.all.remove(v), self.store.save(), self.show())).pack(side='right')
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
        crowd = self.heroes.all
        if len(crowd) > 1:
            tk.Label(a, text='ตัวละคร', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left', padx=(18, 6))
            m = theme.Combobox(a, state='readonly', values=[h['name'] for h in crowd], width=20, font=(FONT, 11))
            m.current(crowd.index(self.heroes.now))
            m.pack(side='left')
            m.bind('<<ComboboxSelected>>', lambda _: crowd[m.current()] is not self.heroes.now and self.move(v, crowd[m.current()]))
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
        if text.strip() != v[key] and (text.strip() or key != 'name'):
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
