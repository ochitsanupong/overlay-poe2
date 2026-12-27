"""Makes src/rolls.json: {line of a modifier without numbers, Thai and English: [numbers of it on the trade site, value there is negative]}. After a game patch:
python tools/rolls.py <data/mods.json> <data/Thai/mods.json> of github.com/repoe-fork/poe2 <renderer/public/data/en/stats.ndjson of github.com/Kvan7/Exiled-Exchange-2>
"""
import json
import pathlib
import re
import sys

SRC = pathlib.Path(__file__).parents[1] / 'src'
sys.path.insert(0, str(SRC))
from rolls import shape  # noqa: E402

en, th = (json.loads(pathlib.Path(p).read_text(encoding='utf-8')) for p in sys.argv[1:3])
clean = lambda s: re.sub(r'\[(?:[^\]|]*\|)?([^\]]*)\]', r'\1', s or '')
trade = {}
for l in open(sys.argv[3], encoding='utf-8'):
    row = json.loads(l)
    for r in row.get('stats', [row]):
        ids = ((r.get('trade') or {}).get('ids') or {}).get('explicit')
        for m in r.get('matchers', []) if ids else ():
            if '\n' not in m['string'] and '#' in m['string']:
                was = trade.setdefault(re.sub(r'\s+', '', re.sub(r'[+-]?#', '#', m['string'])).lower(), [[], bool(m.get('negate'))])
                was[0] += [i for i in ids if i not in was[0]]
out, lost = {}, set()
for k, m in en.items():
    if m['domain'] in ('area', 'atlas', 'monster', 'tablet', 'chest') or not m['text'] or not re.search(r'\d', m['text']):
        continue
    a, b = clean(m['text']).split('\n'), clean(th.get(k, {}).get('text')).split('\n')
    for i, line in enumerate(a):
        if not re.search(r'\(-?\d+(?:\.\d+)?-', line):
            continue
        got = trade.get(shape(line))
        if not got:
            if m['generation_type'] == 'unique':
                lost.add(line)
            continue
        for s in {shape(line)} | ({shape(b[i])} if len(a) == len(b) else set()):
            was = out.setdefault(s, [[], got[1]])
            was[0] += [x for x in got[0] if x not in was[0]]
(SRC / 'rolls.json').write_text(json.dumps(out, ensure_ascii=False, separators=(',', ':')), encoding='utf-8', newline='\n')
print(len(out), 'texts;', len(lost), 'unique lines without a number', *sorted(lost)[:15], sep='\n')
