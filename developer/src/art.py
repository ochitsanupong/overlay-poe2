"""Pictures of items for the crafting window: downloaded when first needed, then kept in the cache folder."""
import queue
import threading
import tkinter as tk
from urllib.parse import quote

import cv2
from PIL import Image, ImageTk

import match
import prices
import theme

URL = 'https://raw.githubusercontent.com/repoe-fork/poe2/master/data/'


class Art:
    def __init__(self, root, arrived):
        """arrived: called in the window's thread after new pictures came"""
        self.root, self.arrived = root, arrived
        self.files, self.shown, self.asked = {}, {}, set()      # {path: Pillow picture or None}, {(path, w, h): PhotoImage}
        self.todo, self.done = queue.Queue(), queue.Queue()
        for _ in range(3):
            threading.Thread(target=self.work, daemon=True).start()
        self.poll()

    def work(self):
        while True:
            path = self.todo.get()
            picture = None
            try:
                url = path if path.startswith('https://') else URL + quote(path)       # uniques come with their own address
                prices.icon_file(url).parent.mkdir(parents=True, exist_ok=True)
                prices.fetch_icon(url)
                a = match.imread(prices.icon_file(url), cv2.IMREAD_UNCHANGED)
                if a is not None and a.ndim == 3:
                    picture = Image.fromarray(cv2.cvtColor(a, cv2.COLOR_BGRA2RGBA if a.shape[2] == 4 else cv2.COLOR_BGR2RGB)).convert('RGBA')
            except Exception as e:      # no picture is no reason to stop
                print('picture failed:', path, e)
            self.done.put((path, picture))

    def poll(self):
        new = False
        while not self.done.empty():
            path, picture = self.done.get()
            self.files[path] = picture
            new = new or picture is not None
        try:
            if new:
                self.arrived()
            self.root.after(150, self.poll)
        except tk.TclError:     # the program is closing
            pass

    def get(self, path, w, h, back, unique=False):
        """PhotoImage that fits in w x h on the colour back, or None while it is on its way or when there is none. unique: with the sign of one"""
        if not path:
            return None
        if path not in self.asked:
            self.asked.add(path)
            self.todo.put(path)
        picture, key = self.files.get(path), (path, w, h, back, unique)
        if picture is None:
            return None
        if key not in self.shown:
            k = min(w / picture.width, h / picture.height)
            small = picture.resize((max(1, round(picture.width * k)), max(1, round(picture.height * k))), Image.LANCZOS)
            whole = Image.new('RGBA', (w, h), back)
            whole.alpha_composite(small, ((w - small.width) // 2, (h - small.height) // 2))
            if unique:
                n = max(12, round(min(w, h) * .42))
                whole.alpha_composite(theme.red_u(n), (0, h - n))
            self.shown[key] = ImageTk.PhotoImage(whole.convert('RGB'))
        return self.shown[key]
