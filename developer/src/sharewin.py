"""A picture of a farm to show to friends: the profit, maps, best loot and a small chart of an hour, a day, a week or the farm in progress. Made when the
player asks for it, from the log alone. No name of a character or account goes in."""
import ctypes
import io
import math
import pathlib
import re
import time
import tkinter as tk
from tkinter import filedialog

from PIL import Image, ImageDraw, ImageFont, ImageTk

import export
import farm
import logo
import runs
import theme
from journal import clock
from theme import BG, CARD, DIM, EDGE, FONT, GOLD, GREEN, RED, SOFT, TEXT

W, H, U = 1200, 675, 8 / 3      # units of the drawing, and px of one; it is made half as large in the end
BARS = 14
SPANS = {'hour': 'ชั่วโมงล่าสุด', 'day': 'วันนี้', 'week': '7 วัน', 'farm': 'ฟาร์มนี้'}
HERE = pathlib.Path(__file__).parent
fonts = {}
HIGH = re.compile(r'(?<=[\u0e31\u0e34-\u0e37\u0e4d])[\u0e48-\u0e4c]|[\u0e48-\u0e4b](?=\u0e33)')      # marks over another mark: Pillow alone puts them on the same place


def font(size, bold=True):
    key = round(size * U), bold
    if key not in fonts:
        fonts[key] = ImageFont.truetype(str(HERE / ('font-bold.ttf' if bold else 'font.ttf')), key[0], layout_engine=ImageFont.Layout.BASIC)
    return fonts[key]


def chosen(store, span, now=None):
    """The maps of a time, oldest first"""
    now = now or time.time()
    recs = store.session() if span == 'farm' else store.all()
    recs = sorted((r for r in recs if not r.empty), key=lambda r: r.d['start'])
    if span == 'hour':
        return [r for r in recs if r.d['start'] >= now - 3600]
    return export.since(recs, {'day': 1, 'week': 7}.get(span))


def groups(recs, span, now=None):
    """[(label, maps)] for the bars: every map, or in a day its hours, in a week its days"""
    at = lambda r, how: time.strftime(how, time.localtime(r.d['start']))
    if span == 'day' and len(recs) > BARS:
        first, last = int(at(recs[0], '%H')), int(at(recs[-1], '%H'))
        return [(f'{h:02}:00', [r for r in recs if int(at(r, '%H')) == h]) for h in range(first, last + 1)]
    if span == 'week':
        t = time.localtime(now)
        days = [time.localtime(time.mktime((t.tm_year, t.tm_mon, t.tm_mday - i, 12, 0, 0, 0, 0, -1))) for i in range(6, -1, -1)]
        return [(time.strftime('%d/%m', d), [r for r in recs if at(r, '%Y%m%d') == time.strftime('%Y%m%d', d)]) for d in days]
    if len(recs) <= BARS:
        return [(at(r, '%H:%M'), [r]) for r in recs]
    n = math.ceil(len(recs) / BARS)
    return [(f'{i + 1}-{min(i + n, len(recs))}', recs[i:i + n]) for i in range(0, len(recs), n)]


def draw(x, recs, span, gains, now=None):
    """(the picture, True when icons are still on their way). x: runwin.Rounds; gains: runwin.gains"""
    now, wait = now or time.time(), False
    im = Image.new('RGB', (round(W * U), round(H * U)), BG)
    d = ImageDraw.Draw(im)
    box = lambda x0, y0, x1, y1, r, **k: d.rounded_rectangle([round(v * U) for v in (x0, y0, x1, y1)], round(r * U), **k)

    def text(px, py, words, size, colour, anchor='ls', bold=True, room=None):
        """Smaller when there is no room for it, then cut"""
        while room and size > 13 and font(size, bold).getlength(words) > room * U:
            size -= 1
        if room and font(size, bold).getlength(words) > room * U:
            while words and font(size, bold).getlength(words + '…') > room * U:
                words = words[:-1]
            words += '…'
        f, plain = font(size, bold), HIGH.sub('', words)
        left = px * U - f.getlength(plain) * {'l': 0, 'm': .5, 'r': 1}[anchor[0]]
        d.text((left, py * U), plain, font=f, fill=colour, anchor='ls')
        for m in HIGH.finditer(words):
            d.text((left + f.getlength(HIGH.sub('', words[:m.start()])), (py - size * .23) * U), m[0], font=f, fill=colour, anchor='ls')

    def tile(x0, y0, x1, y1):
        box(x0, y0, x1, y1, 16, fill=CARD, outline=EDGE, width=round(1.5 * U))

    t = runs.total(recs)
    n, hours = t.d['count'], t.d['active'] / 3600
    ink = GREEN if t.net >= 0 else RED
    # what and when
    text(44, 72, {'hour': 'สรุปชั่วโมงล่าสุด', 'day': 'สรุปวันนี้', 'week': 'สรุป 7 วัน', 'farm': 'สรุปฟาร์มนี้'}[span], 32, TEXT)
    day, hour = (lambda s: time.strftime('%d/%m/%Y', time.localtime(s))), (lambda s: time.strftime('%H:%M', time.localtime(s)))
    first = recs[0].d['start'] if recs else now
    last = max((r.d['start'] + r.d['active'] for r in recs), default=now)
    when = f'{day(now - 6 * 86400)} - {day(now)}' if span == 'week' else f'{day(first)}   {hour(first)} - {hour(min(last, now))}'
    many = {}
    for r in recs:
        if r.d['farm'] != farm.AUTO.key:
            many[x.title(r.d)] = many.get(x.title(r.d), 0) + r.d['count']
    what = max(many, key=many.get) if many else ''
    if many.get(what, 0) * 2 <= n:      # no farm that most of it was
        what = ''
    text(44, 102, when + (f'   ·   {what}' if what else ''), 17, DIM, bold=False, room=760)
    o = logo.ring(round(46 * U))
    name = font(24).getlength('Overlay POE2') / U
    im.paste(o, (round((W - 44 - name - 58) * U), round(42 * U)), o)
    text(W - 44, 66, 'Overlay POE2', 24, TEXT, 'rs')
    text(W - 44, 88, logo.BY, 14, DIM, 'rs', False)
    # the profit
    tile(44, 128, 700, 300)
    text(72, 168, 'กำไร' if t.net >= 0 else 'ขาดทุน', 18, DIM)
    text(72, 242, x.signed(t.net), 68, ink, room=600)
    text(72, 280, f'ได้ {x.money(t.gain)}   ·   ต้นทุน {x.money(t.cost)}' + ('+' if t.missing else ''), 17, DIM, bold=False, room=600)
    cells = (('แมพ', str(n), TEXT), ('กำไร/ชม.', x.signed(t.net / hours) if hours > 1 / 12 else '–', ink), ('กำไร/แมพ', x.signed(t.net / max(1, n)), ink), ('เวลา/แมพ', clock(t.d['time'] / max(1, n)), TEXT))
    for i, (head, big, colour) in enumerate(cells):
        x0 = 44 + i * 167
        tile(x0, 316, x0 + 155, 406)
        text(x0 + 18, 346, head, 15, DIM, bold=False)
        text(x0 + 18, 385, big, 27, colour, room=122)
    # the bars
    tile(44, 422, 700, 634)
    its = [(label, runs.total(rs).net if rs else None) for label, rs in groups(recs, span, now)]
    nets = [v for _, v in its if v is not None]
    top, low = max([0, *nets]), min([0, *nets])
    unit, step = 122 / ((top - low) or 1), 616 / max(1, len(its))
    zero = 460 + top * unit if top > low else 582
    d.line((64 * U, zero * U, 680 * U, zero * U), fill=EDGE, width=round(1.5 * U))
    for i, (label, v) in enumerate(its):
        m, half = 64 + step * (i + .5), min(step * .32, 30)
        if step > 40 or i % 2 == 0:
            text(m, 622, label, 12, DIM, 'ms', False)
        if v is None:
            continue
        y = min(zero - v * unit, zero - 3) if v >= 0 else max(zero - v * unit, zero + 3)
        box(m - half, min(y, zero), m + half, max(y, zero), min(6, half, abs(y - zero) / 2), fill=GREEN if v >= 0 else RED)
        if step > 58:
            text(m, y - 7 if v >= 0 else y + 16, x.signed(v), 12, GREEN if v >= 0 else RED, 'ms')
    # the best loot
    tile(716, 128, W - 44, 634)
    text(742, 168, 'ของเด่นที่ได้', 18, DIM)
    best = sorted(((k, e) for k, e in gains(recs).items() if e[1] > 0), key=lambda i: -i[1][1])[:6]
    for i, (k, (count, value, *_)) in enumerate(best):
        y = 188 + i * 73
        box(740, y, 798, y + 58, 10, fill=SOFT)
        path, one = x.page.path(k)
        art = x.page.art
        if path and art:
            art.get(path, 28, 28, CARD, one)        # asks for it when it is not there
            picture = art.files.get(path)
            if picture:
                k2 = 48 * U / max(picture.size)
                small = picture.resize([max(1, round(s * k2)) for s in picture.size], Image.LANCZOS)
                im.paste(small, (round(769 * U - small.width / 2), round((y + 29) * U - small.height / 2)), small)
            wait = wait or path not in art.files
        text(814, y + 26, x.name(k), 18, TEXT, room=316)
        text(814, y + 50, x.money(value), 18, GOLD)
        text(W - 70, y + 50, f'×{count:g}', 16, DIM, 'rs', False)
    if not best:
        text(742, 212, 'ยังไม่มี', 18, DIM, bold=False)
    return im.resize((round(W * U / 2), round(H * U / 2)), Image.LANCZOS), wait


def to_clipboard(im, window):
    """Puts the picture there for other programs. True when it worked"""
    try:
        u, k = ctypes.WinDLL('user32'), ctypes.WinDLL('kernel32')       # own ones, so that the types here change nothing elsewhere
        P, N = ctypes.c_void_p, ctypes.c_size_t
        k.GlobalAlloc.argtypes, k.GlobalAlloc.restype = (ctypes.c_uint, N), P
        k.GlobalLock.argtypes, k.GlobalLock.restype = (P,), P
        k.GlobalUnlock.argtypes = k.GlobalFree.argtypes = (P,)
        u.OpenClipboard.argtypes = (P,)
        u.SetClipboardData.argtypes, u.SetClipboardData.restype = (ctypes.c_uint, P), P
        u.RegisterClipboardFormatW.argtypes = (ctypes.c_wchar_p,)
        bmp, png = io.BytesIO(), io.BytesIO()
        im.save(bmp, 'BMP')
        im.save(png, 'PNG')
        for _ in range(10):
            if u.OpenClipboard(window):
                break
            time.sleep(.02)     # another program has it
        else:
            return False
        fine = False
        try:
            u.EmptyClipboard()
            for kind, data in ((u.RegisterClipboardFormatW('PNG'), png.getvalue()), (8, bmp.getvalue()[14:])):       # 8: CF_DIB, a BMP without the head of the file
                h = k.GlobalAlloc(2, len(data))
                at = h and k.GlobalLock(h)
                if not at:
                    continue
                ctypes.memmove(at, data, len(data))
                k.GlobalUnlock(h)
                if u.SetClipboardData(kind, h):
                    fine = True
                else:
                    k.GlobalFree(h)
        finally:
            u.CloseClipboard()
        return fine
    except (AttributeError, OSError) as e:
        print('no picture in the clipboard:', e)
        return False


class Share(tk.Frame):
    """The sheet over the window with the picture, the time it is about, and the buttons to take it along"""

    def __init__(self, root, rounds, gains):
        self.rounds, self.gains, self.shade, self.tries = rounds, gains, theme.shade(root), 0
        super().__init__(root, bg=CARD, padx=24, pady=18, highlightthickness=1, highlightbackground=EDGE, highlightcolor=EDGE)
        self.wide = max(480, min(960, root.winfo_width() - 110, round((root.winfo_height() - 230) * W / H)))
        top = tk.Frame(self, bg=CARD)
        top.pack(fill='x')
        tk.Label(top, text='การ์ดอวดเพื่อน', bg=CARD, fg=TEXT, font=(FONT, 17, 'bold')).pack(side='left')
        theme.Button(top, text='✕', command=self.close, size=12, pady=4, padx=11, bg=SOFT, fg=TEXT).pack(side='right')
        self.row = tk.Frame(self, bg=CARD)
        self.row.pack(fill='x', pady=(12, 10))
        self.view = tk.Label(self, bg=CARD, bd=0)
        self.view.pack()
        r = tk.Frame(self, bg=CARD)
        r.pack(fill='x', pady=(14, 0))
        self.said = tk.Label(r, bg=CARD, font=(FONT, 12, 'bold'), anchor='w')
        self.said.pack(side='left')
        theme.Button(r, text='คัดลอกรูป', command=self.copy, size=14, pady=8, padx=34).pack(side='right')
        theme.Button(r, text='บันทึกเป็นไฟล์', command=self.file, size=13, pady=8, padx=18, bg=SOFT, fg=TEXT, bold=False).pack(side='right', padx=8)
        theme.round_off(self, 16, BG)
        self.spans = [s for s in SPANS if s != 'farm' or rounds.store.now]
        self.pick(next((s for s in ('day', 'week') if chosen(rounds.store, s)), 'day'))
        self.shade.bind('<Button-1>', lambda _: self.close())
        self.bind('<Escape>', lambda _: self.close())
        self.place(relx=.5, rely=.49, anchor='center')
        self.lift()
        self.focus_force()

    def pick(self, span):
        self.span, self.tries = span, 0
        for w in self.row.winfo_children():
            w.destroy()
        for s in self.spans:
            on = s == span
            theme.Button(self.row, text=SPANS[s], command=lambda s=s: self.pick(s), size=13, pady=5, padx=16, bg=theme.ON if on else SOFT, fg='#ffffff' if on else DIM).pack(side='left', padx=(0, 6))
        self.make()

    def make(self):
        recs = chosen(self.rounds.store, self.span)
        self.made, wait = draw(self.rounds, recs, self.span, self.gains)
        self.photo = ImageTk.PhotoImage(self.made.resize((self.wide, round(self.wide * H / W)), Image.LANCZOS))
        self.view.configure(image=self.photo)
        self.said.configure(text='' if recs else 'ยังไม่มีแมพในช่วงนี้', fg=GOLD)
        if wait and self.tries < 8:     # pictures of items that are still being loaded
            self.tries += 1
            self.after(700, lambda span=self.span: self.span == span and self.make())

    def copy(self):
        ok = to_clipboard(self.made, self.winfo_id())
        self.said.configure(text='✓ คัดลอกแล้ว กด Ctrl+V ใน Discord ได้เลย' if ok else 'คัดลอกไม่ได้ ลองบันทึกเป็นไฟล์แทน', fg=GREEN if ok else RED)

    def file(self):
        name = filedialog.asksaveasfilename(parent=self, defaultextension='.png', initialfile=time.strftime('poe2-farm-%Y-%m-%d.png'), filetypes=[('PNG', '*.png')])
        if not name:
            return
        try:
            self.made.save(name)
            self.said.configure(text='✓ บันทึกแล้ว', fg=GREEN)
        except (OSError, ValueError) as e:
            self.said.configure(text=f'บันทึกไม่ได้: {e}', fg=RED)

    def close(self):
        self.shade.destroy()
        self.destroy()
