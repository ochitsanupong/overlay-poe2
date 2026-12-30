"""The sheet to choose a look from, with a picture of each."""
import pathlib
import tkinter as tk
from tkinter import filedialog

from PIL import ImageTk

import looks
import scene
import theme
from runwin import cut, put
from theme import ACCENT, BG, CARD, DIM, EDGE, FONT, GOLD, SOFT, TEXT


class Picker(tk.Frame):
    def __init__(self, root, use, picture=None):
        """use: called with the key of the look that is wanted and the path of the player's own picture; picture: that path now, or None"""
        self.picture = self.before = picture or scene.picture(None)
        self.use, self.shade, self.picked = use, theme.shade(root), theme.LOOK
        super().__init__(root, bg=CARD, padx=24, pady=18, highlightthickness=1, highlightbackground=EDGE, highlightcolor=EDGE)
        top = tk.Frame(self, bg=CARD)
        top.pack(fill='x', pady=(0, 12))
        tk.Label(top, text='เลือกธีม', bg=CARD, fg=TEXT, font=(FONT, 17, 'bold')).pack(side='left')
        tk.Label(top, text='กดที่ภาพเพื่อเลือก · ส่วนที่ขึ้นทับเกมเป็นสีมืดทุกธีม', bg=CARD, fg=DIM, font=(FONT, 12)).pack(side='left', padx=12)
        theme.Button(top, text='✕', command=self.close, size=12, pady=4, padx=11, bg=SOFT, fg=TEXT).pack(side='right')
        across = 5 if root.winfo_width() > 1330 else 4
        high = root.winfo_height() - 210
        rows = -(-len(looks.NAMES) // across)
        wide = max(150, min(238, (root.winfo_width() - 110) // across - 12, round((high / rows - 40) / .56)))
        grid = tk.Frame(self, bg=CARD)
        grid.pack()
        self.tiles = {}
        for i, (name, look) in enumerate(looks.NAMES.items()):
            f = self.tiles[look] = tk.Frame(grid, bg=CARD, cursor='hand2', highlightthickness=3, highlightbackground=CARD, highlightcolor=CARD)
            f.grid(row=i // across, column=i % across, padx=3, pady=3)
            f.picture = ImageTk.PhotoImage(looks.preview(look, wide, round(wide * .56)), master=self)
            tk.Label(f, image=f.picture, bg=CARD, bd=0).pack()
            f.name = tk.Label(f, text=cut(name, wide // 7), bg=CARD, fg=TEXT, font=(FONT, 11))
            f.name.pack(pady=(3, 1))
            for w in (f, *f.winfo_children()):
                w.bind('<Button-1>', lambda _, look=look: self.pick(look))
                w.bind('<Double-Button-1>', lambda _: self.done())
        foot = tk.Frame(self, bg=CARD)
        foot.pack(fill='x', pady=(12, 0))
        self.ok = theme.Button(foot, text='ใช้ธีมนี้', command=self.done, size=14, pady=8, padx=30)
        self.ok.pack(side='right')
        theme.Button(foot, text='ยกเลิก', command=self.close, size=13, pady=8, padx=18, bg=SOFT, fg=TEXT, bold=False).pack(side='right', padx=8)
        self.said = tk.Label(foot, bg=CARD, fg=DIM, font=(FONT, 12))
        self.said.pack(side='left')
        self.own = tk.Frame(foot, bg=CARD)      # for a look with a picture behind the pages
        theme.Button(self.own, text='ใช้รูปของตัวเองเป็นพื้นหลัง', command=self.choose, size=12, pady=6, padx=14, bg=SOFT, fg=TEXT, bold=False).pack(side='left')
        self.usual = theme.Button(self.own, text='กลับไปใช้ภาพเดิม', command=lambda: self.keep(scene.OURS), size=12, pady=6, padx=14, bg=SOFT, fg=TEXT, bold=False)
        theme.round_off(self, 16, BG)
        self.pick(self.picked)
        self.shade.bind('<Button-1>', lambda _: self.close())
        self.bind('<Escape>', lambda _: self.close())
        self.bind('<Return>', lambda _: self.done())
        self.place(relx=.5, rely=.49, anchor='center')
        self.lift()
        self.focus_force()

    def pick(self, look):
        self.picked = look
        for k, f in self.tiles.items():
            line = ACCENT if k == look else CARD
            f.configure(highlightbackground=line, highlightcolor=line)
            f.name.configure(fg=GOLD if k == look else TEXT, font=(FONT, 11, 'bold' if k == look else 'normal'))
        same = look == theme.LOOK and self.picture == self.before
        put(self.said, 'กำลังใช้ธีมนี้อยู่' if same else 'โปรแกรมจะปิดแล้วเปิดใหม่เองเพื่อเปลี่ยนสี' if look not in looks.SCENES or not scene.picture(self.picture) else f'พื้นหลัง: {cut(pathlib.Path(self.picture).name, 34)}', DIM)
        if look in looks.SCENES:
            self.own.pack(side='left', padx=(16, 0))
            self.usual.pack(side='left', padx=6) if scene.picture(self.picture) else self.usual.pack_forget()
        else:
            self.own.pack_forget()

    def choose(self):
        name = filedialog.askopenfilename(parent=self, filetypes=[('รูปภาพ', '*.jpg *.jpeg *.png *.webp *.bmp')])
        if name:
            self.keep(name)

    def keep(self, name):
        self.picture = name
        self.pick(self.picked)

    def done(self):
        look = self.picked
        self.close()
        if look != theme.LOOK or self.picture != self.before:
            self.use(look, self.picture)

    def close(self):
        self.shade.destroy()
        self.destroy()
