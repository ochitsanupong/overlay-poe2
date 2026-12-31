"""The keys that work while the game is in front. The player can change them: small keyboards have no F keys. Only looks whether a key is down; sends nothing."""

ACTIONS = {'scan': 'อ่านราคาบนจอ 1 ครั้ง', 'bag': 'ปุ่มเปิดกระเป๋าในเกม (อ่านให้ 1 ครั้ง)', 'on': 'เปิด / ปิดโปรแกรมอ่านจอ', 'quiet': 'ซ่อน / แสดงราคาในเกม', 'craft': 'ส่งไอเทมที่ก๊อปไปหน้าคราฟต์', 'web': 'เช็คราคาไอเทมที่ก๊อป ในเว็บเทรด', 'play': 'เปิด / ปิดโหมดเล่น', 'pip': 'เปิด / ปิดจอเล็ก (PiP)', 'tablets': 'ลิสต์ราคา Tablet ที่ขายได้ล่าสุด'}
USUAL = {'scan': 'Y', 'bag': 'I', 'on': 'F6', 'quiet': 'Shift+F6', 'craft': 'F7', 'web': 'F8', 'play': '', 'pip': '', 'tablets': 'F9'}
MODS = {'Ctrl': 0x11, 'Alt': 0x12, 'Shift': 0x10}
# codes of the keys: Windows gives the same ones whatever language is typed
ALONE = {**{f'F{i}': 0x6F + i for i in range(1, 25)}, 'เมาส์ข้าง 1': 0x05, 'เมาส์ข้าง 2': 0x06, 'Insert': 0x2D, 'Home': 0x24, 'End': 0x23, 'PageUp': 0x21, 'PageDown': 0x22, 'Pause': 0x13, 'ScrollLock': 0x91}
WITH = {**{str(i): 0x30 + i for i in range(10)}, **{chr(c): c for c in range(0x41, 0x5B)}, '`': 0xC0, '-': 0xBD, '=': 0xBB, '[': 0xDB, ']': 0xDD, '\\': 0xDC, ';': 0xBA, "'": 0xDE, ',': 0xBC, '.': 0xBE, '/': 0xBF,
        'Space': 0x20, 'Tab': 0x09, 'Left': 0x25, 'Up': 0x26, 'Right': 0x27, 'Down': 0x28, 'Delete': 0x2E, **{f'Num{i}': 0x60 + i for i in range(10)}}      # only with Ctrl or Alt: they are typed in chat, or do something in the game
CODES = {**ALONE, **WITH}
TAKEN = {'Alt+Tab': 'Windows ใช้สลับหน้าต่าง', 'Ctrl+C': 'ใช้คัดลอก', 'Ctrl+V': 'ใช้วาง', 'Ctrl+Alt+C': 'เกมใช้คัดลอกไอเทม', 'Alt+F4': 'ใช้ปิดเกม', 'Ctrl+Alt+Delete': 'Windows ใช้อยู่'}
ESCAPE, BACK = 0x1B, 0x08


def parse(text):
    """'Ctrl+1' -> (frozenset of modifier codes, code), None for no key or a wrong one"""
    *mods, name = (text or '').split('+') if text != '+' else ['']
    if name not in CODES or any(m not in MODS for m in mods):
        return None
    return frozenset(MODS[m] for m in mods), CODES[name]


class Keys:
    def __init__(self, saved=None):
        """saved: {action: text} that the player chose"""
        saved = saved if isinstance(saved, dict) else {}
        self.text = {a: saved[a] if isinstance(saved.get(a), str) and (not saved[a] or parse(saved[a])) else USUAL[a] for a in ACTIONS}
        for a in ACTIONS:       # a key that came with a new version does not take one that the player gave to something else
            if a not in saved and self.text[a] in saved.values():
                self.text[a] = ''
        self.held = set(ACTIONS)        # what is down already does not count
        self.paused = False             # while a new key is chosen

    def pressed(self, down):
        """Actions whose key went down since the last call. down(code) -> bool"""
        mods = frozenset(c for c in MODS.values() if down(c))
        out = []
        for a, text in self.text.items():
            k = parse(text)
            now = bool(k) and mods == k[0] and down(k[1])
            if now and a not in self.held and not self.paused:
                out.append(a)
            self.held.add(a) if now else self.held.discard(a)
        return out

    def problem(self, action, text):
        """Why a key cannot be used for this, or None"""
        name = text.split('+')[-1]
        if text in TAKEN:
            return f'{text} ใช้ไม่ได้: {TAKEN[text]}'
        if action not in ('bag', 'scan') and name in WITH and not ({'Ctrl', 'Alt'} & set(text.split('+')[:-1])):
            return f'{text} ใช้เดี่ยวๆ ไม่ได้ จะชนตอนพิมพ์หรือกดสกิล ให้กดคู่กับ Ctrl หรือ Alt'
        other = next((a for a, t in self.text.items() if t == text and a != action), None)
        return f'{text} ใช้กับ "{ACTIONS[other]}" อยู่แล้ว' if other else None

    def label(self, action):
        """' (F6)' for a button, '' without a key"""
        return f' ({self.text[action]})' if self.text[action] else ''


def caught(down):
    """The combination that is held now, as text; None while there is only a modifier or nothing"""
    name = next((n for n, c in CODES.items() if down(c)), None)
    return name and '+'.join([m for m, c in MODS.items() if down(c)] + [name])
