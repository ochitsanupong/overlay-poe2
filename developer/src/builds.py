"""Versions of the player's character: numbers out of a Path of Building code or out of the text of a poe.ninja character page. No window code here."""
import base64
import json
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
SITES = ((r'pobb\.in/(?:pob/)?([\w-]+)', 'https://pobb.in/pob/{}'), (r'poe\.ninja/poe2/pob/(?:raw/)?([\w-]+)', 'https://poe.ninja/poe2/pob/raw/{}'), (r'maxroll\.gg/poe2/pob/([\w-]+)', 'https://maxroll.gg/poe2/api/pob/{}'))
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


class Store:
    """Versions, newest first."""

    def __init__(self):
        self.file = prices.DIR / 'builds.json'
        try:
            self.all = json.loads(self.file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            self.all = []

    def add(self, got, name='', link=''):
        v = {'time': time.time(), 'name': name.strip() or f'เวอร์ชัน {len(self.all) + 1}', 'note': '', 'link': link, 'class': '', 'level': '', 'code': '', **got}
        self.all.insert(0, v)
        self.save()
        return v

    def save(self):
        try:
            prices.save(self.file, json.dumps(self.all, ensure_ascii=False).encode())
        except OSError as e:
            print('builds not saved:', e)


def short(v, percent=''):
    a = abs(v)
    return ('-' if v < 0 else '') + (f'{a / 1e6:.2f}M' if a >= 1e6 else f'{a / 1e3:.0f}k' if a >= 1e5 else f'{a:,.0f}' if a >= 100 else f'{a:.4g}') + percent
