"""Searches for tablets and waystones: one Spec gives the text for the search box of the stash (Thai or English client) and the link to the trade site.

Every piece of text is cut from the modifiers of the game to the shortest part that no other modifier has. Data: maps.json, made by tools/maps.py.
"""
import copy
import json
import pathlib
import re
import unicodedata

import lang
import trade

D = json.loads((pathlib.Path(__file__).parent / 'maps.json').read_text(encoding='utf-8'))
MODS = {m['id']: m for m in D['tablets'] + D['maps']}
KINDS = {'Irradiated Tablet': 'generic', 'Abyss Tablet': 'abyss', 'Breach Tablet': 'breach', 'Delirium Tablet': 'delirium', 'Expedition Tablet': 'expedition', 'Overseer Tablet': 'map_boss', 'Ritual Tablet': 'ritual',
         'Temple Tablet': 'incursion'}
THAI = {'Irradiated Tablet': 'หินอาบรัง', 'Abyss Tablet': 'หินอะบิส', 'Breach Tablet': 'หินบรีช', 'Delirium Tablet': 'หินเดลิ', 'Expedition Tablet': 'หินกองสำ', 'Overseer Tablet': 'หินผู้คุม', 'Ritual Tablet': 'หินพิธี', 'Temple Tablet': 'หินวิหาร'}
# lines at the top of a waystone: (name shown here, words that tell it, guess of its text until a waystone was read, filter of the trade site)
PROPS = {'rarity': ('Item Rarity', ('หายาก', 'ไอเทม'), 'หายากของไอเทม', 'map_iir'), 'pack': ('Pack Size', ('ขนาดกอง',), 'ขนาดกอง', 'map_packsize'),
         'effect': ('Monster Effectiveness', ('ประสิทธิภาพ',), 'ประสิทธิภาพ', None), 'rare': ('Rare Monsters', ('แรร์',), 'มอนสเตอร์แรร์', 'map_rare_monsters'),
         'magic': ('Magic Monsters', ('เมจิก',), 'มอนสเตอร์เมจิก', 'map_magic_monsters'), 'drop': ('Waystone Drop Chance', ('ดรอป',), 'ดรอป', 'map_bonus')}
ENGLISH = {'rarity': ('item', 'rarity'), 'pack': ('pack size',), 'effect': ('effectiveness',), 'rare': ('rare monsters',), 'magic': ('magic monsters',), 'drop': ('drop chance',)}     # words of the English client; its text is the name above
LIMIT = 250


def plain(t):
    return re.sub(r'\s+', ' ', t.replace('\n', ' '))


def pieces(t):
    """Text between the numbers, first those before the first number."""
    return [p.strip() for p in re.split(r'[+-]?\(?-?\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?\))?%?', plain(t)) if p.strip()]


def shortest(text, others, least=7):
    """The shortest part of text that is in none of the others; starts and ends at a whole letter."""
    whole = lambda i: i >= len(text) or not unicodedata.combining(text[i]) and unicodedata.category(text[i]) != 'Mn'
    for n in range(least, len(text) + 1):
        for i in range(len(text) - n + 1):
            p = text[i:i + n]
            if whole(i) and whole(i + n) and p == p.strip() and not re.search(r'[()+%.,|"\\]', p) and all(p not in o for o in others):
                return p
    return None


def key(mod, game='th'):
    """(piece, the number comes after it) for the search box."""
    if game == 'en':
        return english(mod)
    if 'key' not in mod:
        tablet = 'kind' in mod
        others = [plain(m['t']) for m in (D['tablets'] if tablet else D['maps']) if m['id'] != mod['id'] and shape(m['t']) != shape(mod['t'])] + [p[2] for p in PROPS.values()]
        found = pieces(mod['t'])
        first = shortest(found[0], others) if found else None
        rest = next((s for s in (shortest(p, others) for p in found[1:]) if s), None)
        mod['key'] = (first or rest or re.escape(found[0]), bool(first))
    return mod['key']


def english(mod):
    """The same for the English text, where most numbers come first: (piece, the number comes after it)."""
    if 'key-en' not in mod:
        same = D['tablets'] if 'kind' in mod else D['maps']
        others = [plain(m['e']) for m in same if m['id'] != mod['id'] and shape(m['e']) != shape(mod['e'])] + [p[0] for p in PROPS.values()]
        text = plain(mod['e'])
        n = re.search(r'\(?\d', text)
        before, after = (text[:n.start()], text[n.start():]) if n else (text, '')
        behind = next((s for s in (shortest(p, others) for p in pieces(after)) if s), None)
        ahead = shortest(before.strip(' +-'), others) if before.strip(' +-') else None
        first, last = before.strip(' +-'), max(pieces(after), key=len, default='')
        if behind or ahead or not (first and last):
            mod['key-en'] = behind or ahead or re.escape(first or last), not behind and bool(first)
        else:       # neither side is enough: both, with the number at the mark
            mod['key-en'] = re.escape(first) + '.*\0' + re.escape(last), None
    return mod['key-en']


def shape(t):
    return re.sub(r'\d+', '#', t)


def at_least(n):
    """Regular expression for a whole number of n or more, up to 999."""
    n = max(0, int(n))
    if n <= 1:
        return r'\d+'
    s, out = str(n), []
    for i, d in enumerate(s):
        low = int(d) + (i < len(s) - 1)
        if low <= 9:
            out.append(s[:i] + (d if low == 9 and int(d) == 9 else f'[{low}-9]' if low < 9 else '9') + r'\d' * (len(s) - i - 1))
    if len(s) < 3:
        out.append(r'\d{%s}' % ('3' if len(s) == 2 else '2,3'))
    return '(' + '|'.join(dict.fromkeys(out)) + ')'


class Spec:
    def __init__(self, base, must=(), avoid=(), props=None, tier=None, corrupted=None, any=False, also=()):
        """must: [(modifier id, least number or None)]; avoid: [modifier id]; props: {key of PROPS: least}; any: one of must is enough; also: besides must, at least one of these"""
        self.also, self.revives = list(also), None      # revives: at least so many left in the map
        self.base, self.must, self.avoid, self.props, self.tier, self.corrupted, self.any = base, list(must), list(avoid), dict(props or {}), tier, corrupted, any

    @property
    def tablet(self):
        return self.base in KINDS

    def without(self, ids, revives=None):
        """The same search that leaves out these modifiers."""
        new = copy.copy(self)
        new.avoid, new.revives = self.avoid + [i for i in ids if i in MODS and i not in self.avoid], revives
        return new

    def brief(self, labels=None):
        """(text for the search box that fits in it, number of modifiers it has no room for)"""
        new, n = copy.copy(self), len(self.avoid)
        for k in range(n + 1):
            new.avoid = self.avoid[:n - k]
            text = new.regex(labels)
            if len(text) <= LIMIT:
                return text, k
        return text, n

    def regex(self, labels=None, game=None):
        """Text for the search box. labels: {key of PROPS: text on a real waystone}; game: its language"""
        game = game or lang.GAME
        en = game == 'en'
        if self.tablet:
            out = [f'"{self.base if en else THAI[self.base]}"']
        else:
            out = [(f'"Tier {self.tier}\\)"' if en else f'"ระดับ {self.tier}\\)"') if self.tier else '"Waystone \\("' if en else '"นำทาง \\("']
        wanted = []
        for i, low in self.must + self.also:
            piece, before = key(MODS[i], game)
            number = at_least(low) + ('%' if ')%' in MODS[i]['e' if en else 't'] else '') if low else ''
            if before is None:
                wanted.append(piece.replace('\0', number + '.*' if number else ''))
                continue
            wanted.append(piece + ('.*' + number if low and before else '') if before or not en or not low else f'{number}.*{piece}')
        if self.also:
            wanted, more = wanted[:len(self.must)], wanted[len(self.must):]
            out.append('"' + '|'.join(more) + '"')
        if wanted:
            out += ['"' + '|'.join(wanted) + '"'] if self.any else [f'"{w}"' for w in wanted]
        for p, low in self.props.items():
            out.append(f'"{re.escape((labels or {}).get(p) or PROPS[p][0 if en else 2])}.*{at_least(low)}%"')
        if self.avoid:
            out.append('"!' + '|'.join(key(MODS[i], game)[0].replace('\0', '') for i in self.avoid) + '"')
        if self.corrupted is not None:
            word = 'Corrupted' if en else 'มีมลทิน'
            out.append(f'"{word}"' if self.corrupted else f'"!{word}"')
        return ' '.join(out).replace('\\ ', ' ')

    def link(self, league):
        def one(i, low=None):
            m = MODS[i]
            return {'id': m['trade'], **({'value': {'max': -low} if m['neg'] else {'min': low}} if low else {})}
        good = [one(i, low) for i, low in self.must if MODS[i]['trade']]
        groups = [{'type': 'count', 'value': {'min': 1}, 'filters': good}] if self.any and good else [{'type': 'and', 'filters': good}]
        more = [one(i, low) for i, low in self.also if MODS[i]['trade']]
        if more:
            groups.append({'type': 'count', 'value': {'min': 1}, 'filters': more})
        bad = [one(i) for i in self.avoid if MODS[i]['trade']]
        if bad:
            groups.append({'type': 'not', 'filters': bad})
        if self.tablet:     # nobody wants a half used one, at the price of a new one
            groups.append({'type': 'and', 'filters': [trade.unused()]})
        filters = {PROPS[p][3]: low for p, low in self.props.items() if PROPS[p][3]}
        if self.revives:
            filters['map_revives'] = self.revives
        return trade.search(league, self.base if self.tablet or not self.tier else f'Waystone (Tier {self.tier})', groups=groups, maps=filters, corrupted=self.corrupted)

    def missing(self):
        """What the trade site is not asked for, in words."""
        return [MODS[i]['t'] for i in [i for i, _ in self.must] + self.avoid if not MODS[i]['trade']] + [PROPS[p][0] for p in self.props if not PROPS[p][3]]


def choices(base):
    """Modifiers that a base can have."""
    if base in KINDS:
        return [m for m in D['tablets'] if m['kind'] in ('', KINDS[base])]
    return D['maps']


def is_waystone(text):
    return text.lstrip().startswith(('ชนิดไอเทม', 'Item Class:')) and bool(re.search(r'ศิลานำทาง \(ระดับ \d+\)|Waystone \(Tier \d+\)', text))


def learn(text):
    """{key of PROPS: its exact text} from a copied waystone, and all its lines 'text: number %'."""
    out, seen = {}, []
    for l in text.replace('\r', '').split('\n'):
        m = re.match(r'^([^:{]+):\s*\+?(\d+)%', l.strip())
        if m:
            seen.append((m[1].strip(), int(m[2])))
            for p, (_, words, _, _) in PROPS.items():
                if p not in out and (all(w in m[1] for w in words) or all(w in m[1].lower() for w in ENGLISH[p])):
                    out[p] = m[1].strip()
                    break
    return out, seen
