"""The game's own summary of a death: finds its window on the screen, reads the numbers and keeps them with a picture. No window code here.

death.png holds the column with the five damage icons and death-digits.png the digits 0 to 9, from a 1440 px high grab. 6 and 7 were not on that grab:
they are made after the others, so a sum that does not match the total marks a reading as doubtful.
"""
import json
import pathlib
import time

import cv2
import numpy as np

import match as M
import prices

HERE = pathlib.Path(__file__).parent
TYPES = ('phys', 'fire', 'cold', 'lightning', 'chaos')
NAMES = {'phys': 'กายภาพ', 'fire': 'ไฟ', 'cold': 'เย็น', 'lightning': 'สายฟ้า', 'chaos': 'เคออส'}
ROW = 81                # px at 1440 from one kind of damage to the next
AT = 70, 172            # of the icon column in the picture that is kept
SIZE = 954, 580         # of that picture
QUARTER, FULL = .68, .8     # fit of the icons in a small picture of the screen, and in the full one
H, W = 32, 32           # box of a digit in death-digits.png
CLEAR = .72             # least fit of a digit


def glyphs(img):
    """[(x, y, w, h, pixels)] of the white signs in a line, from the left; px at 1440 height"""
    k = 3
    c = cv2.resize(img.min(2), None, fx=k, fy=k, interpolation=cv2.INTER_CUBIC)
    n, label, box, _ = cv2.connectedComponentsWithStats((c > 130).astype(np.uint8), connectivity=8)
    out = []
    for i in range(1, n):
        x, y, w, h = box[i][:4]
        if h >= 6:
            out.append((x / k, y / k, w / k, h / k, np.where(label[y:y + h, x:x + w] == i, c[y:y + h, x:x + w], 0).astype(np.float32)))
    return sorted(out, key=lambda g: g[0])


def canvas(px):
    """A sign at the height of its box, in the middle."""
    w = min(W, max(1, round(px.shape[1] * H / px.shape[0])))
    out = np.zeros((H, W), np.float32)
    out[:, (W - w) // 2:(W - w) // 2 + w] = cv2.resize(px, (w, H), interpolation=cv2.INTER_AREA)
    return out


def norm(a):
    a = cv2.GaussianBlur(a, (0, 0), 1.2)
    a = a - a.mean()
    return a.ravel() / (np.linalg.norm(a) + 1e-6)


class Reader:
    def __init__(self):
        self.column = M.imread(HERE / 'death.png', 0)
        sheet = M.imread(HERE / 'death-digits.png', 0).astype(np.float32)
        self.known = np.stack([norm(sheet[:, d * W:(d + 1) * W]) for d in range(10)])
        self.small = cv2.resize(self.column, None, fx=.25, fy=.25, interpolation=cv2.INTER_AREA)

    def number(self, img):
        """The first number in a line, or None. A word follows it after a gap."""
        text, end = '', None
        for x, y, w, h, px in glyphs(img):
            if end is not None and x - end > 6.2:
                break
            if h < 11:
                if text and h < 5 and y > 8:
                    text, end = text + '.', x + w
                    continue
                if not text:
                    continue
                break
            s = self.known @ norm(canvas(px))
            d = int(np.argmax(s))
            if s[d] < CLEAR:
                return None
            text, end = text + str(d), x + w
        try:
            return float(text) if '.' in text else int(text)
        except ValueError:
            return None

    def find(self, frame):
        """(x, y) of the icon column in an RGB grab of the game, None when the summary is not open; the scale is by its height"""
        h, w = frame.shape[:2]
        k = h / 1440
        left = max(0, round(w / 2 - h * .8))        # the window opens around the middle
        part = cv2.cvtColor(frame[:, left:w - left], cv2.COLOR_RGB2GRAY)
        small = cv2.resize(part, None, fx=.25 / k, fy=.25 / k, interpolation=cv2.INTER_AREA)
        if small.shape[0] <= self.small.shape[0] or small.shape[1] <= self.small.shape[1]:
            return None
        _, best, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(small, self.small, cv2.TM_CCOEFF_NORMED))
        if best < QUARTER:
            return None
        # to the pixel, in full size
        x0, y0 = max(0, x * 4 - 8), max(0, y * 4 - 8)
        ch, cw = self.column.shape
        near = part[round(y0 * k):round((y0 + ch + 20) * k), round(x0 * k):round((x0 + cw + 20) * k)]
        if k != 1:
            near = cv2.resize(near, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA if k > 1 else cv2.INTER_CUBIC)
        if near.shape[0] < ch or near.shape[1] < cw:
            return None
        _, best, _, (x, y) = cv2.minMaxLoc(cv2.matchTemplate(near, self.column, cv2.TM_CCOEFF_NORMED))
        return (left + (x0 + x) * k, (y0 + y) * k) if best >= FULL else None

    def look(self, frame):
        """(what the summary says, its picture in BGR) or None. {total, sec, hits, took: {kind: damage}, cut: {kind: part that was held off}, ok: the sum is right}"""
        at = self.find(frame)
        if not at:
            return None
        k = frame.shape[0] / 1440
        x, y = round(at[0] - AT[0] * k), round(at[1] - AT[1] * k)
        img = frame[max(0, y):round(y + SIZE[1] * k), max(0, x):round(x + SIZE[0] * k)]
        img = cv2.cvtColor(img, cv2.COLOR_RGB2BGR)
        if x < 0 or y < 0:
            img = cv2.copyMakeBorder(img, max(0, -y), 0, max(0, -x), 0, cv2.BORDER_CONSTANT)
        if k != 1:
            img = cv2.resize(img, None, fx=1 / k, fy=1 / k, interpolation=cv2.INTER_AREA if k > 1 else cv2.INTER_CUBIC)
        return self.read(img), img

    def read(self, img):
        took, cut = {}, {}
        for i, t in enumerate(TYPES):
            y = 176 + i * ROW
            took[t] = self.number(img[y:y + 24, 136:286])
            part = self.bar(img[y + 35:y + 46, 133:468])
            if took[t] and part is not None:
                cut[t] = part
        total, sec = self.head(img[78:104, 200:760])
        known = [v for v in took.values() if v is not None]
        ok = len(known) == 5 and total is not None and abs(sum(known) - total) <= 5
        return {'total': total, 'sec': sec, 'hits': self.number(img[196:222, 660:740]), 'took': {t: v for t, v in took.items() if v}, 'cut': cut, 'ok': ok}

    def head(self, img):
        """The two numbers in the line at the top: they are whiter than its words."""
        c = img.min(2)
        lit = np.flatnonzero((c > 165).sum(0) > 0)
        groups = np.split(lit, np.flatnonzero(np.diff(lit) > 12) + 1) if lit.size else []
        got = [self.number(img[:, max(0, g[0] - 3):g[-1] + 5]) for g in groups]
        got = [n for n in got if n is not None]
        return (int(got[0]), float(got[1])) if len(got) == 2 else (int(got[0]) if got else None, None)

    @staticmethod
    def bar(img):
        """The part of the damage that was held off: the bar is bright for what was taken, and hatched for the rest. None when it is too short to tell."""
        line = img.max(2).mean(0)
        full = line[2:6].mean()
        if full < 40:
            return None
        end = next((i for i in range(4, len(line) - 6) if line[i:i + 7].mean() < 24), len(line))
        solid = next((i for i in range(4, end) if line[i:i + 5].mean() < .72 * full), end)
        return round(1 - solid / end, 2) if end >= 40 else None


class Store:
    """Deaths, newest first."""

    def __init__(self):
        self.file, self.folder = prices.DIR / 'deaths.json', prices.DIR / 'deaths'
        try:
            self.all = json.loads(self.file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.all = []

    def add(self, got, img, **more):
        """A new death, or None when it is the one that was open before."""
        old = self.all[0] if self.all else None
        if old and time.time() - old['time'] < 1800 and (old['total'], old['sec'], old['took']) == (got['total'], got['sec'], got['took']):
            return None
        d = {'time': time.time(), 'note': '', **got, **more}
        d['picture'] = time.strftime('%Y%m%d-%H%M%S', time.localtime(d['time'])) + '.jpg'
        self.picture(d['picture'], img)
        self.all.insert(0, d)
        self.save()
        return d

    def picture(self, name, img):
        try:
            self.folder.mkdir(parents=True, exist_ok=True)
            (self.folder / name).write_bytes(cv2.imencode('.jpg', img, [cv2.IMWRITE_JPEG_QUALITY, 88])[1].tobytes())     # imwrite cannot write to a path with Thai letters
        except OSError as e:
            print('picture of a death not saved:', e)

    def drop(self, d):
        self.all.remove(d)
        for key in ('picture', 'killer'):
            if d.get(key):
                (self.folder / d[key]).unlink(missing_ok=True)
        self.save()

    def save(self):
        try:
            prices.save(self.file, json.dumps(self.all, ensure_ascii=False).encode())
        except OSError as e:
            print('deaths not saved:', e)


class Watch:
    """Looks for the summary now and then, and at every look while it is open."""
    EVERY = 3
    SAME = 20       # s that it may be gone and still be the same death

    def __init__(self, store, about=lambda: {}, on_new=lambda d: None):
        """about: gives where the player is and the build; on_new: called with a new death, and again when more of it was read"""
        self.reader, self.store, self.about, self.on_new = Reader(), store, about, on_new
        self.count, self.open, self.last, self.gone = 0, False, None, 0       # last: reading of the look before; gone: when it was closed
        self.death, self.first, self.most = None, None, 0       # the death that is shown and its picture; how much a later look differed

    def see(self, frame):
        self.count += 1
        if not self.open and self.count % self.EVERY:
            return
        got = self.reader.look(frame)
        if not got:
            if self.open:
                self.open, self.last, self.gone = False, None, time.monotonic()
            return
        now, img = got
        if not self.open:
            self.open = True
            if time.monotonic() - self.gone > self.SAME:
                self.death = None
        if now != self.last:        # it slides in, or something covers it: the same twice
            self.last = now
            return
        if not now['took']:
            return
        d = self.death
        if d and (not now['ok'] or all(now[k] == d[k] for k in ('total', 'took'))):
            self.hover(img)
        elif d and not d['ok']:     # the numbers were covered at first
            d.update(now)
            self.store.save()
            self.on_new(d)
        else:
            d = self.store.add(now, img, **self.about())
            if d:
                self.on_new(d)
            self.death, self.first, self.most = d or self.store.all[0], img, 0

    def hover(self, img):
        """Pointing at the ring shows who it was: keeps the look that differs most from the first."""
        d, first = self.death, self.first
        if first is None:
            return
        change = float((cv2.absdiff(img[155:310, 495:930], first[155:310, 495:930]).max(2) > 60).mean())
        if change > .04 and change > self.most * 1.1:
            self.most = change
            if d in self.store.all:
                d['killer'] = d['picture'].replace('.jpg', '-2.jpg')
                self.store.picture(d['killer'], img)
                self.store.save()


# ---- what to make of it

def main(d):
    """The kind of damage that did the most."""
    return max(d['took'], key=d['took'].get) if d['took'] else None


def advice(d):
    """[(text, True when it is a weak spot)] about one death, from its numbers and the build of that time"""
    out, b, t = [], d.get('stats') or {}, main(d)
    if not t:
        return out
    total = d['total'] or sum(d['took'].values())
    share, pool, cut = d['took'][t] / max(1, sum(d['took'].values())), b.get('life', 0) + b.get('es', 0), d['cut'].get(t)
    if d['sec'] is not None:
        fast = d['sec'] <= 1.5
        text = f'โดน {total:,} ใน {d["sec"]:g} วินาที'
        if pool:
            text += f' คิดเป็น {total / pool:.1f} เท่าของ Life + ES ใน build ({pool:,.0f})'
        out.append((text + (' · เร็วเกินกว่าจะกดขวดทัน ต้องเพิ่มความทนหรือเลี่ยงดาเมจ' if fast else ' · ยังพอมีเวลา ลองเพิ่มฟื้นฟูหรือถอยให้เร็วขึ้น'), fast))
    if d['hits'] and d['hits'] >= 5:
        out.append((f'โดน {d["hits"]} ครั้ง เป็นการโดนรัว ไม่ใช่ฮิตเดียวตาย: block, evasion หรือการไม่ยืนกลางวงช่วยได้', False))
    elif d['hits'] and d['hits'] <= 2:
        out.append((f'โดนแค่ {d["hits"]} ครั้ง เป็นฮิตหนัก: ดูค่า "รับหนักสุด" ของ {NAMES[t]} ใน build', True))
    if t in b:
        res = b[t]
        if res < 75:
            out.append((f'ต้าน{NAMES[t]}ใน build มี {res:g}% เติมให้ถึง 75% ก่อนเรื่องอื่น', True))
        else:
            out.append((f'ต้าน{NAMES[t]} {res:g}% เต็มปกติแล้ว ขั้นต่อไปคือเพิ่มเพดานต้าน{NAMES[t]} หรือเพิ่ม Life + ES', False))
        if cut is not None and cut < res / 100 - .1:
            out.append((f'กันได้จริงราว {cut:.0%} น้อยกว่าค่าต้านใน build อาจโดนลดต้านหรือเจาะต้าน ดูดีบัฟในรูป', True))
    elif t == 'phys':
        out.append((f'กันกายภาพได้ราว {cut:.0%}: เพิ่ม armour, block หรือหลบ' if cut is not None else 'กายภาพ: เพิ่ม armour, block หรือหลบ', bool(cut is not None and cut < .4)))
    if share < .6 and len(d['took']) > 1:
        out.append(('ดาเมจมาหลายชนิดปนกัน เพิ่ม Life + ES ช่วยได้กว้างกว่าต้านชนิดเดียว', False))
    return out


def sums(all):
    """({kind: damage}, {kind: deaths where it did the most}) of several deaths"""
    took, worst = dict.fromkeys(TYPES, 0), dict.fromkeys(TYPES, 0)
    for d in all:
        for t, v in d['took'].items():
            took[t] += v
        if main(d):
            worst[main(d)] += 1
    return took, worst
