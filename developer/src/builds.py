"""Versions of the player's character: numbers out of a Path of Building code or out of the text of a poe.ninja character page. No window code here."""
import base64
import json
import pathlib
import re
import time
import xml.etree.ElementTree as ET
import zlib

import prices

# (key, name, group, True when more is better, "%" behind it, names in Path of Building)
STATS = (
    ('dps', 'DPS สกิลหลัก', 'พลังโจมตี', True, '', ()),
    ('life', 'Life', 'ป้องกัน', True, '', ('Life',)), ('es', 'Energy Shield', 'ป้องกัน', True, '', ('EnergyShield',)), ('mana', 'Mana', 'ป้องกัน', True, '', ('Mana',)), ('spirit', 'Spirit', 'ป้องกัน', True, '', ('Spirit',)),
    ('armour', 'Armour', 'ป้องกัน', True, '', ('Armour',)), ('evasion', 'Evasion', 'ป้องกัน', True, '', ('Evasion',)), ('block', 'Block', 'ป้องกัน', True, '%', ('EffectiveBlockChance', 'BlockChance')),
    ('reduce', 'ลดดาเมจกายภาพ', 'ป้องกัน', True, '%', ('PhysicalDamageReduction',)), ('ehp', 'Effective HP', 'ป้องกัน', True, '', ('TotalEHP',)),
    ('fire', 'ต้านไฟ', 'ต้านทาน', True, '%', ('FireResist',)), ('cold', 'ต้านเย็น', 'ต้านทาน', True, '%', ('ColdResist',)), ('lightning', 'ต้านสายฟ้า', 'ต้านทาน', True, '%', ('LightningResist',)), ('chaos', 'ต้านเคออส', 'ต้านทาน', True, '%', ('ChaosResist',)),
    ('hit_phys', 'รับหนักสุด กายภาพ', 'ต้านทาน', True, '', ('PhysicalMaximumHitTaken',)), ('hit_fire', 'รับหนักสุด ไฟ', 'ต้านทาน', True, '', ('FireMaximumHitTaken',)), ('hit_cold', 'รับหนักสุด เย็น', 'ต้านทาน', True, '', ('ColdMaximumHitTaken',)),
    ('hit_lightning', 'รับหนักสุด สายฟ้า', 'ต้านทาน', True, '', ('LightningMaximumHitTaken',)), ('hit_chaos', 'รับหนักสุด เคออส', 'ต้านทาน', True, '', ('ChaosMaximumHitTaken',)),
    ('regen', 'Life regen /s', 'ฟื้นฟู', True, '', ('NetLifeRegen', 'LifeRegenRecovery')), ('leech', 'Life leech + on hit /s', 'ฟื้นฟู', True, '', ('LifeLeechGainRate',)), ('mana_regen', 'Mana regen /s', 'ฟื้นฟู', True, '', ('ManaRegenRecovery',)),
    ('recharge', 'ES recharge /s', 'ฟื้นฟู', True, '', ('EnergyShieldRecharge',)),
    ('move', 'ความเร็วเดิน', 'ทั่วไป', True, '%', ()), ('rarity', 'Item Rarity', 'ทั่วไป', True, '%', ('LootRarity',)), ('str', 'Strength', 'ทั่วไป', True, '', ('Str',)), ('dex', 'Dexterity', 'ทั่วไป', True, '', ('Dex',)), ('int', 'Intelligence', 'ทั่วไป', True, '', ('Int',)))

# lines of a poe.ninja page: the name, and what the numbers under it are
LINES = {'attributes': ('str', 'dex', 'int'), 'movement speed': ('move',), 'item rarity': ('rarity',), 'life': ('life',), 'energy shield': ('es',), 'mana': ('mana',), 'spirit': ('spirit',), 'armour': ('armour',), 'damage reduction': ('reduce',),
         'evasion rating': ('evasion',), 'block': ('block',), 'resistances': ('fire', 'cold', 'lightning', 'chaos'), 'effective health pool': ('ehp',), 'max hit': ('hit_phys', 'hit_fire', 'hit_cold', 'hit_lightning', 'hit_chaos'),
         'life regen': ('regen',), 'mana regen': ('mana_regen',), 'life leech + on hit': ('leech',), 'energy shield recharge': ('recharge',)}
NUMBER = r'[-−+]?\d[\d,]*(?:\.\d+)?\s?[kKmMbB]?'
VALUES = re.compile(rf'^(?:{NUMBER}|-)(?:%|/s)?(?:\s*/\s*(?:{NUMBER}|-)%?)*$')
# sites with builds and where they give the code, as in Path of Building's own list
SITES = ((r'pobb\.in/(?:pob/)?([\w-]+)', 'https://pobb.in/pob/{}'), (r'maxroll\.gg/poe2/pob/([\w-]+)', 'https://maxroll.gg/poe2/api/pob/{}'), (r'pob\.codes/b/([\w-]+)', 'https://api.pob.codes/{}/raw'),
         (r'poe2db\.tw/(?:\w+/)?pob/([\w-]+)', 'https://poe2db.tw/pob/{}/raw'), (r'pastebin\.com/(?:raw/)?(\w+)', 'https://pastebin.com/raw/{}'))      # not poe.ninja: its docs keep builds for its own pages
PROFILE = re.compile(r'https://poe\.ninja/poe2/(?:profile|builds)/[\w\-./%]+/character/[\w\-%.]+[^\s)]*')


def amount(text):
    """'1.0M' -> 1000000.0, '-' -> 0"""
    t = re.sub(r'%|/s', '', text).replace(',', '').replace('−', '-').strip().lower()
    if t in ('-', ''):
        return 0.
    k = {'k': 1e3, 'm': 1e6, 'b': 1e9}.get(t[-1], 1)
    return float(t[:-1] if k > 1 else t) * k


def ninja(text):
    """{stats, skills} from the text of a character page, None when it is not one."""
    lines = [l.strip() for l in text.replace('\r', '').split('\n') if l.strip()]
    stats, skills = {}, []
    for i, l in enumerate(lines[:-1]):
        keys = LINES.get(l.lower())
        if keys and keys[0] not in stats and VALUES.match(lines[i + 1]):
            got = [amount(v) for v in lines[i + 1].split('/s')[0].split('/')]
            stats.update(zip(keys, got))
    if len(stats) < 6 or 'life' not in stats:
        return None
    at = next((i + 1 for i, l in enumerate(lines) if l.lower() == 'main skills'), len(lines))
    while at + 1 < len(lines) and re.search(r'\d/s|% hit|% crit', lines[at + 1]):
        s = {'name': lines[at], 'info': lines[at + 1], 'dps': 0, 'hit': False}
        at += 2
        while at < len(lines) and at < len(lines) and not VALUES.match(lines[at]):
            if lines[at].lower() == 'avg':
                s['hit'] = True
            elif re.search(r'\d+(?:\.\d+)?(?:m radius|s duration)', lines[at]):
                s['info'] += ' · ' + lines[at]
            else:
                break       # the next skill, or the end of the list
            at += 1
        if at < len(lines) and VALUES.match(lines[at]):
            s['dps'] = amount(lines[at])
            at += 1
        skills.append(s)
    best = max((s['dps'] for s in skills if not s['hit']), default=0)
    if best:
        stats['dps'] = best
    return {'source': 'poe.ninja', 'stats': stats, 'skills': skills}


def unpack(code):
    """XML text of a Path of Building code, None when it is none."""
    code = re.sub(r'\s', '', code)
    if len(code) < 200 or not re.fullmatch(r'[\w\-+/]+=*', code):
        return None
    try:
        raw = base64.urlsafe_b64decode(code.replace('+', '-').replace('/', '_').rstrip('=') + '=' * (-len(code.rstrip('=')) % 4))
        d = zlib.decompressobj()
        out = d.decompress(raw, 30_000_000)
    except (ValueError, zlib.error):
        return None
    text = out.decode('utf-8', 'replace')
    return text if '<PathOfBuilding' in text[:400] and '<!' not in text[:400] and '<!ENTITY' not in text else None


def pob(xml):
    """{stats, skills, class, level} of a build of Path of Building, None when it cannot be read."""
    try:
        root = ET.fromstring(xml)
    except ET.ParseError:
        return None
    b = root.find('Build')
    if b is None:
        return None
    had = {}
    for p in b.iter('PlayerStat'):
        try:
            had[p.get('stat')] = float(p.get('value'))
        except (TypeError, ValueError):
            pass
    if 'Life' not in had:
        return None
    stats = {}
    for key, _, _, _, _, names in STATS:
        v = next((had[n] for n in names if n in had), None)
        if v is not None and abs(v) < 1e15:
            stats[key] = v
    if 'EffectiveMovementSpeedMod' in had:
        stats['move'] = had['EffectiveMovementSpeedMod'] * 100
    skills = [{'name': s.get('stat'), 'info': s.get('skillPart') or '', 'dps': float(s.get('value') or 0), 'hit': False} for s in b.iter('FullDPSSkill') if s.get('stat')]
    dps = next((had[n] for n in ('FullDPS', 'CombinedDPS', 'TotalDPS') if had.get(n)), 0)
    main = main_skill(root, b)
    if not skills and dps:
        skills = [{'name': main or 'สกิลหลัก', 'info': f'{had["Speed"]:.1f}/s' if had.get('Speed') else '', 'dps': dps, 'hit': False}]
    if dps:
        stats['dps'] = dps
    return {'source': 'PoB', 'stats': stats, 'skills': sorted(skills, key=lambda s: -s['dps']), 'class': b.get('ascendClassName') if b.get('ascendClassName') not in (None, '', 'None') else b.get('className') or '', 'level': b.get('level') or ''}


def main_skill(root, b):
    s = root.find('Skills')
    if s is None:
        return ''
    sets = s.findall('SkillSet')
    group = next((x for x in sets if x.get('id') == s.get('activeSkillSet')), sets[0] if sets else s).findall('Skill')
    try:
        g = group[int(b.get('mainSocketGroup') or 1) - 1]
    except (IndexError, ValueError):
        return ''
    return next((x.get('nameSpec') or '' for x in g.findall('Gem') if 'Support' not in (x.get('skillId') or '') and 'Support' not in (x.get('gemId') or '')), '')


def site(text):
    """Where a link to a build gives its code, or None."""
    text = text.strip()
    if len(text) < 300 and text.startswith('http'):
        for pattern, raw in SITES:
            m = re.search(pattern, text)
            if m:
                return raw.format(m[1])


def read(text):
    """What a text holds: {source, stats, skills, ...} or None."""
    xml = text if text.lstrip().startswith('<') and '<PathOfBuilding' in text[:400] and '<!' not in text[:400] and '<!ENTITY' not in text else unpack(text)
    got = pob(xml) if xml else ninja(text)
    if got and xml:
        got['code'] = re.sub(r'\s', '', text) if xml is not text else ''
    return got


# ---- what is in a build, for the comparison

SLOTS = {'Weapon 1': 'อาวุธ 1', 'Weapon 2': 'อาวุธ 2', 'Weapon 1 Swap': 'อาวุธสลับ 1', 'Weapon 2 Swap': 'อาวุธสลับ 2', 'Weapon 1 Set 3': 'อาวุธชุด 3', 'Weapon 2 Set 3': 'อาวุธชุด 3 (มือซ้าย)', 'Helmet': 'หมวก', 'Body Armour': 'เกราะ', 'Gloves': 'ถุงมือ', 'Boots': 'รองเท้า',
         'Amulet': 'สร้อย', 'Ring 1': 'แหวน 1', 'Ring 2': 'แหวน 2', 'Ring 3': 'แหวน 3', 'Belt': 'เข็มขัด', 'Flask 1': 'ขวด 1', 'Flask 2': 'ขวด 2', 'Charm 1': 'Charm 1', 'Charm 2': 'Charm 2', 'Charm 3': 'Charm 3'}
NOTABLES = json.loads((pathlib.Path(__file__).parent / 'passives.json').read_text(encoding='utf-8'))     # {node: name} of notables and keystones


def rolled(line):
    """A modifier line as on the item: '{range:0.5}(10-20)% increased Damage' -> '15% increased Damage'"""
    part = re.search(r'\{range:([\d.]+)\}', line)
    r = float(part[1]) if part else .5

    def value(m):
        low, high = float(m[1]), float(m[2])
        digits = max(len(x.partition('.')[2]) for x in m.groups())
        return f'{low + (high - low) * r:.{digits}f}'
    return re.sub(r'\((-?\d+(?:\.\d+)?)-(-?\d+(?:\.\d+)?)\)', value, re.sub(r'\{[^}]*\}', '', line)).strip()


def item(text):
    """{name, base, rarity, mods} of an item in Path of Building's own format"""
    lines = [l.strip() for l in (text or '').split('\n') if l.strip()]
    at = next((i for i, l in enumerate(lines) if l.startswith('Rarity: ')), None)
    if at is None or at + 1 >= len(lines):
        return None
    rarity = lines[at][8:].lower()
    two = rarity in ('rare', 'unique', 'relic') and at + 2 < len(lines)
    name, base = lines[at + 1], lines[at + 2] if two else ''
    start = next((i + 1 for i, l in enumerate(lines) if l.startswith('Implicits: ')), len(lines))
    return {'name': name, 'base': base, 'rarity': rarity, 'mods': [m for m in map(rolled, lines[start:]) if m]}


def chosen(parent, tag, id):
    """The set that is in use, among several"""
    sets = parent.findall(tag) if parent is not None else []
    return next((s for s in sets if s.get('id') == id), sets[0] if sets else parent)


def detail(v):
    """{gear: {slot: item}, jewels: [item], skills: {name: {level, quality, with: other gems}}, nodes: set} from the code of a version, None without one."""
    xml = unpack(v['code']) if v.get('code') else None
    try:
        root = ET.fromstring(xml) if xml else None
    except ET.ParseError:
        root = None
    if root is None:
        return None
    all, gear, skills, nodes = {}, {}, {}, set()
    items = root.find('Items')
    if items is not None:
        all = {i.get('id'): item(i.text) for i in items.findall('Item')}
        for s in chosen(items, 'ItemSet', items.get('activeItemSet')).findall('Slot'):
            it = all.get(s.get('itemId'))
            if it and s.get('name') in SLOTS:
                gear[s.get('name')] = it
    tree = root.find('Tree')
    specs = tree.findall('Spec') if tree is not None else []
    if specs:
        try:
            spec = specs[int(tree.get('activeSpec') or 1) - 1]
        except (IndexError, ValueError):
            spec = specs[0]
        nodes = {n for n in (spec.get('nodes') or '').split(',') if n}
        jewels = [all.get(s.get('itemId')) for s in spec.iter('Socket')]
    else:
        jewels = []
    s = root.find('Skills')
    if s is not None:
        for g in chosen(s, 'SkillSet', s.get('activeSkillSet')).findall('Skill'):
            gems = [x for x in g.findall('Gem') if x.get('nameSpec') and x.get('enabled') != 'false']
            main = [x for x in gems if 'Support' not in (x.get('skillId') or '') and 'Support' not in (x.get('gemId') or '')]
            if g.get('enabled') == 'false' or g.get('slot') and len(gems) < 2 or not main:      # skills that a weapon brings
                continue
            m = main[0]
            skills.setdefault(m.get('nameSpec'), {'level': m.get('level') or '', 'quality': m.get('quality') or '0', 'with': [x.get('nameSpec') for x in gems if x is not m]})
    return {'gear': gear, 'jewels': [j for j in jewels if j], 'skills': skills, 'nodes': nodes}


def plain(mod):
    return re.sub(r'[-+]?\d+(?:\.\d+)?', '#', mod)


def differ(a, b):
    """For two lists of modifier lines: [(line, 'same', 'changed' or 'only')] of each"""
    def marks(x, y):
        shapes = {plain(m) for m in y}
        return [(m, 'same' if m in y else 'changed' if plain(m) in shapes else 'only') for m in x]
    return marks(a, b), marks(b, a)


class Store:
    """Versions, newest first."""

    def __init__(self):
        self.file = prices.DIR / 'builds.json'
        try:
            self.all = json.loads(self.file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.all = []

    def add(self, got, name='', link=''):
        v = {'time': time.time(), 'name': name.strip() or f'เวอร์ชัน {sum(not v.get("guide") for v in self.all) + 1}', 'note': '', 'link': link, 'class': '', 'level': '', 'code': '', **got}
        self.all.insert(0, v)
        self.save()
        return v

    def save(self):
        try:
            prices.save(self.file, json.dumps(self.all, ensure_ascii=False).encode())
        except OSError as e:
            print('builds not saved:', e)


BASE = 'Warrior', 'Ranger', 'Huntress', 'Witch', 'Sorceress', 'Mercenary', 'Monk', 'Druid', 'Duelist', 'Shadow', 'Marauder', 'Templar'       # before an ascendancy was chosen


class Heroes:
    """The characters of the player. d: {all: [{id, name, game (its name in the game, '' when not told), profile}], now: id}. Versions and deaths have the id as 'hero'."""

    def __init__(self):
        self.file = prices.DIR / 'heroes.json'
        try:
            self.d = json.loads(self.file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.d = {'all': [], 'now': None}

    all = property(lambda self: self.d['all'])
    now = property(lambda self: next((h for h in self.d['all'] if h['id'] == self.d['now']), self.d['all'][0]))

    def add(self, name='', **more):
        h = {'id': f'{time.time():.6f}', 'name': name.strip(), 'game': '', 'profile': '', **more}
        self.d['all'].append(h)
        self.d['now'] = h['id']
        self.save()
        return h

    def pick(self, h):
        self.d['now'] = h['id']
        self.save()

    def drop(self, h):
        self.d['all'].remove(h)
        self.d['now'] = self.d['all'][0]['id']
        self.save()

    def save(self):
        try:
            prices.save(self.file, json.dumps(self.d, ensure_ascii=False).encode())
        except OSError as e:
            print('characters not saved:', e)


def other_hero(old, new):
    """Whether two classes are of two characters; a class of the start may have become any ascendancy."""
    return bool(old and new and old != new and old not in BASE)


def short(v, percent=''):
    a = abs(v)
    return ('-' if v < 0 else '') + (f'{a / 1e6:.2f}M' if a >= 1e6 else f'{a / 1e3:.0f}k' if a >= 1e5 else f'{a:,.0f}' if a >= 100 else f'{a:.4g}') + percent
