"""How well a unique item rolled, from its text copied in the game with Ctrl+Alt+C (Thai or English client), and the link to offers as good as it.
A picture tells which unique it is, not its rolls, and those can make it worth many times more. Data: rolls.json, made by tools/rolls.py. No window code here."""
import json
import pathlib
import re

import trade

VALUE = r'[+-]?\d+(?:\.\d+)?'
ROLLED = re.compile(rf'({VALUE})\(({VALUE})-({VALUE})\)')
NUMBER = re.compile(rf'{VALUE}(?:\({VALUE}(?:-{VALUE})?\))?|[+-]?\({VALUE}-{VALUE}\)')
UNIQUE = re.compile('ยูน|Unique')
OTHER = re.compile('แฝง|เอนแชนท์|รูน|Implicit|Enchant|Rune')       # headers of modifiers that are not the item's own
HIGH, MIDDLE = 75, 45      # % of the way from the worst to the best roll


def shape(line):
    """A line of a modifier without its numbers and spaces"""
    line = re.sub(r'\s+—\s.*$', '', line)
    return re.sub(r'\s+', '', NUMBER.sub('#', line)).lower()


def load():
    global STATS
    if STATS is None:
        STATS = json.loads((pathlib.Path(__file__).parent / 'rolls.json').read_text(encoding='utf-8'))
    return STATS


STATS = None
# classes of craft.json as the trade site calls them
KINDS = {'Amulet': 'accessory.amulet', 'Belt': 'accessory.belt', 'Ring': 'accessory.ring', 'Body Armour': 'armour.chest', 'Boots': 'armour.boots', 'Gloves': 'armour.gloves', 'Helmet': 'armour.helmet', 'Buckler': 'armour.buckler',
         'Focus': 'armour.focus', 'Quiver': 'armour.quiver', 'CrestShield': 'armour.crestshield', 'Targe': 'armour.targe', 'TowerShield': 'armour.towershield', 'Bow': 'weapon.bow', 'Claw': 'weapon.claw', 'Crossbow': 'weapon.crossbow',
         'Dagger': 'weapon.dagger', 'Flail': 'weapon.flail', 'One Hand Axe': 'weapon.oneaxe', 'One Hand Mace': 'weapon.onemace', 'One Hand Sword': 'weapon.onesword', 'Sceptre': 'weapon.sceptre', 'Spear': 'weapon.spear',
         'Staff': 'weapon.staff', 'Talisman': 'weapon.talisman', 'Two Hand Axe': 'weapon.twoaxe', 'Two Hand Mace': 'weapon.twomace', 'Two Hand Sword': 'weapon.twosword', 'Wand': 'weapon.wand', 'Warstaff': 'weapon.warstaff', 'Jewel': 'jewel'}


def is_item(text):
    return text.lstrip().startswith(('ชนิดไอเทม', 'Item Class:'))


def similar(item, league):
    """Offers of the same kind of gear with most of the modifiers of a craft.Item, about as high"""
    stats, its, n = load(), [], 0
    for line in (l for m in item.mods for l in m.text.split('\n')):
        bare = re.sub(r'\([^)]*\)', '', line)
        got = [float(v) for v in re.findall(VALUE, bare)]
        ids, turned = stats.get(shape(line), ((), False))
        if ids and got:
            value = sum(got) / len(got) * .85
            value = float(f'{value:.3g}') if abs(value) < 10 else int(value)
            its += [{'id': i, 'value': {'max': -value} if turned else {'min': value}} for i in ids]
            n += 1
    most = n if n < 3 else max(2, round(n * .65))
    return trade.search(league, category=KINDS.get(item.cls), rarity='nonunique', groups=[{'type': 'count', 'value': {'min': most}, 'filters': its}] if its else None)


class Roll:
    def __init__(self, line, value, low, high, ids, turned):
        """value: the mean where a line has more numbers; low, high: worst and best as the game writes them, None when the text has no ranges"""
        self.line, self.value, self.low, self.high, self.ids, self.turned = line, value, low, high, ids, turned

    @property
    def part(self):
        """0 to 100, None without a range"""
        return None if self.low is None or self.low == self.high else max(0, min(100, (self.value - self.low) / (self.high - self.low) * 100))


class Unique:
    def __init__(self, name, base, rolls, corrupted):
        self.name, self.base, self.rolls, self.corrupted = name, base, rolls, corrupted

    @property
    def part(self):
        its = [r.part for r in self.rolls if r.part is not None]
        return sum(its) / len(its) if its else None

    def link(self, league):
        """Offers of the same item whose rolls are about as good or better"""
        groups = []
        for r in self.rolls:
            if not r.ids or r.low is None or r.low == r.high:
                continue
            least = max(min(r.low, r.high), min(r.value, r.value - abs(r.high - r.low) * .1))
            least = float(f'{least:.4g}') if least % 1 else int(least)
            limit = {'max': -least} if r.turned else {'min': least}
            # one text can be two numbers on the site, for the item itself or for the character: either will do
            groups.append({'type': 'count', 'value': {'min': 1}, 'filters': [{'id': i, 'value': limit} for i in r.ids]})
        return trade.search(league, type=self.base or None, name=self.name or None, rarity=None if self.name else 'unique', groups=groups or None)


def read(text, names=()):
    """Unique of a copied text, None when it is something else. names: of unique items, for a client that writes the rarity in another way"""
    lines = [l.strip() for l in text.replace('\r', '').split('\n')]
    if not lines or not lines[0].startswith(('ชนิดไอเทม', 'Item Class:')) or len(lines) < 4:
        return None
    if not UNIQUE.search(lines[1].split(':', 1)[-1]) and lines[2] not in names:
        return None
    blocks = [b.split('\n') for b in re.split(r'\n-{4,}\n?', '\n'.join(lines))]
    head = [l for l in blocks[0][2:] if l]
    if not head:
        return None
    stats, rolls, inside = load(), [], None
    for l in (l for b in blocks[1:] for l in b):
        if l.startswith('{'):
            inside = not OTHER.search(re.sub('"[^"]*"', '', l))
            continue
        if inside is False or not l or l.startswith('('):
            continue
        ids, turned = stats.get(shape(l), ((), False))
        got = [tuple(map(float, g)) for g in ROLLED.findall(l)]
        if got:
            mean = [sum(g[i] for g in got) / len(got) for i in range(3)]
            rolls.append(Roll(re.sub(rf'\({VALUE}-{VALUE}\)', '', l), *mean, ids, turned))
    if len(head) == 1:      # not identified
        head = ['', head[0]]
    corrupted = any(l.startswith(('มีมลทิน', 'Corrupted')) for b in blocks[1:] for l in b)
    return Unique(head[0], head[1], rolls, corrupted)
