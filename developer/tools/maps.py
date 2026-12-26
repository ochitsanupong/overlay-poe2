"""Makes src/maps.json: modifiers of tablets and waystones with their Thai text and number on the trade site. After a game patch:
python tools/maps.py <clone of github.com/repoe-fork/poe2> <clone of github.com/Kvan7/Exiled-Exchange-2>
"""
import json
import pathlib
import re
import sys

REPO, EE2 = map(pathlib.Path, sys.argv[1:3])
NUM = r'[+-]?\(?-?\d+(?:\.\d+)?(?:-\d+(?:\.\d+)?\))?'
REWARD = re.compile(r'Waystones found in Area|more Effectiveness|more Rarity of Items|more Pack size|more Magic and Rare|Rare Monsters have .*Modif|chance to have an additional', re.I)


def clean(s):
    return re.sub(r'\[(?:[^\]|]*\|)?([^\]]*)\]', r'\1', s or '').strip()


def shape(s):
    s = re.sub(r'\s*\([^()]*\bvalue\b[^()]*\)', '', s)
    s = re.sub(NUM, '#', s).lower().replace(' in map', '').replace(' in area', '').replace('areas ', 'map ').replace('area ', 'map ')
    return re.sub(r'[^a-z#%]', '', s)


trade = {}
for l in open(EE2 / 'renderer/public/data/en/stats.ndjson', encoding='utf-8'):
    row = json.loads(l)
    for r in [row] if 'ref' in row else row['stats']:
        ids = ((r.get('trade') or {}).get('ids') or {}).get('explicit')
        if ids:
            for m in [{'string': r['ref']}] + r['matchers']:
                trade.setdefault(shape(m['string']), []).append((ids[0], bool(m.get('negate')), m.get('value'), (row.get('resolve') or {}).get('test')))
en, th = (json.loads((REPO / f / 'mods.json').read_text(encoding='utf-8')) for f in ('data', 'data/Thai'))


def number(text, boss=False):
    """(id on the trade site, value there is negative) of one English line."""
    s = shape(text)
    for t in (s, s.replace('anadditional', '#additional'), s.replace('#additional', 'anadditional')):
        for i, neg, value, test in trade.get(t, []):
            if test and 'Overseer Tablet' in test and (test[0] == 'Overseer Tablet') and not boss:
                continue
            return i, neg
    return None, False


tablets, maps, lost = [], {}, []
for k, m in en.items():
    if m['generation_type'] not in ('prefix', 'suffix') or not any(w['weight'] for w in m['spawn_weights']):
        continue
    e, t = clean(m['text']), clean(th[k]['text'])
    if m['domain'] == 'tablet':
        tag = next(w['tag'] for w in m['spawn_weights'] if w['weight'])
        kind = '' if tag == 'default' else tag.replace('tower_augment_', '')
        i, neg = number(e, kind == 'map_boss')
        if not i:
            red = e.replace('reduced', 'increased')
            i, neg = number(red)
            neg = neg or red != e
        r = [tuple(sorted(map(float, x))) for x in re.findall(r'\((\d+(?:\.\d+)?)-(\d+(?:\.\d+)?)\)', e)]
        i = i or {'TowerAdditionalEssence1': 'explicit.stat_395808938'}.get(k)      # the text is shared with another number
        tablets.append({'id': k, 'kind': kind, 't': t, 'e': e, 'p': m['generation_type'][0], 'range': r[0] if r else None, 'trade': i, 'neg': neg})
        if not i:
            lost.append(e)
    elif m['domain'] == 'area' and any(w['weight'] and ('map' in w['tag'] or w['tag'] == 'default') for w in m['spawn_weights']):
        el, tl = e.split('\n'), t.split('\n')
        if len(el) != len(tl):
            continue
        for a, b in zip(el, tl):
            if REWARD.search(a):
                continue
            s = shape(a)
            if s not in maps:
                i, neg = number(a)
                maps[s] = {'id': k if k not in {m['id'] for m in maps.values()} else k + '+', 't': b.strip(), 'e': a.strip(), 'p': m['generation_type'][0], 'trade': i, 'neg': neg}
                if not i:
                    lost.append('MAP ' + a)
out = {'tablets': tablets, 'maps': list(maps.values())}
f = pathlib.Path(__file__).parents[1] / 'src' / 'maps.json'
f.write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(len(tablets), 'tablet modifiers', len(maps), 'waystone modifiers; without a number on the trade site:', len(lost))
if '-v' in sys.argv:
    print(*lost, sep='\n')
    for m in maps.values():
        print(m['p'], m['t'], '|', m['e'], '|', m['trade'], m['neg'])
