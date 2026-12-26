"""Makes src/tree.json, the passive tree as the program draws it, from Path of Building's own file:
python tree_data.py tree.json      (PathOfBuilding-PoE2/src/TreeData/1_0/tree.json)"""
import json
import math
import pathlib
import sys

t = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'))
radii, angles = t['constants']['orbitRadii'], t['constants']['orbitAnglesByOrbit']
stats, nodes, place = {}, {}, {}
for id, n in t['nodes'].items():
    if n.get('isOnlyImage') or n.get('classesStart') is None and not n.get('group'):
        continue
    g, r, a = t['groups'][n['group'] - 1], radii[n['orbit']], angles[n['orbit']][n['orbitIndex']]
    x, y = g['x'] + math.sin(a) * r, g['y'] - math.cos(a) * r
    kind = 5 if n.get('classesStart') or n.get('isAscendancyStart') else 2 if n.get('isKeystone') else 3 if n.get('isJewelSocket') else 1 if n.get('isNotable') else 0
    place[id] = x, y, a, n, g
    says = [stats.setdefault(s.replace('\n', ' '), len(stats)) for s in n['stats']]
    nodes[id] = [round(x), round(y), kind, n['name'], says, n.get('ascendancyName') or '', 1 if n.get('unlockConstraint') or n.get('isQuestReward') or n.get('variantRequirement') else 0]
lines, seen = [], set()
for id, (x, y, a, n, g) in place.items():
    for c in n['connections']:
        o = str(c['id'])
        if o == id or o not in place or frozenset((id, o)) in seen:
            continue
        x2, y2, a2, n2, g2 = place[o]
        if n.get('ascendancyName') != n2.get('ascendancyName') or n.get('classesStart') or n2.get('classesStart'):
            continue
        seen.add(frozenset((id, o)))
        dx, dy, line = x2 - x, y2 - y, [int(id), int(o)]
        d, k = math.hypot(dx, dy), abs(c['orbit'])
        if k and k < len(radii):
            if 0 < d < 2 * radii[k]:
                p = math.sqrt(radii[k] ** 2 - d * d / 4) * (1 if c['orbit'] > 0 else -1)
                line += [round(x + dx / 2 + p * dy / d), round(y + dy / 2 - p * dx / d)]       # an arc around this point
        elif g is g2 and n['orbit'] == n2['orbit'] and n['orbit']:
            line += [round(g['x']), round(g['y'])]
        lines.append(line)
out = pathlib.Path(__file__).parents[1] / 'src' / 'tree.json'
out.write_text(json.dumps({'tree': t['tree'], 'stats': list(stats), 'nodes': nodes, 'lines': lines}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')
print(len(nodes), 'nodes', len(lines), 'lines', out.stat().st_size, 'bytes')
