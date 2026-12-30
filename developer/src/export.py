"""Everything the log knows as one text, for the player to give to an AI. No window here. No name of a character or account goes in."""
import statistics
import time

import farm
import runs

IDLE = 45       # minutes in one map; more is likely a game left open
SPANS = {'วันนี้': 1, '7 วัน': 7, 'ทั้งหมด': None}


def num(v, places=2):
    return f'{v:.{places}f}'.rstrip('0').rstrip('.') if v else '0'


def since(recs, days):
    """The maps of the last days, today is the first of them"""
    if not days:
        return list(recs)
    t = time.localtime()
    at = time.mktime((t.tm_year, t.tm_mon, t.tm_mday - days + 1, 0, 0, 0, 0, 0, -1))
    return [r for r in recs if r.d['start'] >= at]


def table(names, rows):
    """Lines with | between, the way that takes the fewest letters and that every AI reads"""
    clean = lambda x: str(x).replace('|', '/').replace('\n', ' ')
    return '\n'.join(['|'.join(names), *('|'.join(map(clean, r)) for r in rows)])


def facts(recs):
    """The numbers of several maps, for one line: see FACTS"""
    t = runs.total(recs)
    n, hours, nets = max(1, t.d['count']), t.d['active'] / 3600, [r.net / max(1, r.d['count']) for r in recs]
    return [t.d['count'], num(t.d['time'] / 60 / n, 1), num(t.d['active'] / 60 / n, 1), num(t.cost / n) + ('?' if t.missing else ''), num(t.gain / n), num(t.net / n), num(statistics.median(nets)) if nets else 0,
            num(min(nets, default=0)), num(max(nets, default=0)), f'{sum(x > 0 for x in nets) / max(1, len(nets)):.0%}', num(t.net), num(t.net / hours) if hours > 1 / 12 else '-', num(t.d['gold'] / n, 0), sum(not r.d['loot'] for r in recs), num(sum(x['chaos'] for r in recs for x in r.d['defer'] if x['state'] == 'wait'))]


FACTS = ['maps', 'min_in_map', 'min_with_way_home', 'cost_per_map', 'loot_per_map', 'profit_per_map', 'median_profit', 'worst', 'best', 'maps_with_profit', 'profit_total', 'profit_per_hour', 'gold_per_map', 'maps_without_loot', 'waiting_total']


def by(recs, key):
    out = {}
    for r in recs:
        out.setdefault(key(r), []).append(r)
    return out


def day(t):
    return time.strftime('%Y-%m-%d', time.localtime(t))


def things(its):
    """{name: [count, chaos]} in one cell"""
    return '; '.join(f'{n} x{num(c)}={num(v)}' for n, (c, v) in sorted(its.items(), key=lambda i: -i[1][1]))


def sheet(r):
    """The line of one map"""
    d = r.d
    cost = '; '.join(f'{i} {num(n, 3)}*{num(p, 3) if p is not None else "?"}' for i, n, p in d['cost'] if n)
    more = '; '.join(f'{text}={num(v)}' for text, v in d['extra'])
    defer = '; '.join(f'{x["name"] or "/".join(x["names"])} x{x["count"]}={num(x["chaos"])} {x["state"]}' for x in d['defer'])
    return [time.strftime('%Y-%m-%d %H:%M', time.localtime(d['start'])), d['name'], d['set'] or '-', d['map'], d['count'], num(d['time'] / 60, 1), num(d['active'] / 60, 1), num(r.cost), num(r.gain), num(r.net), num(d['gold'], 0),
            num(d['divine'], 1), things(d['loot']) or '-', cost or '-', things(r.spent) or '-', more or '-', defer or '-']


SHEET = ['start', 'farm', 'set', 'map', 'maps', 'min_in_map', 'min_with_way_home', 'cost', 'loot', 'profit', 'gold', 'divine_price', 'loot_items', 'cost_items', 'orbs_used', 'typed_by_player', 'ritual_deferred']


def report(recs, rates, farms=(), stats=None, kind='', falls=(), stash=None, span='ทั้งหมด', every=True):
    """recs: the maps; rates: {'divine', 'exalted'} in chaos; farms: rows of FARMS; stats: numbers of the player's build, kind: its class; falls: deaths;
    stash: {'days': [(day, chaos)], 'items': [(name, count, chaos)]}; every: with a line for each map"""
    out, all = [], runs.total(recs)
    part = lambda title, text, note='': out.append(f'## {title}\n' + (note + '\n' if note else '') + text)
    first, last = (day(recs[0].d['start']), day(recs[-1].d['start'])) if recs else ('-', '-')
    out.append('# บันทึกการฟาร์ม Path of Exile 2\n'
               'ช่วยวิเคราะห์ข้อมูลฟาร์มของฉันด้านล่าง ตอบเป็นภาษาไทย เข้าใจง่าย และอ้างตัวเลขจากข้อมูลทุกครั้ง\n'
               '1. ฟาร์มและชุดไหนคุ้มที่สุด ทั้งต่อแมพและต่อชั่วโมง ตัดผลจากของแพงชิ้นเดียวออกแล้วยังคุ้มไหม\n'
               '2. อะไรทำให้กำไรหาย: ต้นทุน เวลาในแมพ เวลานอกแมพ หรือการตาย\n'
               '3. ของชนิดไหนทำเงินให้จริง และต้นทุนตัวไหนลดได้\n'
               '4. แมพไหนช้าหรือขาดทุนบ่อย ควรเลี่ยง\n'
               '5. ควรทำอะไรต่อ 3 ข้อ เรียงตามผลที่น่าจะได้ และต้องเล่นอีกกี่แมพถึงจะมั่นใจ\n'
               'ถ้าข้อมูลน้อยไปหรือไม่แน่ใจ ให้บอกตรงๆ อย่าเดา')
    part('วิธีอ่านข้อมูล',
         f'- ช่วง: {span} ({first} ถึง {last}) · ส่งออกเมื่อ {time.strftime("%Y-%m-%d %H:%M")}\n'
         f'- เงินทุกช่องเป็น chaos · ตอนนี้ 1 divine = {num(rates["divine"], 1)} chaos, 1 exalted = {num(rates["exalted"], 3)} chaos\n'
         '- profit = loot - cost · ราคาของคือราคาตลาดตอนที่เก็บได้ ไม่ใช่ราคาที่ขายได้จริง\n'
         '- loot มีเฉพาะของที่มีราคากลาง ไม่รวมของแรร์และของที่โปรแกรมอ่านไม่ออก จึงเป็นค่าขั้นต่ำ\n'
         '- maps_without_loot คือแมพที่ไม่มีของถูกจดเลย อาจลืมกดบันทึกก่อนออกแมพ ไม่ได้แปลว่าไม่ได้ของ\n'
         '- loot รวมของผ่อน Ritual ที่ยังไม่ได้ดึงด้วย ยอดส่วนนั้นอยู่ในช่อง waiting_total ยังไม่ใช่เงินที่ได้จริง ให้ดูกำไรทั้งแบบรวมและไม่รวม\n'
         '- min_with_way_home รวมเวลานอกแมพจนถึงแมพถัดไป · profit_per_hour คิดจากเวลานี้\n'
         '- ทอง (gold) ใช้ในเกมเท่านั้น ไม่รวมในกำไร · เครื่องหมาย ? คือยังไม่มีราคา ต้นทุนจริงสูงกว่านี้\n'
         '- แมพสุดท้ายอาจยังเล่นไม่จบ')
    part('สรุปรวม', table(FACTS, [facts(recs)]))
    idle = [r for r in recs if r.d['time'] / 60 / max(1, r.d['count']) > IDLE]
    if idle:
        part('แมพที่นานผิดปกติ', table(['start', 'farm', 'map', 'min_in_map', 'profit'], [[time.strftime('%Y-%m-%d %H:%M', time.localtime(r.d['start'])), r.d['name'], r.d['map'], num(r.d['time'] / 60, 0), num(r.net)] for r in idle]),
             'น่าจะเปิดเกมทิ้งไว้ ทำให้เวลาและกำไรต่อชั่วโมงเพี้ยน ให้ตัดออกก่อนคิดเรื่องเวลา')
    part('แยกตามฟาร์มและชุด', table(['farm', 'set', *FACTS], [[n, s or '-', *facts(rs)] for (n, s), rs in sorted(by(recs, lambda r: (r.d['name'], r.d['set'])).items(), key=lambda i: -runs.total(i[1]).net)]),
         'ฟาร์ม "เล่นทั่วไป" คือแมพที่ไม่ได้กดเริ่มฟาร์ม จึงมักไม่มีต้นทุน อย่าเทียบกำไรกับฟาร์มอื่นตรงๆ')
    part('แยกตามวัน', table(['day', *FACTS], [[d, *facts(rs)] for d, rs in by(recs, lambda r: day(r.d['start'])).items()]))
    part('แยกตามแมพ', table(['map', *FACTS], [[m, *facts(rs)] for m, rs in sorted(by(recs, lambda r: r.d['map']).items(), key=lambda i: -len(i[1]))]))
    loot = sorted(all.d['loot'].items(), key=lambda i: -i[1][1])
    worth = sum(v for _, v in all.d['loot'].values()) or 1
    part('ของที่เก็บได้ทั้งหมด', table(['item', 'count', 'chaos_total', 'share', 'in_maps'], [[n, num(c), num(v), f'{v / worth:.1%}', sum(n in r.d['loot'] for r in recs)] for n, (c, v) in loot]) if loot else '-', 'ไม่รวมของผ่อน')
    waits = [(r, x) for r in recs for x in r.d['defer'] if x['state'] == 'wait']
    if waits:
        part('ของผ่อน Ritual ที่ยังไม่ได้ดึง', table(['deferred_on', 'item', 'count', 'chaos_total'], [[day(r.d['start']), x['name'] or '/'.join(x['names']) or '?', x['count'], num(x['chaos'])] for r, x in sorted(waits, key=lambda i: -i[1]['chaos'])]), 'นับในกำไรแล้ว แต่ยังต้องกลับไปดึงและขาย')
    paid = [[i, num(n * all.d['count']), num(p, 3) if p is not None else '?', num(n * all.d['count'] * p) if p is not None else '?'] for i, n, p in all.d['cost'] if n] + [[f'{n} (ใช้ในแมพ)', num(c), num(v / c if c else 0, 3), num(v)] for n, (c, v) in all.d['used'].items()]
    part('ต้นทุนทั้งหมด', table(['item', 'count', 'chaos_each', 'chaos_total'], paid) if paid else '-')
    if farms:
        part('ฟาร์มที่เลือกได้ตอนนี้', table(FARMS, farms), 'ต้นทุนต่อแมพของแต่ละชุดตามราคาวันนี้ และกำไรที่คนทำไกด์วัดได้ (มักสูงกว่าที่คนทั่วไปทำได้)')
    if stats:
        part('build ของฉัน', (f'class: {kind}\n' if kind else '') + '\n'.join(f'{k}: {num(v, 1)}' for k, v in stats.items() if isinstance(v, (int, float))))
    if falls:
        part('การตายที่บันทึกไว้', table(['time', 'map', 'farm', 'damage', 'seconds', 'hits', 'damage_by_type', 'mitigated'], [
            [time.strftime('%Y-%m-%d %H:%M', time.localtime(d['time'])), d.get('map') or '-', d.get('farm') or '-', d['total'] or sum(d['took'].values()), d['sec'] if d['sec'] is not None else '-', d['hits'] or '-',
             '; '.join(f'{k}={v}' for k, v in d['took'].items()) or '-', '; '.join(f'{k}={v:.0%}' for k, v in d['cut'].items()) or '-'] for d in falls]))
    if stash and stash['items']:
        part('มูลค่าคลัง', table(['day', 'chaos'], [[d, num(v)] for d, v in stash['days']]) + '\n\n' + table(['item', 'count', 'chaos_total'], [[n, num(c), num(v)] for n, c, v in stash['items'][:40]]), 'เฉพาะแท็บที่เคยอ่าน ของแพงสุด 40 อย่าง')
    if every:
        part('รายแมพ', table(SHEET, map(sheet, recs)), 'loot_items = ชื่อ x จำนวน = chaos รวม · cost_items = ชื่อ จำนวนต่อแมพ * chaos ต่อชิ้น')
    return '\n\n'.join(out) + '\n'


FARMS = ['farm', 'difficulty_1_to_5', 'guide_divine_per_hour', *('cost_' + x for x in ('cheap', 'medium', 'expensive'))]


def choices(page):
    """Rows of FARMS, from the farm page"""
    def cost(c, level):
        _, each, missing = page.costs(c, 1, level)
        return (num(each) + ('?' if missing else '')) if each or not missing else '?'
    return [[farm.named(c.key, page.kind(c)), c.hard or '-', c.rate or '-', *(cost(c, l) for l in farm.LEVELS)] for c in farm.CONTENTS]
