"""Crafting help: reads an item copied in the game with Ctrl+Alt+C (Thai or English client), knows which modifiers it can have,
and writes down the steps to the wanted ones. No window here, see craftwin.py. Data: craft.json, made by tools/craft.py.

The game files do not hold the weights of modifiers, so nothing here claims a chance for a random modifier.
"""
import copy
import json
import pathlib
import re

import lang

SRC = pathlib.Path(__file__).parent
NUMBER = re.compile(r'[+-]?\(?-?\d+(?:\.\d+)?(?:-(-?\d+(?:\.\d+)?)\))?(?:\([^)]*\))?')
RARITY = {'Normal': 'normal', 'Magic': 'magic', 'Rare': 'rare', 'Unique': 'unique', 'ธรรมดา': 'normal', 'ปกติ': 'normal', 'เมจิก': 'magic', 'แรร์': 'rare', 'ยูนิค': 'unique'}
WEAPONS = {'One Hand Sword', 'Two Hand Sword', 'One Hand Axe', 'Two Hand Axe', 'One Hand Mace', 'Two Hand Mace', 'Spear', 'Flail', 'Dagger', 'Claw', 'Bow',
           'Crossbow', 'Warstaff', 'Talisman', 'Wand', 'Staff', 'Sceptre', 'TrapTool', 'Quiver'}
JEWELLERY = {'Amulet', 'Ring'}
SIDE = {1: 'พรีฟิกซ์', 0: 'ซัฟฟิกซ์'}
LEFT = {1: 'Sinistral', 0: 'Dextral'}       # omens: Sinistral for prefixes, Dextral for suffixes
FLOOR = {'': 0, 'Greater ': 35, 'Perfect ': 50}     # lowest modifier level of better Exalted Orbs
LORDS = {'ulaman_mod': 'Omen of the Sovereign', 'amanamu_mod': 'Omen of the Liege', 'kurgal_mod': 'Omen of the Blackblooded'}


class Problem(ValueError):
    """Why the text cannot be used, in Thai."""


def shape(text):
    """The text without its numbers and spaces: the same for every tier, and for the text of an item."""
    text = re.sub(r'\s+—\s+[^\n]*$', '', text.strip(), flags=re.M)      # notes such as "cannot be scaled"
    text = re.sub(r'\((?:rune|fractured|desecrated|crafted|implicit|enchant|augmented)\)', '', text)
    return re.sub(r'\s+', '', NUMBER.sub('#', text))


def ranges(text):
    """[(low, high)] written in a text."""
    return [tuple(sorted((float(a), float(b)))) for a, b in re.findall(r'\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)', text)]


class Data:
    def __init__(self):
        d = json.loads((SRC / 'craft.json').read_text(encoding='utf-8'))
        self.version, self.bases, self.mods, self.essences, self.names, self.swap, self.art = (d[k] for k in ('version', 'bases', 'mods', 'essences', 'names', 'swap', 'art'))
        self.names = lang.names(self.names)
        self.shapes = {}
        for k, m in self.mods.items():
            m['id'], m['shape'] = k, shape(m['t'])
            m['g'] = m['g'] or [m['shape']]
            for text in (m['t'], m['e']):       # an item copied from either client is understood
                self.shapes.setdefault(shape(text), []).append((m, text))
            m['say'] = m['t' if lang.GAME == 'th' else 'e']

    def weight(self, m, tags):
        """The game goes by the first tag in the list of the modifier that the item has."""
        return next((w for t, w in m['s'] if t in tags), 0)

    def pool(self, item):
        """{key: Family} of what this item can have at its level, by essences too."""
        out, tags = {}, set(item.tags)
        gear = 'misc' if item.cls == 'Jewel' else 'item'
        by_essence = {i for m in self.essences.values() for c, i in m.items() if c == item.cls}
        for m in self.mods.values():
            random = m['d'] in (gear, 'desecrated') and self.weight(m, tags) and m['l'] <= item.level
            if m['d'] == 'desecrated' and item.level < m['l']:
                random = False
            if (random or m['id'] in by_essence) and not m['id'].startswith('EssenceDisplay'):
                f = out.setdefault((m['p'], m['shape'], m['g'][0]), Family(m))
                f.mods.append(m)
                if random:
                    f.random.append(m)
        for f in out.values():
            f.mods.sort(key=lambda m: -m['l'])
        return out


class Family:
    """All tiers of one modifier, best first."""

    def __init__(self, m):
        self.p, self.group, self.tags, self.mods, self.random = m['p'], m['g'][0], m['tags'], [], []

    @property
    def special(self):
        """Only from desecration."""
        return bool(self.random) and all(m['d'] == 'desecrated' for m in self.random)

    @property
    def text(self):
        return self.mods[0]['say'].replace('\n', ' / ')


class Mod:
    def __init__(self, text, p=None, m=None, tier=None, of=None, flags=()):
        self.text, self.p, self.m, self.tier, self.of, self.flags = text, p, m, tier, of, set(flags)

    @property
    def group(self):
        return self.m and self.m['g'][0]


class Item:
    cls = base = name = ''
    level, rarity, corrupted, mirrored, hidden = 0, '', False, False, False

    def __init__(self):
        self.mods, self.tags = [], []

    @property
    def cap(self):
        return {'normal': 0, 'magic': 1}.get(self.rarity, self.full)

    @property
    def full(self):
        return 2 if self.cls == 'Jewel' else 3


def parse(text, data):
    """Item of a copied text; raises Problem."""
    lines = [l.strip() for l in text.replace('\r', '').split('\n')]
    if not lines or not lines[0].startswith(('ชนิดไอเทม', 'Item Class:')):
        raise Problem('ข้อความในคลิปบอร์ดไม่ใช่ไอเทม ชี้ที่ไอเทมในเกมแล้วกด Ctrl+Alt+C ก่อน')
    it = Item()
    r = next((l.split(':', 1)[1].strip() for l in lines if l.startswith(('ความหายาก', 'Rarity:'))), '')
    it.rarity = RARITY.get(r, '')
    if not it.rarity:
        raise Problem(f'ของชนิดนี้คราฟต์ม็อดไม่ได้ (ความหายาก: {r or "ไม่ทราบ"})')
    blocks = [[l for l in b.split('\n') if l.strip()] for b in re.split(r'\n-{4,}\n?', '\n'.join(lines))]
    head = blocks[0][2:]
    it.name = head[0] if head else ''
    # a magic item has its modifiers around the name of the base; the longest base that fits is the right one
    found = [b for h in head for b in data.bases if b in h and re.search(r'(?<!\w)' + re.escape(b) + r'(?!\w)', h)]
    if not found:
        raise Problem('ไม่รู้จักเบสไอเทมนี้: ' + ' / '.join(head))
    it.base = max(found, key=len)
    it.cls, it.tags = data.bases[it.base]['class'], data.bases[it.base]['tags']
    m = re.search(r'(?:เลเวลไอเทม|Item Level):\s*(\d+)', text)
    it.level = int(m[1]) if m else 0
    if not it.level:
        raise Problem('ไม่พบเลเวลไอเทมในข้อความ')
    it.corrupted = any(re.match(r'^(มีมลทิน|พิสุทธิ์|Corrupted|Sanctified)', l) for b in blocks[1:] for l in b)
    it.mirrored = any(re.match(r'^(ถูกสะท้อน|Mirrored)', l) for b in blocks[1:] for l in b)
    headers = False
    for b in blocks[1:]:
        at = [i for i, l in enumerate(b) if l.startswith('{')]
        headers = headers or bool(at)
        for i, j in zip(at, at[1:] + [len(b)]):
            top, body = b[i], [l for l in b[i + 1:j] if not re.match(r'^\(.*\)$', l)]      # lines in brackets explain words
            if re.search('ม็อดแฝง|เอนแชนท์|ม็อดยูนิค|Implicit|Enchant|Unique', re.sub('"[^"]*"', '', top)) or not body:
                continue
            it.mods.append(match(top, '\n'.join(body), data, it))
    if it.rarity in ('magic', 'rare') and not headers:
        raise Problem('ข้อความนี้ไม่มีรายละเอียดม็อด ให้กด Ctrl+Alt+C แทน Ctrl+C')
    it.hidden = any('ยังไม่ถูกเปิดเผย' in m.text or 'Unrevealed' in m.text for m in it.mods)
    return it


def match(top, body, data, item):
    plain = re.sub('"[^"]*"', '', top)       # without the name of the modifier
    p = 1 if re.search('พรีฟิกซ์|Prefix', plain) else 0 if re.search('ซัฟฟิกซ์|Suffix', plain) else None
    both = plain + body
    flags = {f for f, words in (('fractured', 'แตกร้าว|racture'), ('desecrated', 'สามานย์|esecrat'), ('crafted', 'คราฟท์|rafted')) if re.search(words, both)}
    name = re.search(r'["“”]([^"“”]+)["“”]', top)
    text = re.sub(r'\s*\((?:fractured|desecrated|crafted)\)', '', body)
    tags = set(item.tags)
    fit = [(m, t) for m, t in data.shapes.get(shape(body), []) if p in (None, m['p'])]
    if not fit:
        return Mod(text, p, flags=flags)
    want = ranges(body)
    values = [float(v) for v in re.findall(r'(?<![\d(.-])-?\d+(?:\.\d+)?', re.sub(r'\([^)]*\)', '', body))]

    def score(x):
        m, t = x
        have = ranges(t)
        inside = len(values) >= len(have) > 0 and any(all(lo <= abs(v) <= hi or lo <= v <= hi for v, (lo, hi) in zip(values[i:], have)) for i in range(len(values) - len(have) + 1))
        fixed = not have and re.sub(r'\s', '', t) == re.sub(r'\s', '', text)      # no range: the number itself tells the tier
        return (fixed or bool(want) and want == have, bool(name) and m['n'].strip() == name[1].strip(), inside, data.weight(m, tags) > 0, -m['l'])
    m = max(fit, key=score)[0]
    if m['d'] == 'desecrated':
        flags.add('desecrated')
    same = sorted({x['l'] for x, _ in fit if x['d'] == m['d'] and x['g'] == m['g'] and data.weight(x, tags)} | {m['l']}, reverse=True)
    return Mod(text, m['p'], m, same.index(m['l']) + 1, len(same), flags)


class Step:
    def __init__(self, title, uses=(), text='', risk=0, chance=''):
        self.title, self.uses, self.text, self.risk, self.chance = title, list(uses), text, risk, chance


class Plan:
    def __init__(self):
        self.steps, self.problems, self.notes, self.other = [], [], [], []


class Want:
    def __init__(self, family, m):
        """m: the worst tier that is good enough"""
        self.family, self.m, self.p, self.group, self.level = family, m, family.p, family.group, m['l']

    @property
    def text(self):
        return self.m['say'].replace('\n', ' / ')


def essence_for(want, item, data, swap):
    """[(essence, modifier)] that give this want for sure, weakest first."""
    out = []
    for n, by in data.essences.items():
        m = data.mods.get(by.get(item.cls, ''))
        if not m or (n in data.swap) != swap or n not in data.names:
            continue
        if m['id'].startswith('EssenceDisplay'):        # a defence prefix of the base: compare the numbers
            same = want.group == 'DefencesPercent' and want.p and (ranges(m['t']) or [(0, 0)])[0][0] >= (ranges(want.m['t']) or [(999, 0)])[0][0]
        else:
            same = (m['p'], m['shape'], m['g'][0]) == (want.p, want.m['shape'], want.group) and m['l'] >= want.level
        if same:
            out.append((n, m))
    return sorted(out, key=lambda e: (e[1]['l'], ranges(e[1]['t'])))


def bone(item):
    kind = 'Cranium' if item.cls == 'Jewel' else 'Jawbone' if item.cls in WEAPONS else 'Collarbone' if item.cls in JEWELLERY | {'Belt'} else 'Rib'
    return 'Preserved ' + kind


def forge(item, level):
    kinds = {'jewel': (None, 'Raw Bloodstone', None), 'weapon': ('Crimson Iron', 'Sanguine Iron', 'Sovereign Iron'),
             'jewellery': ('Vermilion Gold', 'Auric Gold', 'Eternal Gold'), 'armour': ('Scarlet Hide', 'Incurable Hide', 'Undying Hide')}
    k = kinds['jewel' if item.cls == 'Jewel' else 'weapon' if item.cls in WEAPONS else 'jewellery' if item.cls in JEWELLERY else 'armour']
    return k[2 if level >= 50 else 1 if level >= 35 else 0] or k[1]


def better(level):
    return 'Perfect ' if level >= 50 else 'Greater ' if level >= 35 else ''


class Planner:
    def __init__(self, data, item, keep, wants):
        """keep: Mods of item to save; wants: [Want]"""
        self.data, self.item, self.wants, self.out = data, copy.copy(item), list(wants), Plan()
        self.keep = [m for m in item.mods if m in keep or 'fractured' in m.flags]
        self.trash = [m for m in item.mods if m not in self.keep]
        self.crafted = any('crafted' in m.flags for m in item.mods)
        self.desecrated = any('desecrated' in m.flags for m in item.mods)
        self.pool = data.pool(item)

    def on(self, p, mods=None):
        return [m for m in (self.keep + self.trash if mods is None else mods) if m.p == p]

    def free(self, p):
        return self.item.full - len(self.on(p))

    def add(self, *a, **k):
        self.out.steps.append(Step(*a, **k))

    def check(self):
        it, bad = self.item, self.out.problems
        if it.corrupted or it.mirrored:
            bad.append('ไอเทมนี้มีมลทิน พิสุทธิ์ หรือถูกสะท้อนแล้ว จึงคราฟต์ต่อไม่ได้')
        if it.rarity == 'unique':
            bad.append('ไอเทมยูนิคเพิ่มหรือเปลี่ยนม็อดด้วยวิธีคราฟต์ปกติไม่ได้')
        if it.hidden:
            bad.append('มีม็อดสามานย์ที่ยังไม่เปิดเผย ให้ไปเผยที่บ่อวิญญาณก่อน แล้วก๊อปไอเทมใหม่')
        if any(m.p is None for m in it.mods):
            bad.append('มีม็อดที่โปรแกรมไม่รู้ว่าเป็นพรีฟิกซ์หรือซัฟฟิกซ์: ' + '; '.join(m.text for m in it.mods if m.p is None))
        if bad:
            return False
        for p in (1, 0):
            n = len(self.on(p, self.keep)) + sum(w.p == p for w in self.wants)
            if n > it.full:
                bad.append(f'{SIDE[p]}มีได้ {it.full} แต่เก็บไว้กับที่อยากได้รวมกันเป็น {n} ต้องลดลง {n - it.full}')
        groups = [m.group for m in self.keep if m.group]
        for w in self.wants:
            if w.group in groups:
                bad.append(f'"{w.text}" อยู่กลุ่มเดียวกับม็อดอื่นที่เก็บหรือเลือกไว้ มีพร้อมกันไม่ได้ (ถ้าจะอัปเทียร์ ให้เอาติ๊กเก็บตัวเดิมออก)')
            groups.append(w.group)
            if w.level > it.level and not any(essence_for(w, it, self.data, s) for s in (True, False)):
                bad.append(f'"{w.text}" ต้องใช้ไอเทมเลเวล {w.level} แต่ชิ้นนี้เลเวล {it.level}')
        special = [w for w in self.wants if w.family.special]
        if len(special) > 1:
            bad.append('ไอเทมหนึ่งชิ้นมีม็อดสามานย์ได้เพียง 1 อย่าง แต่เลือกไว้ ' + str(len(special)))
        if special and any('desecrated' in m.flags for m in self.keep):
            bad.append('มีม็อดสามานย์ที่เก็บไว้อยู่แล้ว จึงเพิ่มอีกไม่ได้')
        return not bad

    def groups(self, p, level):
        """How many kinds of modifier a random one on this side can be."""
        have = {m.group for m in self.keep + self.trash}
        return len({f.group for f in self.pool.values() if f.p == p and f.group not in have and any(m['d'] != 'desecrated' and m['l'] >= level for m in f.random)})

    def odds(self, p, level):
        n = self.groups(p, level)
        return f'สุ่มจากม็อดราว {n} กลุ่มฝั่ง{SIDE[p]} (เกมไม่เปิดเผยน้ำหนัก บางกลุ่มออกยากกว่ามาก)'

    def make(self):
        if not self.check():
            return self.out
        if not self.wants:
            self.out.notes.append('ยังไม่ได้เลือกม็อดที่อยากได้')
            return self.out
        if self.item.rarity != 'rare':
            self.start()
        self.rare()
        self.out.notes.append('ใส่ควอลิตี้และรูนได้ตอนท้าย ส่วน Divine Orb ใช้สุ่มค่าตัวเลขใหม่เมื่อม็อดครบแล้ว')
        return self.out

    def start(self):
        """Normal or magic: up to rare."""
        it, room = self.item, {p: 1 - len(self.on(p)) for p in (1, 0)}
        rest = [w for w in self.wants if not w.family.special]
        sure = [(e[0], w) for w in rest for e in [essence_for(w, it, self.data, False)] if e]
        ess, by = max(sure, key=lambda s: s[1].level) if sure else (None, None)
        early = sorted((w for w in rest if w is not by and w.family.random), key=lambda w: -w.level)
        first = next((w for w in early if room[w.p] > 0), None)
        if it.rarity == 'normal':
            goal = f'ให้ได้ "{first.text}"' if first else 'ให้เป็นเมจิก'
            self.add('ทำเบสให้เป็นเมจิก', [('Perfect Orb of Transmutation' if first and first.level >= 70 else 'Orb of Transmutation', 1), ('Perfect Orb of Augmentation' if first and first.level >= 70 else 'Orb of Augmentation', 1)],
                     goal + ' ถ้าไม่ได้ ให้เริ่มใหม่กับเบสอีกชิ้น เพราะลบม็อดทีละตัวแพงกว่าเบสใหม่', chance=self.odds(first.p, 0) if first else '')
            if first:
                self.got(first)
        elif first and len(self.on(first.p)) == 0:
            self.add('เติมช่องที่ว่างของเมจิก', [('Orb of Augmentation', 1)], f'ลุ้น "{first.text}"', chance=self.odds(first.p, 0))
            self.got(first)
        if ess:
            self.add('เปลี่ยนเป็นแรร์ด้วยเอสเซนส์', [(ess[0], 1)], f'ได้ "{ess[1]["t"]}" แน่นอน (นับเป็นม็อดคราฟท์ของชิ้นนี้)', chance='แน่นอน 100%')
            self.crafted = True
            self.got(by)
        else:
            left = sorted((w for w in self.wants if not w.family.special and w.family.random), key=lambda w: -w.level)
            w = left[0] if left else None
            use = [(better(w.level) + 'Regal Orb' if w else 'Regal Orb', 1)]
            if w:
                use.append((f'Omen of {LEFT[w.p]} Coronation', 1))
            self.add('เปลี่ยนเป็นแรร์ด้วย Regal Orb', use, f'ลุ้น "{w.text}"' if w else '', chance=self.odds(w.p, FLOOR[better(w.level)]) if w else '')
            if w:
                self.got(w)
        self.item.rarity = 'rare'

    def got(self, w):
        self.wants.remove(w)
        self.keep.append(Mod(w.text, w.p, w.m, flags=()))

    def need(self):
        """{side: how many unwanted ones must go}, and those that block a want by their group."""
        block = [m for m in self.trash if m.group and m.group in {w.group for w in self.wants}]
        out = {}
        for p in (1, 0):
            over = len(self.on(p)) + sum(w.p == p for w in self.wants) - self.item.full
            out[p] = max(0, over, sum(m.p == p for m in block))
        return out, block

    def remove(self, p, block):
        """One unwanted modifier of side p goes."""
        trash, here = self.on(p, self.trash), [m for m in self.on(p) if 'fractured' not in m.flags]
        dark = next((m for m in trash if 'desecrated' in m.flags), None)
        gone = next((m for m in trash if m in block), trash[0])
        if dark and (dark in block or not any(m in block for m in trash)):
            self.add('ลบม็อดสามานย์ที่ไม่เอา', [('Orb of Annulment', 1), ('Omen of Light', 1)], f'ลบ "{dark.text}" โดยไม่แตะม็อดอื่น', chance='แน่นอน 100%')
            self.desecrated = False
            gone = dark
        else:
            good, n = len(here) - len(trash), len(here)
            risk = 0 if not good else 1 if good < len(trash) else 2
            text = f'ลบ{SIDE[p]} 1 ตัวแบบสุ่ม ' + ('ฝั่งนี้มีแต่ตัวที่ไม่เอา จึงไม่เสียของดี' if not good else f'⚠️ มีโอกาส {good} ใน {n} ที่จะลบตัวที่อยากเก็บ')
            self.add(f'ลบ{SIDE[p]}ที่ไม่เอา', [('Orb of Annulment', 1), (f'Omen of {LEFT[p]} Annulment', 1)], text, risk, f'ลบถูกตัว {len(trash)} ใน {n}')
            if good and not any('fractured' in m.flags for m in self.item.mods):
                f = forge(self.item, max((w.level for w in self.wants if w.p == p), default=0))
                self.out.other.append(f'แทนการลบแบบเสี่ยง: ใช้ {self.data.names.get(f, f)} ({f}) ใส่รอยหลอมทับ "{gone.text}" แล้วหลอมใหม่ เลือกตัวที่จะทับได้เอง ของดีไม่หาย '
                                      'แต่จะได้ม็อดสุ่มที่กลายเป็นม็อดแตกร้าว ลบหรือเปลี่ยนไม่ได้อีก และใส่รอยหลอมเพิ่มทีหลังไม่ได้')
            if 'desecrated' in gone.flags:
                self.desecrated = False
        self.trash.remove(gone)

    def swap(self):
        """(essence, want, side to remove from) for one essence that works on rare items, or None."""
        if self.crafted and not any('crafted' in m.flags for m in self.trash):
            return None
        need, block = self.need()
        for w in sorted(self.wants, key=lambda w: -w.level):
            e = essence_for(w, self.item, self.data, True)
            if not e:
                continue
            sides = [w.p] if self.free(w.p) <= 0 else sorted((1, 0), key=lambda p: -need[p])
            sides = [p for p in sides if self.on(p, self.trash)]
            if sides:
                return e[0], w, sides[0]
            self.out.other.append(f'{self.data.names[e[0][0]]} ({e[0][0]}) ให้ "{e[0][1]["say"]}" แน่นอน แต่จะลบม็อดสุ่ม 1 ตัวก่อน ตอนนี้ไม่มีม็อดที่ยอมเสียให้มันลบ จึงไม่ได้ใส่ในขั้นตอนหลัก')
        return None

    def rare(self):
        s = self.swap()
        need, block = self.need()
        old = next((m for m in self.trash if 'crafted' in m.flags), None)
        if s and old:       # one crafted modifier an item: the old one has to go first
            s = None
            self.out.other.append('มีม็อดคราฟท์เดิมอยู่ ถ้าลบตัวนั้นออกได้ก่อน จะใช้เอสเซนส์แบบการันตีได้')
        for p in (1, 0):
            for _ in range(need[p] - (1 if s and s[2] == p else 0)):
                self.remove(p, block)
        if s:
            (name, m), w, p = s
            trash, here = self.on(p, self.trash), [x for x in self.on(p) if 'fractured' not in x.flags]
            good = len(here) - len(trash)
            uses = [(name, 1), (f'Omen of {LEFT[p]} Crystallisation', 1)]
            text = f'ได้ "{m["t"]}" แน่นอน และลบ{SIDE[p]}เดิม 1 ตัวแบบสุ่ม ' + (f'⚠️ มีโอกาส {good} ใน {len(here)} ที่จะลบตัวที่อยากเก็บ' if good else 'ฝั่งนี้มีแต่ตัวที่ไม่เอา จึงไม่เสียของดี')
            self.add('ใส่ม็อดการันตีด้วยเอสเซนส์', uses, text, 2 if good >= len(trash) else 1 if good else 0, f'ม็อดใหม่แน่นอน / ลบถูกตัว {len(trash)} ใน {len(here)}')
            self.trash.remove(next((t for t in trash if t in block), trash[0]))
            self.crafted = True
            self.got(w)
        # the one desecration goes to a want that only it can give, else to the hardest
        if self.wants and not self.desecrated:
            w = max(self.wants, key=lambda w: (w.family.special, w.level))
            if w.family.special or w.family.random:
                uses = [(bone(self.item), 1), (f'Omen of {LEFT[w.p]} Necromancy', 1)]
                lord = next((LORDS[t] for t in w.m['tags'] if t in LORDS), None) if w.family.special else None
                if lord and (self.item.cls in WEAPONS | JEWELLERY | {'Belt'}):
                    uses.append((lord, 1))
                uses.append(('Omen of Abyssal Echoes', 1))
                self.add(f'ใส่ความสามานย์ลง{SIDE[w.p]}', uses, f'ไปเผยม็อดที่บ่อวิญญาณ แล้วเลือก 1 จาก 3 ตัวเลือก หา "{w.text}" ถ้าไม่มี {self.data.names["Omen of Abyssal Echoes"]}ให้สุ่มตัวเลือกใหม่ได้ 1 ครั้ง',
                         chance='ได้เห็นตัวเลือกสูงสุด 6 ตัวเมื่อรวมการสุ่มใหม่')
                if not w.family.special:
                    self.out.notes.append('ขั้นใส่ความสามานย์: ถ้าไม่ได้ตัวที่หา ลบเฉพาะตัวนั้นได้ด้วย Orb of Annulment + ' + self.data.names['Omen of Light'] + ' แล้วใส่ใหม่ได้')
                self.desecrated = True
                self.got(w)
        for w in sorted(self.wants, key=lambda w: -w.level):
            if not w.family.random or w.family.special:
                e = essence_for(w, self.item, self.data, True) or essence_for(w, self.item, self.data, False)
                self.out.problems.append(f'"{w.text}" ' + (f'ได้จาก {self.data.names.get(e[0][0], e[0][0])} เท่านั้น ซึ่งใช้กับแผนนี้ไม่ได้แล้ว' if e else 'ยังไม่มีทางได้ในแผนนี้'))
                continue
            b = better(w.level)
            here = len([m for m in self.on(w.p) if 'fractured' not in m.flags])
            miss = f'ถ้าไม่ได้: ลบด้วย Orb of Annulment + {self.data.names[f"Omen of {LEFT[w.p]} Annulment"]} มีโอกาส 1 ใน {here + 1} ที่จะลบถูกตัว แล้วลองใหม่' if here else \
                f'ถ้าไม่ได้: ลบด้วย Orb of Annulment + {self.data.names[f"Omen of {LEFT[w.p]} Annulment"]} ได้โดยไม่เสียของดี แล้วลองใหม่'
            self.add(f'เติม{SIDE[w.p]}แบบสุ่ม', [(b + 'Exalted Orb', 1), (f'Omen of {LEFT[w.p]} Exaltation', 1)], f'ลุ้น "{w.text}" {miss}', 1 if here else 0, self.odds(w.p, FLOOR[b]))
            self.got(w)


def cost(plan, prices):
    """(chaos of one go at every step, [names without a price])"""
    total, none = 0, []
    for s in plan.steps:
        for n, c in s.uses:
            if n in prices:
                total += prices[n] * c
            elif n not in none:
                none.append(n)
    return total, none


def grade(plan):
    """How hard a plan is, in words."""
    luck = sum('สุ่มจาก' in s.chance or 'ตัวเลือก' in s.chance for s in plan.steps)
    points = luck + sum(s.risk for s in plan.steps)
    return 'ง่าย' if points <= 1 else 'ปานกลาง' if points <= 3 else 'ยาก' if points <= 6 else 'ยากมาก ควรพิจารณาซื้อสำเร็จ'
