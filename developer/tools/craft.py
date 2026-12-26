"""Makes src/craft.json, the crafting data of the game with Thai text, and src/areas.json, the names of areas. Run after a game patch:
python tools/craft.py <clone of github.com/repoe-fork/poe2> <clone of github.com/PathOfBuildingCommunity/PathOfBuilding-PoE2>
"""
import json
import pathlib
import re
import subprocess
import sys

REPO, POB = map(pathlib.Path, sys.argv[1:3])
CLASSES = {'Amulet', 'Ring', 'Belt', 'Helmet', 'Body Armour', 'Gloves', 'Boots', 'TowerShield', 'Buckler', 'Focus', 'Targe', 'CrestShield', 'Quiver', 'Jewel',
           'One Hand Sword', 'Two Hand Sword', 'One Hand Axe', 'Two Hand Axe', 'One Hand Mace', 'Two Hand Mace', 'Spear', 'Flail', 'Dagger', 'Claw', 'Bow',
           'Crossbow', 'Warstaff', 'Talisman', 'Wand', 'Staff', 'Sceptre', 'TrapTool'}
TOOLS = re.compile(r'\bOrb\b|^Omen of|Essence|Jawbone$|Rib$|Collarbone$|Cranium$| Iron$| Hide$| Gold$|^Raw Bloodstone$')


def read(name):
    return json.loads((REPO / 'data' / name).read_text(encoding='utf-8'))


def clean(text):
    return re.sub(r'\[(?:[^\]|]*\|)?([^\]]*)\]', r'\1', text or '').strip()


base, thai = read('base_items.json'), read('Thai/base_items.json')
mods, thai_mods = read('mods.json'), read('Thai/mods.json')
art = set(subprocess.run(['git', '-C', str(REPO), 'ls-tree', '-r', '--name-only', 'HEAD', 'data/Art/2DItems'], capture_output=True, text=True).stdout.split('\n'))


def picture(v):
    """Path of the icon in the repository, under data/, or ''."""
    f = ((v['visual_identity'] or {}).get('dds_file') or '').replace('.dds', '.webp')
    return f if 'data/' + f in art else ''


bases = {}
for k, v in base.items():
    if v['item_class'] in CLASSES and v['release_state'] == 'released':
        bases.setdefault(v['name'], {'class': v['item_class'], 'tags': v['tags'], 'art': picture(v)})
known = {t for b in bases.values() for t in b['tags']} | {'kurgal_mod', 'amanamu_mod', 'ulaman_mod'}

essences, wanted = {}, set()
for line in (POB / 'src/Data/Essence.lua').read_text(encoding='utf-8').splitlines():
    m = re.search(r'\["Metadata[^"]*"\] = \{ name = "([^"]+)".*?mods = \{(.*)\}, \}', line)
    if m:
        essences[m[1]] = dict(re.findall(r'\["([^"]+)"\] = "([^"]+)"', m[2]))
        wanted |= set(essences[m[1]].values())

out = {}
for k, v in mods.items():
    shown = k.startswith('EssenceDisplayDefences')     # stands for one of the defence prefixes, by base
    if v['generation_type'] not in ('prefix', 'suffix') and not shown or v['domain'] not in ('item', 'misc', 'desecrated'):
        continue
    spawn = [(w['tag'], w['weight']) for w in v['spawn_weights'] if w['tag'] in known]
    if any(w for _, w in spawn) or k in wanted:
        text = clean(thai_mods[k]['text'])
        if text:
            out[k] = {'t': text, 'e': clean(v['text']), 'p': int(shown or v['generation_type'] == 'prefix'), 'd': v['domain'], 'n': v['name'], 'g': ['DefencesPercent'] if shown else v['groups'], 'l': v['required_level'],
                      'tags': [t for t in v['implicit_tags'] if t != 'unveiled_mod'], 's': spawn}
names = {v['name']: (thai[k]['name'], picture(v)) for k, v in base.items() if v['item_class'] in ('StackableCurrency', 'Omen') and v['release_state'] == 'released' and TOOLS.search(v['name'])}
# names and pictures of everything that the farm and price pages may show
SHOWN = {'StackableCurrency', 'Omen', 'MapFragment', 'TowerAugmentation', 'Map', 'Breachstone', 'ExpeditionLogbook', 'Expedition2Logbooks', 'PinnacleKeyStackable', 'SoulCore', 'Support Skill Gem', 'UltimatumKey'}
for k, v in base.items():
    if v['item_class'] in SHOWN and v['release_state'] == 'released' and picture(v) and v['name'] not in names:
        names[v['name']] = thai[k]['name'], picture(v)
for n, f in (('Freedom of Faith', 'PrecursorTabletRitualUnique1'),):
    f = f'Art/2DItems/Currency/PrecursorTablets/{f}.webp'
    names[n] = n, f if 'data/' + f in art else ''
essences = {n: {c: i for c, i in m.items() if i in out} for n, m in essences.items()}
swap = [v['name'] for v in base.values() if v['name'] in essences and 'Removes a random' in (v['properties']['description'] or '')]
version = (REPO / 'version.txt').read_text().strip() if (REPO / 'version.txt').exists() else ''
data = {'version': version, 'bases': bases, 'mods': out, 'essences': essences, 'names': {n: t for n, (t, _) in names.items()}, 'art': {n: a for n, (_, a) in names.items() if a}, 'swap': sorted(set(swap))}
f = pathlib.Path(__file__).parents[1] / 'src' / 'craft.json'
f.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
areas = {k: v['name'] for k, v in read('Thai/world_areas.json').items() if v['name'] and v['name'] != 'NULL'}
f.with_name('areas.json').write_text(json.dumps(areas, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
english = {k: v['name'] for k, v in read('world_areas.json').items() if k in areas and v['name'] != areas[k]}
f.with_name('areas-en.json').write_text(json.dumps(english, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(version, len(bases), 'bases', len(out), 'mods', len(essences), 'essences', len(names), 'names', f.stat().st_size // 1024, 'KB; essence mods missing', sorted(wanted - set(out)))
