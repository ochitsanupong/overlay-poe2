"""What to farm: what the market pays for the drops of each content now, what players measured, and what you got yourself.

Drop chances are not published, so nothing here is computed from them. The figures of players are from guides, with their date.
"""
import json
import math
import re
import time
from urllib.parse import quote

import prices
import trade
from mapper import Spec

SOURCE, SOURCE_DATE = 'farmofexile.com, conquestcapped.com', '31 ธ.ค. 2026'
READ = time.mktime((2026, 12, 31, 12, 0, 0, 0, 0, -1))      # the guides were read then; a season moves on
STALE = 21 * 86400
EXTRA = 'Currency', 'Runes', 'SoulCores', 'Idols'     # more lists for the page of price guesses
LIVE = 'https://farmofexile.com/poe2/strategies'
# poe.ninja files these under Ritual, but they come from the Abyss
ABYSS = {'Omen of Abyssal Echoes', 'Omen of Light', 'Omen of the Sovereign', 'Omen of the Liege', 'Omen of the Blackblooded', 'Omen of Putrefaction', 'Omen of Sinistral Necromancy', 'Omen of Dextral Necromancy'}


class Content:
    """rate: divines an hour after costs, cost: divines a run, hard: 1 to 5 (chance to die); None when nobody measured it. tier: of a guide."""

    def __init__(self, key, name, kinds, tier, how, rate=None, cost=None, hard=None, run=''):
        self.key, self.name, self.kinds, self.tier, self.how = key, name, kinds, tier, how
        self.rate, self.cost, self.hard, self.run = rate, cost, hard, run


CONTENTS = (
    Content('normal', 'แมพปกติ', (), None, 'วิ่งแมพธรรมดา ไม่เน้น content ไหน ใช้เทียบว่าฟาร์มอื่นคุ้มกว่าจริงไหม', None, None, 1),
    Content('expedition', 'Expedition', ('Expedition',), 'S', 'ไป Grand Expedition ด้วย Logbook เปิดหีบเงินตราให้ครบ สู้เฉพาะ Remnant ที่คุ้ม แบบลงทุนน้อยใช้แค่ Orb of Alchemy กับแมพ แบบเต็มใช้แมพ 8 ม็อดกับแท็บเล็ต 3 แผ่น', 55, .6, 4, 'Grand Expedition แบบเต็ม'),
    Content('ritual', 'Ritual', ('Ritual',), 'S', 'ใช้ Head of the King ต่อแมพ Ritual เป็นสาย เก็บบรรณาการไปแลก Omen ของแพงแต่เงินไม่พอให้จองไว้ก่อน แท็บเล็ตคือต้นทุนก้อนใหญ่สุด', 31, .8, 4, 'ต่อสายด้วย Head of the King'),
    Content('abyss', 'Abyss', ('Abyss',), 'B', 'แท็บเล็ต Abyss ถูกๆ เคลียร์รอยแยกให้หมดแล้วลง Abyssal Depths ทุกครั้ง เริ่มง่ายที่สุด แต่กำไรขึ้นกับ Omen of Light (ราว 20 แมพต่อชิ้น) จับคู่กับ Delirium หรือวิ่งบอสจะดีกว่า', 12, .1, 3, 'เฉลี่ยระยะยาว'),
    Content('boss', 'บอส / Fragment', ('Fragments', 'LineageSupportGems'), 'S', 'วิ่งข้าม Atlas ฆ่าแค่บอสแล้วออก แวะ Citadel, ปราสาท, Crux ของ King in the Mists และ Breach Stronghold ใส่แท็บเล็ต Abyss ถูกๆ ในแมพทางผ่าน ต้องวิ่งไวและดาเมจเป้าเดี่ยวดี', 21, .1, 4, 'วิ่งบอส + Abyss บิลด์ทั่วไป'),
    Content('essence', 'Essence', ('Essences',), None, 'เก็บ Essence ระหว่างไล่แมพตามปกติ ใช้ Vaal Orb กับกลุ่มที่ไม่ดี ที่เหลือขาย เหมาะทำคู่กับการเปิด Atlas', 9, .04, 2, 'ทำระหว่างเปิด Atlas'),
    Content('breach', 'Breach', ('Breach',), 'A', 'ใช้ Breachstone เปิดพื้นที่ Breach แล้วเข้า Hive Colony ลุ้น Breachlord Sac หรือวิ่งแมพเมืองด้วยแท็บเล็ตถูกๆ เอา Wombgift กับ Catalyst เหมาะกับบิลด์เคลียร์ไว', 29.5, .06, 4, 'Breach Hive'),
    Content('delirium', 'Delirium', ('Delirium',), 'A', 'แท็บเล็ต Delirium 1 แผ่นคู่กับ Abyss 2 แผ่น Splinter กับ Liquid Emotion จ่ายค่าแมพ ส่วนกำไรก้อนใหญ่มาจาก Abyssal Depths คนที่จดไว้ได้ราว 200 div ใน 70 แมพ', None, .1, 4, 'คู่กับ Abyss'),
    Content('temple', 'วิหาร Atziri', (), 'B', 'ใช้แท็บเล็ต Temple เก็บคริสตัลจากสัญญาณไฟวาล์ แล้ววางห้องเป็นทางตรงไปหา Architect กับ Atziri แทบไม่ต้องลงทุน เหมาะทำเสริมกับฟาร์มอื่น', None, .1, 3),
    Content('conquerors', 'ปราสาท Conquerors', ('Forgemarks',), 'S', 'ทำสงครามในแมพ T15 ให้ได้ Beckon Warlord แล้วตีปราสาทเริ่มต้น เอา Signet กับ Forgemark ไปขาย ก่อนแพตช์ 1.0.1 มีคนวัดได้ราว 34 div/ชม. แต่ตอนนี้หลายคนบอกว่า Beckon Warlord โผล่น้อยลง', None, .1, 4),
)
CONTENT = {c.key: c for c in CONTENTS}
AUTO = Content('auto', 'เล่นทั่วไป', (), None, 'บันทึกเองทุกแมพที่ไม่ได้กดเริ่มฟาร์มไว้')     # not in the list: what goes on while no farm was started
# {content: (who it suits, preparation, steps, what to sell (names as on the price site), what goes wrong, link)}, in short from the guides linked
GUIDES = {
    'normal': ('ทุกบิลด์ และคนที่อยากมีฐานไว้เทียบกับฟาร์มอื่น',
        ('ใช้ Waystone T15 เพราะเงินตราขั้น Greater และ Perfect ไม่ดรอปในแมพที่ต่ำกว่า', 'แมพ 3-5 ม็อดใส่แท็บเล็ตได้ 2 แผ่น ต้องครบ 6 ม็อดถึงใส่ได้ 3 แผ่น', 'ม็อดแมพที่ดี: Item Rarity กับ Monster Effectiveness',
         'ใส่ Item Rarity บนตัวให้มากเท่าที่บิลด์ยังไหว ราว 100% กำลังดี', 'Atlas: เน้นมอนสเตอร์แรร์ กับ Item Rarity'),
        ('ชุดถูก: ใช้ Orb of Alchemy กับแมพแล้ววิ่งเลย ไม่ต้องใส่แท็บเล็ต', 'เปิดหีบเงินตราทุกใบในแมพ', 'ชุดกลาง: แมพ 5 ม็อด + Irradiated Tablet 2 แผ่น', 'ชุดแพง: แมพ 6 ม็อด Item Rarity สูง + Irradiated 3 แผ่น เน้นเงินตราดรอป', 'ฆ่ามอนสเตอร์แรร์ให้ครบทุกตัวก่อนออกจากแมพ'),
        ('Divine Orb', 'Perfect Exalted Orb', 'Greater Exalted Orb', 'Chaos Orb'), ('แมพ 6 ม็อดตายครั้งเดียวจบ บิลด์ยังไม่แข็งให้หยุดที่ 5 ม็อด', 'ยังไม่มีคนวัดกำไรต่อชั่วโมงไว้ ให้ดูตัวเลขของคุณเองในประวัติ'), 'https://www.aoeah.com/news/4955--poe-2-10-atlas-tree--map-farming-strategies-conquerors-of-wraeclast'),
    'expedition': ('บิลด์แข็งที่เล่นแมพม็อดหนัก ๆ สบายแล้ว คนที่วัดตัวเลข (67 แมพ) ใส่ Item Rarity 127% ถ้ามีน้อยกว่าจะได้น้อยลง',
        ('ทำภารกิจ Expedition และเก็บ Expedition Logbook ไว้หลายเล่ม', 'Atlas Master: Doryani เลือก Evolutionary Pressure, Improved Calibration, Volatile Connection, Stitch the Flesh', 'Waystone T15 แบบ 8 ม็อด เน้น Monster Effectiveness กับ Item Rarity', 'แมพหลัก: Irradiated Tablet 3 แผ่น แผ่นหนึ่งมีม็อดสุ่มเพิ่ม ที่เหลือเน้น Effectiveness, มอนสเตอร์แรร์ และ Item Rarity แมพทางผ่านใช้แผ่นถูกกว่า', 'Liquid Verisium ไว้สุ่ม Remnant ที่มีแค่ 3 ช่อง', 'ทุนน้อย: เริ่มจากแมพ T15 ที่ใช้ Orb of Alchemy แล้ววิ่งเปิดหีบเงินตราอย่างเดียวก่อน'),
        ('เปิด Logbook แล้วเดินทางไปยัง Grand Expedition ที่มันชี้', 'ระหว่างทางใช้แมพทางผ่านกับแท็บเล็ตถูก เก็บของแพงไว้ใช้แมพหลัก', 'ในแมพหลัก เปิดหีบเงินตราสีเหลืองให้ครบก่อน', 'ดูช่องของ Verisium Remnant ทุกอัน อันที่มี 3 ช่องให้สุ่มใหม่', 'สู้เฉพาะ Remnant ที่รางวัลคุ้มกับความเสี่ยง แล้วไปแมพถัดไป'),
        ('Divine Orb', 'Perfect Exalted Orb', 'Perfect Flux', 'Chaos Orb', 'Perfect Chaos Orb'), ('ต่อ Remnant ยาวเกินไปแล้วตาย เสียทั้งสาย', 'ใช้แท็บเล็ตแพงกับแมพทางผ่าน เพราะแท็บเล็ตคือต้นทุนก้อนใหญ่สุด', 'เล่นในเมืองที่มีหมอก Delirium ได้มากสุด (60 div/ชม. ขึ้นไป) แต่ต้องเกียร์ระดับหลายร้อย div'), 'https://farmofexile.com/poe2/article/juiced-grand-expedition-farm'),
    'ritual': ('บิลด์ที่เคลียร์แมพ T16 แบบมีมลทินได้สบาย และฆ่าบอสหลายตัวติดกันได้',
        ('ทำภารกิจสาย Ritual ให้จบก่อน', 'Head of the King 1 หัว (ราว 2.5 div) ได้จาก King in the Mists หรือซื้อ', 'Atlas Master: Jado เลือก Partial Translations (แท็บเล็ตแรงขึ้น 0-40%), Unexpected Missions และ Long Days', 'ทุกแบบเริ่มจากแท็บเล็ต Freedom of Faith', 'หา Omen: แผ่นโอกาส Omen 50% ขึ้นไป + สุ่มถูกลง และแผ่นโอกาส Omen + บรรณาการ', 'จองฟรี: แผ่นลดค่าจอง 25% ขึ้นไป 2 แผ่น คู่กับ Patient Devotion บน Atlas', 'Waystone ใส่ Vaal แล้ว เน้น Pack Size 20% ขึ้นไป พื้นที่เลเวล 79 ขึ้นไปถึงได้ Omen หายากสุด'),
        ('ใส่ Head of the King ที่จุด Ritual บน Atlas วางเส้นทาง 5 แมพ (6 แมพถ้าเปิด Ongoing Chants)', 'ถอดใส่ใหม่เพื่อสุ่มเส้นทาง จนได้ลดค่าสุ่มใหม่และเพิ่มบรรณาการ', 'เก็บแท็บเล็ตกับแมพดีสุดไว้แมพท้ายสาย', 'ทำแท่นที่มีบอสหรือวงศิลาอัญเชิญก่อน แล้วเคลียร์ให้ครบทุกวง ข้ามแท่นคือทิ้งกำไร', 'ที่แท่น: จอง Omen และของที่ขายได้ทุกชิ้น สุ่มใหม่จนหมด แล้วค่อยซื้อหรือจองข้ามไปแมพหน้า'),
        ('Omen of Chance', 'Omen of Sinistral Annulment', 'Omen of Dextral Annulment', 'Omen of Whittling'), ('โดน Heavy Stun แล้วเสียทั้งแมพ', 'เหลือบรรณาการไว้อย่างน้อย 2,000 สำหรับจอง', 'ดวงแกว่งมาก ดูผลหลังครบ 2 สายเต็ม อย่าเพิ่งตัดสินจากไม่กี่แมพ'), 'https://conquestcapped.com/guides/path-of-exile-2/ritual-farming/'),
    'abyss': ('คนเริ่มฟาร์ม ทุนน้อย หรือบิลด์เคลียร์ไว ตั้งค่าง่ายที่สุดในกลุ่มกำไรสูง',
        ('Abyss Tablet 3 แผ่นต่อแมพ แผ่นถูกก็ได้ เพราะที่มีผลกับ Depths คือจำนวนแผ่น ไม่ใช่ม็อดบนแผ่น', 'Waystone 6 ม็อด Monster Effectiveness ราว 30% กับ Item Rarity ราว 30% มีผลใน Depths ด้วย', 'Atlas Master: Doryani กับโนด Close to the Surface ถ้าใช้แท็บเล็ตถูก', 'เลือกฝ่ายที่ Balance of Power: Ulaman ได้ Omen กับหีบเงินตรา, Amanamu ได้ Kulemak’s Invitation (กำไรเฉลี่ยเท่ากัน), Kurgal ข้ามไป'),
        ('ใส่แท็บเล็ต 3 แผ่นแล้วเข้าแมพ', 'เคลียร์ Abyss บนพื้นให้หมด', 'มีทางลงเมื่อไหร่ให้ลงทุกครั้ง Omen ส่วนใหญ่มาจาก Depths ฆ่าแรร์ตัวสุดท้ายให้ได้', 'สาย Amanamu: ฆ่าบอสท้าย Lightless Void หรือ Dark Domain เอาบัตรเชิญ แล้วขาย (ราว 2.8 div) ถ้าไม่ตีเอง', 'บิลด์แข็งแล้ว: เปลี่ยน 1 แผ่นเป็น Delirium เคลียร์หมอกก่อนแล้วค่อยลง Depths'),
        ('Omen of Light', 'Omen of Abyssal Echoes', 'Ancient Jawbone', 'Ancient Rib'), ('Omen of Light ราว 20 แมพต่อชิ้น ให้ดูผลที่ 50 แมพ ไม่ใช่ 10', 'อย่าจ่ายแพงให้แท็บเล็ตโอกาสเจอ Depths ได้เพิ่มแค่ 1-2 ครั้งใน 20 แมพ', 'เช็ก loot filter ว่าไม่ได้ซ่อน Omen'), 'https://conquestcapped.com/guides/path-of-exile-2/abyss-farming/'),
    'breach': ('บิลด์เคลียร์ไวมาก และรับมือ Tul กับ Esh ได้ เหมาะกับคนที่ยังมี Atlas ให้สำรวจอีกเยอะ',
        ('Breachstone ไว้เปิดพื้นที่ Breach บน Atlas (ราว 1 div)', 'Atlas Master: Doryani เลือก Evolutionary Pressure กับ Improved Calibration ตายบ่อยใส่ Stitch the Flesh ไม่ตายแล้วเปลี่ยนเป็น Volatile Connection', 'แท็บเล็ต: Hiveblood 1 แผ่น Wombgift 2 แผ่น (54% ขึ้นไป) ทุนน้อยเอา 40% ก็พอ', 'บิลด์ไวมาก: ใช้แผ่น "มอนสเตอร์แรร์เพิ่ม 2 ตัวเมื่อรักษาเสถียรภาพ" แทน', 'Waystone T15 ครบ 6 ม็อด เน้น Monster Effectiveness ก่อน แล้ว Item Rarity ใช้แค่ Alchemy กับ Exalted ก็พอ'),
        ('มีพื้นที่ Breach: ใช้ Breachstone เปิดแล้วตรงไป Hive Colony ฆ่า Tul กับ Esh ลุ้น Breachlord Sac', 'ไม่มี: วิ่งแมพเมือง ทำ Unstable Breach ให้ครบ แรร์ท้ายรอบคือกำไร', 'เคลียร์รอบนอกก่อน แล้วค่อยเข้ากลาง', 'เก็บ Hiveblood, Wombgift, เงินตรา และ Essence', 'ฟัก Wombgift แล้วขาย Catalyst เป็นกอง Wombgift เลเวลสูงเช็กราคาก่อนฟัก'),
        ('Breachlord Sac', 'Divine Orb', 'Chaos Orb', 'Perfect Exalted Orb'), ('Hiveblood เก็บได้สูงสุด 100,000 ใช้ก่อนเต็ม', 'ใส่ Hiveblood ทุกแผ่นไม่คุ้ม จะเหลือ Hiveblood แต่ขาด Wombgift', 'การป้องกันรังทำให้ช้า ถ้าเคลียร์ไม่ไวกำไรต่อชั่วโมงจะตกมาก'), 'https://farmofexile.com/poe2/article/breach-hive-farm'),
    'essence': ('ตัวละครใหม่หรือทุนแทบไม่มี ทำไปพร้อมกับไล่แมพ T1 ถึง T15',
        ('Atlas: Overlord’s Domain (แมพบอสใหญ่ได้ Essence เพิ่ม) และโนดเพิ่มโอกาส 300%', 'แท็บเล็ตที่มีม็อด "แมพมี Essence เพิ่ม 1 กลุ่ม" ให้ครบทุกแมพ', 'Waystone: Transmute → Augment → Regal ให้ได้ 3 ม็อด ก็พอ', 'Vaal Orb และ Exalted Orb จำนวนหนึ่ง'),
        ('เข้าแมพ หา Essence ให้ครบก่อนตีบอส', 'กลุ่มที่ดี: ใช้ Exalted Orb เพื่อเพิ่ม Essence อีกชนิด', 'กลุ่มที่ไม่ดี (เช่น Ice, Flames): ใช้ Vaal Orb ลุ้นเปลี่ยน', 'ของเหลือที่ไม่อยากได้: รวม 3 เป็น 1 ที่โต๊ะ', 'เช็คราคาก่อนขายทุกครั้ง เพราะแต่ละชนิดต่างกันมาก'),
        ('Perfect Essence of Battle', 'Perfect Essence of Command', 'Perfect Essence of Sorcery', 'Essence of Horror'), ('รายได้ส่วนใหญ่ที่วัดได้มาจาก Divine ที่ดรอปเอง จึงขึ้นกับดวงมาก', 'แพตช์ 1.0.1: Sanguar Essence มอนสเตอร์แรงขึ้นแต่ของดีขึ้น มีชนิดใหม่ 2 แบบ เช็กราคาก่อนขาย'), 'https://farmofexile.com/poe2/article/essence-farming-while-progressing-the-atlas'),
    'boss': ('บิลด์ดาเมจเป้าเดี่ยวสูง ค่าต้านทานเต็ม และตายน้อย',
        ('ทำเนื้อเรื่อง Fortress และ Atlas หลักให้จบ เพื่อให้ Citadel โผล่', 'Atlas Master: Doryani เลือก Hidden Patterns, Head of the Snake (เผย Citadel) และ Stitch the Flesh', 'พก An Audience with the King กับ Breachstone 1-2 ก้อนไว้ในกระเป๋า ถ้าอยู่ใน Stash จะไม่เห็น Crux กับ Stronghold', 'แมพทางผ่านใช้ Waystone ธรรมดากับแท็บเล็ต Abyss ถูกๆ'),
        ('เลือกทิศเดียวแล้วไปเรื่อยๆ แวะ Precursor Tower ทุกจุด อย่าย้อนกลับ', 'วิ่งแมพทางผ่าน ฆ่าแค่บอส ไม่เกินราว 2 นาทีต่อแมพ', 'แวะ Citadel, ปราสาท, Crux (King in the Mists กำไรราว 2 div ต่อตัว) และ Breach Stronghold', 'ใช้ Waystone ดีสุดกับ Citadel และ Halls เท่านั้น', 'ขาย Fragment ทันที หรือรวมครบชุดถ้าราคาชุดดีกว่า'),
        ('Breachlord Sac', 'Ancient Crisis Fragment', 'Weathered Crisis Fragment', 'Head of the King', 'Origin Spark'), ('ตายครั้งเดียวจบ: Patriarch/Matriarch Halls, Jade Isles, Sacred Reservoir, Derelict Mansion, Sealed Vault', 'ตี Arbiter of Ash กับ Raven Trickster เพื่อกำไรขาดทุน ขายกุญแจแทน', 'ได้ EXP น้อยเพราะข้ามมอนสเตอร์ อัปเลเวลที่อื่นก่อน'), 'https://conquestcapped.com/guides/path-of-exile-2/boss-rush-farming/'),
    'delirium': ('บิลด์ที่แข็งพอจะดันหมอกลึก ๆ ได้โดยไม่ช้าลง',
        ('แท็บเล็ต: Delirium 1 แผ่น (Splinter) + Abyss 2 แผ่น ใส่ Delirium 3 แผ่นแล้ว content อื่นจะไม่โผล่', 'ต้องมีโนด "Is this about me... or you?" ไม่งั้น Splinter ไม่ดรอป และแมพต้องเลเวล 75 ขึ้นไป', 'อย่าเอาโนด "I know your childhood fears..." มันเปลี่ยน Emotion เป็นแบบ Ancient', 'Atlas Master: Hilda ถ้าใส่แท็บเล็ตหลายชนิด หรือ Doryani ถ้าเล่นในแนวหมอก'),
        ('เปิดกระจก เคลียร์หมอกก่อนมันจาง แล้วค่อยลง Abyssal Depths', 'อย่าหยุดกลางหมอก ออกนอกหมอกราว 5 วินาทีคือจบ', 'แบบลงทุน: เรียก Grand Mirror ด้วยแท็บเล็ตถูก แล้วดันแนวหมอกถึง 200%', 'ใช้แมพและแท็บเล็ตดีสุดตอนหมอก 200% เท่านั้น', 'ครบ 300 Splinter ขายเป็น Simulacrum ได้ราว 10 div'),
        ('Omen of Light', 'Concentrated Liquid Isolation', 'Potent Liquid Ferocity', 'Concentrated Liquid Suffering'), ('แรร์ในหมอกอันตราย ตัวละครใหม่ยังไม่ควรเล่น', 'ยังไม่มีคนวัดกำไรต่อชั่วโมงใน 1.0 มีแค่ 200 div ใน 70 แมพ ที่ได้ Omen of Light 4 ชิ้น'), 'https://conquestcapped.com/guides/path-of-exile-2/delirium-farming/'),
    'conquerors': ('บิลด์ที่ตีบอสไว มีทองและเสบียงพอเลี้ยงกองทัพ',
        ('ทำภารกิจ The Sovereign of Silas ให้จบ', 'เสบียง: สงคราม T15 ใช้ราว 3,500 หีบเสบียงใน T15 ให้ 1,100-3,000', 'Irradiated Tablet 3 แผ่น จำนวน Waystone 30-40% แมพดาบไขว้ติดไฟใส่แท็บเล็ตไม่ได้', 'Atlas Master: Doryani เลือก Hidden Patterns กับ Improved Calibration'),
        ('วิ่งแมพ เปิดหีบเสบียงที่มียามเฝ้า แล้วเกณฑ์ทหาร', 'เล่นแมพดาบไขว้ T15 ขึ้นไป (แบบติดไฟดีกว่า) เปิดห้องสมบัติลุ้น Beckon Warlord', 'ตีปราสาทที่เปิด ฆ่าขุนศึก เอากุญแจเปิดห้องสมบัติก่อนออก', 'Morukoa คุ้มสุด (ราว 4.4 div) แล้ว Lazarin 3.7, Rathmire 2.5 ปล่อยปราสาทที่ไม่อยากได้ค้างไว้ มันจะไม่ถูกสุ่มซ้ำ', 'ขาย Signet กับ Forgemark'),
        ('Undying Hide', 'Sovereign Iron', 'Eternal Gold', 'Sanguine Iron'), ('ตั้งแต่ 1.0.1 Beckon Warlord ได้เฉพาะ T15 ขึ้นไป และหลายคนบอกว่าโผล่น้อยลง (ก่อนหน้านั้นวัดได้ราว 34 div/ชม.) ลองสัก 10 สงครามก่อนลงทุนเพิ่ม', 'อย่ายกทัพใหญ่ไปทุกครั้ง ศัตรูแข็งขึ้นตามทัพที่ส่งล่าสุด', 'ตายระหว่างตีปราสาท เสีย Signet'), 'https://conquestcapped.com/guides/path-of-exile-2/conquerors-farming/'),
    'temple': ('คนทุนน้อย หรือทำเสริมระหว่างวิ่งบอส',
        ('แท็บเล็ต Temple 3 แผ่น (ราว 1c ต่อแผ่น) กับ Waystone ครบ 6 ม็อด', 'คริสตัลเก็บได้ 60 ใช้รอบละ 6 ให้เก็บจนเต็มแล้วเข้าทีเดียว', 'แผ่นที่มีโอกาสได้คริสตัลเพิ่มราคาตั้งแต่ 1 div คุ้มเมื่อเล่นเป็นฟาร์มหลัก'),
        ('วางห้องเป็นทางตรงจากทางเข้าไปหา Architect ห้องเสริมวางด้านข้าง ห้ามคั่นกลางทาง', 'ฆ่า Architect เอาเหรียญไปวาง Royal Access Chamber แล้วปิดวิหาร', 'รอบถัดไปเข้าไปฆ่า Atziri แล้ววางเหรียญกลางห้องเพื่อเปิดรางวัล', 'สลับสองรอบนี้ไปเรื่อยๆ Atziri หนึ่งตัวใช้ราว 12 คริสตัล ได้ราว 1 div'),
        ('Vaal Catalysing Infuser', "Architect's Orb", 'Core Destabiliser', 'Crystallised Corruption'), ('ออกโดยไม่วางเหรียญ เสียของรางวัลส่วนใหญ่', 'แบบโรงตีเหล็กอาจได้ราว 30 div/ชม. แต่สร้าง 3-4 ชม. และเป็นตัวเลขประมาณ'), 'https://conquestcapped.com/guides/path-of-exile-2/temple-farming/'),
}


class Buy:
    """One thing to get before farming. find: a mapper.Spec, which also has a text for the search box, or (league) -> link"""

    def __init__(self, item, amount, why, find, n=0, uses=1, share=1):
        """n: pieces at once, each good for `uses` maps, on `share` of the maps; n = 0: not needed every time, so not counted"""
        self.n, self.uses, self.share = n, uses, share
        self.item, self.amount, self.why = item, amount, why
        self.spec = find if isinstance(find, Spec) else None
        self.find = self.spec.link if self.spec else find
        self.key = self.spec.regex(game='th') if self.spec else item       # the same thing in another farm has the same price

    @property
    def each(self):
        """Pieces used up by one map, on average."""
        return self.n * self.share / self.uses

    @property
    def word(self):
        return 'ใบ' if 'Tablet' in self.amount + self.item or 'แผ่น' in self.amount or 'Waystone' in self.item else 'ชิ้น'

    @property
    def plain(self):
        """Any modifiers will do"""
        return bool(self.spec) and not self.spec.must and not self.spec.also

    def plan(self, maps, put, lasts):
        """(pieces to buy for so many maps, pieces a map on average, maps that are left on them) put: pieces at once; lasts: maps that each is good for"""
        rounds = math.ceil(maps * self.share / lasts - 1e-9) if put else 0
        return rounds * put, put * self.share / lasts, int(rounds * lasts / self.share - maps + 1e-9) if put else 0


def bulk(tag):
    return lambda league: trade.exchange(league, tag)


SHOP = {
    'normal': (Buy('Irradiated Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'Effectiveness + (Item Rarity หรือมอนสเตอร์แรร์)', Spec('Irradiated Tablet', [('TowerMonsterEffectiveness1', 10)], also=[('TowerDroppedItemRarityIncrease1', 8), ('TowerRarePackIncrease1', 25), ('TowerMonsterRarityIncrease1', 15)]), 3, 10),
               Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 30% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 30}), 1)),
    'expedition': (Buy('Expedition Logbook', 'ใช้ทีละเล่ม', 'เปิดทางไป Grand Expedition', bulk('expedition-logbook'), 1, 1, .5),
                   Buy('Irradiated Tablet', '1 แผ่น (แมพหลัก)', 'มีม็อดสุ่มเพิ่ม + Effectiveness', Spec('Irradiated Tablet', [('TowerMapAdditionalModifier', None), ('TowerMonsterEffectiveness1', 10)]), 1, 10, .5),
                   Buy('Irradiated Tablet', '2 แผ่น (แมพหลัก)', 'Effectiveness + มอนสเตอร์แรร์', Spec('Irradiated Tablet', [('TowerMonsterEffectiveness1', 10), ('TowerRarePackIncrease1', 25)]), 2, 10, .5),
                   Buy('Irradiated Tablet', '3 แผ่น (แมพทางผ่าน)', 'Effectiveness อย่างเดียว ราคาถูก', Spec('Irradiated Tablet', [('TowerMonsterEffectiveness1', 10)]), 3, 10, .5),
                   Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 20% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 20}), 1),
                   Buy('Liquid Verisium', 'เตรียมไว้สุ่ม Remnant', 'เฉพาะ Remnant 3 ช่อง', bulk('liquid-verisium'))),
    'ritual': (Buy('Head of the King', '1 หัวต่อ 5 แมพ', 'วางเส้นทางแมพ Ritual', bulk('head-of-the-king'), 1, 5),
               Buy('Freedom of Faith', '1 แผ่น', 'แท็บเล็ตยูนิค สุ่ม Favour ได้สองเท่า', lambda league: trade.search(league, 'Ritual Tablet', 'Freedom of Faith', groups=[{'type': 'and', 'filters': [trade.unused(5)]}]), 1, 5),
               Buy('Ritual Tablet', '1 แผ่น', 'ลดค่าจองและค่าสุ่ม 20% ขึ้นไป', Spec('Ritual Tablet', [('TowerRitualDeferCostIncrease', 20), ('TowerRitualRerollCostIncrease', 20)]), 1, 10),
               Buy('Ritual Tablet', '1 แผ่น', 'ลดค่าจอง + โอกาสเป็น Omen', Spec('Ritual Tablet', [('TowerRitualDeferCostIncrease', 20), ('TowerRitualOmenChance', 35)]), 1, 10),
               Buy('Waystone (Tier 16)', 'แมพละ 1 ใบ', 'มีมลทิน Pack Size 20% ขึ้นไป', Spec('Waystone', tier=16, props={'pack': 20}, corrupted=True), 1)),
    'abyss': (Buy('Abyss Tablet', '3 แผ่นต่อแมพ', 'เอาแผ่นถูกสุด ม็อดไม่มีผลกับ Depths', Spec('Abyss Tablet'), 3, 10),
              Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'ใบธรรมดาก็พอ', Spec('Waystone', tier=15), 1)),
    'breach': (Buy('Breachstone', 'พื้นที่ละ 1', 'เปิดพื้นที่ Breach (คิดว่า 1 ต่อ 5 แมพ)', bulk('breachstone'), 1, 5),
               Buy('Breach Tablet', '1 แผ่น', 'Hiveblood 54% ขึ้นไป', Spec('Breach Tablet', [('TowerBreachHivebloodQuantity', 54)]), 1, 10),
               Buy('Breach Tablet', '2 แผ่น', 'Wombgift 54% ขึ้นไป', Spec('Breach Tablet', [('TowerBreachWombgiftQuantity', 54)]), 2, 10),
               Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 20% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 20}), 1)),
    'essence': (Buy('Irradiated Tablet', '1 แผ่น', 'แมพมี Essence เพิ่ม 1 กลุ่ม', Spec('Irradiated Tablet', [('TowerAdditionalEssence1', None)]), 1, 10),
                Buy('Overseer Tablet', '1 แผ่น', 'แมพมี Essence เพิ่ม', Spec('Overseer Tablet', [('TowerMapBossAdditionalEssence', None)]), 1, 10),
                Buy('Vaal Orb', 'แมพละ ~2', 'เปลี่ยน Essence ที่ไม่ดี', bulk('vaal'), 2),
                Buy('Exalted Orb', 'ตามจำนวนกลุ่มที่ดี', 'เพิ่ม Essence อีกชนิด', bulk('exalted'))),
    'boss': (Buy('Abyss Tablet', '3 แผ่น (แมพทางผ่าน)', 'ม็อดอะไรก็ได้ เอาแผ่นถูกสุด', Spec('Abyss Tablet'), 3, 10),
             Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 20% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 20}), 1),
             Buy('Breachstone', 'พกไว้ 1-2 ก้อน', 'ไว้เปิด Breach Stronghold ที่เจอระหว่างทาง', bulk('breachstone'))),
    'delirium': (Buy('Delirium Tablet', '1 แผ่น', 'Splinter เพิ่ม 15% ขึ้นไป', Spec('Delirium Tablet', [('TowerDeliriumMonsterSplinterIncrease', 15)]), 1, 10),
                 Buy('Abyss Tablet', '2 แผ่น', 'ม็อดอะไรก็ได้ เอาแผ่นถูกสุด', Spec('Abyss Tablet'), 2, 10),
                 Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Pack Size 20% ขึ้นไป', Spec('Waystone', tier=15, props={'pack': 20}), 1)),
    'temple': (Buy('Temple Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'ม็อดอะไรก็ได้ เอาแผ่นถูกสุด', Spec('Temple Tablet'), 3, 10),
               Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'ใบธรรมดาก็พอ', Spec('Waystone', tier=15), 1)),
    'conquerors': (Buy('Irradiated Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'จำนวน Waystone 30% ขึ้นไป', Spec('Irradiated Tablet', [('TowerMapDroppedMapsIncrease', 30)]), 3, 10),
                   Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 20% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 20}), 1)),
}


def any3(name):
    return Buy(name, '3 แผ่น ใช้ได้ 10 แมพ', 'ม็อดอะไรก็ได้ เอาแผ่นถูกสุด', Spec(name), 3, 10)


# modifiers of a waystone that kill or slow down, for the player to leave out: (group, [(modifier id, what it does)])
RISKS = (('เราอึดน้อยลง', (('MapPlayerMaximumResists1', 'ค่าต้านสูงสุดของเราลดลง'), ('MapPlayerRecoveryRate1', 'ฟื้น Life / ES ช้าลง'), ('MapPlayerElementalWeakness1', 'โดนสาป Elemental Weakness'),
                          ('MapPlayerFlaskChargeGain1', 'ขวดยาได้ชาร์จน้อยลง'), ('MapPlayerEnfeeble1', 'โดนสาป Enfeeble'), ('MapPlayerTemporalChains1', 'โดนสาป Temporal Chains'), ('MapPlayerCooldownRecovery1', 'คูลดาวน์ช้าลง'))),
         ('มอนตีแรงขึ้น', (('MapMonstersElementalPenetration1', 'เจาะต้านธาตุ'), ('MapMonsterCritIncrease1', 'คริบ่อยและแรงขึ้น'), ('MapMonsterDamageIncrease1', 'ดาเมจเพิ่ม'), ('MapMonsterSpeedIncrease3', 'ตี ร่าย เดิน เร็วขึ้น'), ('MapMonsterAccuracy1', 'ตีแม่นขึ้น'),
                          ('MapMonsterDamageAsFire1', 'เสริมดาเมจไฟ'), ('MapMonsterDamageAsCold1', 'เสริมดาเมจเย็น'), ('MapMonsterDamageAsLightning1', 'เสริมดาเมจสายฟ้า'), ('MapMonsterDamageAsChaos1', 'เสริมดาเมจเคออส'))),
         ('สถานะและพื้น', (('MapSpreadBurningGround1', 'พื้นลุกไหม้'), ('MapSpreadChilledGround1', 'พื้นหนาวเย็น'), ('MapSpreadShockedGround1', 'พื้นช็อค'), ('MapMonsterPoisoning1', 'ติดพิษ'), ('MapMonsterBleeding1', 'ติดเลือดไหล'),
                          ('MapMonsterArmourBreak1', 'หักเกราะ'), ('MapMonsterStunBuildup1', 'สตันง่ายขึ้น'), ('MapMonsterElementAilmentChance1', 'ติดสถานะธาตุง่ายขึ้น'))),
         ('มอนตายช้า', (('MapMonsterLifeIncrease1', 'Life เยอะขึ้น'), ('MapMonsterElementalResistances1', 'ต้านธาตุสูงขึ้น'), ('MapMonsterArmoured1', 'หุ้มเกราะ'), ('MapMonsterEvasive1', 'หลบหลีก'), ('MapMonsterEnergyShield1', 'มีโล่พลังงาน'),
                        ('MapMonsterStunAilmentThreshold1', 'ติดสตันยาก'), ('MapMonstersBaseSelfCriticalMultiplier1', 'รับดาเมจคริน้อยลง'), ('MapMonstersCurseEffectOnSelf1', 'คำสาปได้ผลน้อยลง'))))
DEADLY = 'MapPlayerMaximumResists1', 'MapMonstersElementalPenetration1', 'MapPlayerRecoveryRate1', 'MapMonsterCritIncrease1', 'MapPlayerElementalWeakness1'       # bad for every build


def suggest(stats, fell=()):
    """{modifier id: why} to leave out for a build. stats: its numbers (builds.STATS), {} without one; fell: what did the most damage in each of the last deaths"""
    out = dict.fromkeys(DEADLY, '')
    has = lambda k: stats.get(k) or 0
    for k, name, i in (('fire', 'ไฟ', 'MapMonsterDamageAsFire1'), ('cold', 'เย็น', 'MapMonsterDamageAsCold1'), ('lightning', 'สายฟ้า', 'MapMonsterDamageAsLightning1'), ('chaos', 'เคออส', 'MapMonsterDamageAsChaos1')):
        if k in stats and has(k) < (50 if k == 'chaos' else 75):
            out[i] = f'ต้าน{name} {has(k):.0f}%'
        elif list(fell).count(k) >= 2:
            out[i] = f'ตายเพราะ{name} {list(fell).count(k)} ครั้ง'
    if 'chaos' in stats and has('chaos') < 50:
        out['MapMonsterPoisoning1'] = f'ต้านเคออส {has("chaos"):.0f}%'
    if has('armour') >= 5000:
        out['MapMonsterArmourBreak1'] = f'พึ่ง Armour {has("armour"):,.0f}'
    if has('evasion') >= 5000:
        out['MapMonsterAccuracy1'] = f'พึ่ง Evasion {has("evasion"):,.0f}'
    if has('regen') < 0:
        out['MapPlayerFlaskChargeGain1'] = 'Life regen ติดลบ'
    if list(fell).count('phys') >= 2:
        out['MapMonsterDamageIncrease1'] = f'ตายเพราะกายภาพ {list(fell).count("phys")} ครั้ง'
    return out

PLAIN = Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'ใบธรรมดาก็พอ', Spec('Waystone', tier=15), 1)
LEVELS = ('ถูก', 'กลาง', 'แพง')
GUIDE = {'abyss': 'ถูก', 'temple': 'ถูก'}        # the set that is the guide's own list, SHOP; it is the expensive one of the other farms
# the other two sets are made here from the guide's list: fewer wishes, or one more
_s = SHOP
SETS = {
    'normal': ((PLAIN,), (Buy('Irradiated Tablet', '2 แผ่น ใช้ได้ 10 แมพ', 'Effectiveness 10% ขึ้นไป', Spec('Irradiated Tablet', [('TowerMonsterEffectiveness1', 10)]), 2, 10), Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 20% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 20}), 1))),
    'expedition': ((Buy('Irradiated Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'Effectiveness อย่างเดียว ไม่ใช้ Logbook', Spec('Irradiated Tablet', [('TowerMonsterEffectiveness1', 10)]), 3, 10), PLAIN),
                   (_s['expedition'][0], Buy('Irradiated Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'Effectiveness อย่างเดียว', Spec('Irradiated Tablet', [('TowerMonsterEffectiveness1', 10)]), 3, 10), _s['expedition'][4])),
    'ritual': ((any3('Ritual Tablet'), PLAIN),
               (Buy('Ritual Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'ลดค่าผ่อน 20% ขึ้นไป', Spec('Ritual Tablet', [('TowerRitualDeferCostIncrease', 20)]), 3, 10), Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Pack Size 20% ขึ้นไป', Spec('Waystone', tier=15, props={'pack': 20}), 1))),
    'abyss': ((_s['abyss'][0], Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 30% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 30}), 1)),
              (Buy('Abyss Tablet', '2 แผ่น', 'ม็อดอะไรก็ได้ เอาแผ่นถูกสุด', Spec('Abyss Tablet'), 2, 10), _s['delirium'][0],
               Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', 'Item Rarity 30% ขึ้นไป', Spec('Waystone', tier=15, props={'rarity': 30}), 1))),
    'breach': ((any3('Breach Tablet'), PLAIN),
               (_s['breach'][0], Buy('Breach Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'Wombgift 54% ขึ้นไป', Spec('Breach Tablet', [('TowerBreachWombgiftQuantity', 54)]), 3, 10), PLAIN)),
    'essence': (_s['essence'][:1], (_s['essence'][0], _s['essence'][2])),
    'boss': ((PLAIN,), (_s['boss'][0], PLAIN)),
    'delirium': ((Buy('Delirium Tablet', '1 แผ่น', 'ม็อดอะไรก็ได้ เอาแผ่นถูกสุด', Spec('Delirium Tablet'), 1, 10), _s['delirium'][1], PLAIN), (*_s['delirium'][:2], PLAIN)),
    'temple': ((Buy('Temple Tablet', '1 แผ่น', 'โอกาสได้คริสตัลเพิ่ม 5% ขึ้นไป', Spec('Temple Tablet', [('TowerIncursionTokenChance', 5)]), 1, 10), Buy('Temple Tablet', '2 แผ่น', 'ม็อดอะไรก็ได้ เอาแผ่นถูกสุด', Spec('Temple Tablet'), 2, 10), PLAIN),
               (Buy('Temple Tablet', '3 แผ่น ใช้ได้ 10 แมพ', 'โอกาสได้คริสตัลเพิ่ม 5% ขึ้นไป', Spec('Temple Tablet', [('TowerIncursionTokenChance', 5)]), 3, 10), PLAIN)),
    'conquerors': ((any3('Irradiated Tablet'), PLAIN), (_s['conquerors'][0], PLAIN)),
}


def _irradiated(n, why, must, also=()):
    return Buy('Irradiated Tablet', f'{n} แผ่น ใช้ได้ 10 แมพ', why, Spec('Irradiated Tablet', must, also=also), n, 10)


def _stone(why, **props):
    return Buy('Waystone (Tier 15)', 'แมพละ 1 ใบ', why, Spec('Waystone', tier=15, props=props), 1)


_MAPS, _QTY = ('TowerMapDroppedMapsIncrease', 30), ('TowerMonsterEffectiveness1', 10)
_GOLD, _EXP = ('TowerDroppedGoldIncrease1', 25), ('TowerExperienceGainIncrease1', 12)
_MANY = (('TowerPackSizeIncrease1', 5), ('TowerMagicPackIncrease1', 30), ('TowerRarePackIncrease1', 25))      # more monsters
# what to go for in one kind of farm: {farm: ((key, name, in a line, sets or None for SHOP and SETS, guide or None for GUIDES), ...)}; the first is the usual one
STYLES = {'normal': (
    ('normal', 'เงินตรา', 'เน้นเงินตราดรอป เก็บง่าย ไม่ต้องขายของจุกจิก', None, None),
    ('normal:tablet', 'แท็บเล็ตขาย', 'เน้นแท็บเล็ตดรอปแล้วเอาไปขายในเว็บเทรด', (
        (_irradiated(2, 'จำนวน Waystone 30% ขึ้นไป', [_MAPS]), PLAIN),
        (_irradiated(3, 'จำนวน Waystone 30% ขึ้นไป', [_MAPS]), _stone('Waystone Drop Chance 60% ขึ้นไป', drop=60)),
        (_irradiated(3, 'จำนวน Waystone 30% + Effectiveness 10%', [_MAPS, _QTY]), _stone('Waystone Drop Chance 90% ขึ้นไป', drop=90))),
     ('คนที่ขยันเก็บและตั้งขายของ', ('โอกาสดรอป Waystone ทำให้แท็บเล็ตดรอปเยอะขึ้นด้วย จึงต้องเน้นม็อดนี้ แม้จะซื้อแมพอยู่แล้ว', 'Item Rarity ไม่เพิ่มจำนวนแท็บเล็ตที่ดรอป', 'แมพต้องครบ 6 ม็อดถึงใส่แท็บเล็ตได้ 3 แผ่น'),
      ('เคลียร์ทั้งแมพ เก็บแท็บเล็ตทุกแผ่น', 'แผ่นที่ม็อดดีขายได้เลย แผ่นที่ม็อดแย่ค่อยสุ่มใหม่', 'แท็บเล็ตไม่มีราคากลาง ให้เติมเองที่ "เพิ่มเอง"'), ('Divine Orb', 'Perfect Exalted Orb', 'Chaos Orb'),
      ('กำไรขึ้นกับว่าขายออกไหม ถ้าไม่ขยันขายให้เลือกแนวเงินตรา', 'แมพ 6 ม็อดตายครั้งเดียวจบ'), 'https://games.gg/path-of-exile-2/guides/path-of-exile-2-irradiated-tablet-farm-guide/')),
    ('normal:gold', 'ทอง', 'เน้นทองไว้แลกของกับ NPC', (
        (_irradiated(1, 'ทอง 25% ขึ้นไป', [_GOLD]), PLAIN),
        (_irradiated(2, 'ทอง 25% ขึ้นไป', [_GOLD]), PLAIN),
        (_irradiated(3, 'ทอง 25% + มอนสเตอร์เยอะขึ้น', [_GOLD], _MANY), _stone('Pack Size 20% ขึ้นไป', pack=20))),
     ('คนที่ทองไม่พอใช้', ('ม็อดทองบนแท็บเล็ตได้ผลกับทองที่ดรอปในแมพ', 'แมพ 3-5 ม็อดใส่แท็บเล็ตได้ 2 แผ่น ต้องครบ 6 ม็อดถึงใส่ได้ 3 แผ่น'), ('เดินเก็บทองให้ทั่วแมพ', 'ทองไม่ถูกคิดเป็นกำไร ดูจำนวนทองต่อแมพได้ในประวัติ'),
      ('Divine Orb', 'Chaos Orb'), ('กำไรเป็นเงินตราจะน้อยกว่าแนวอื่น',), 'https://www.poe2way.com/db/item/irradiated-tablet/en')),
    ('normal:exp', 'เลเวล', 'เน้น EXP อัปเลเวลตัวละคร', (
        (_irradiated(1, 'EXP 12% ขึ้นไป', [_EXP]), PLAIN),
        (_irradiated(2, 'EXP 12% ขึ้นไป', [_EXP]), PLAIN),
        (_irradiated(2, 'EXP 12% + มอนสเตอร์เยอะขึ้น', [_EXP], _MANY), _stone('Pack Size 20% ขึ้นไป', pack=20))),
     ('ตัวละครที่ยังอยากอัปเลเวล', ('เลือกแมพที่ไม่ตาย สำคัญกว่าม็อด EXP', 'แมพ 3-5 ม็อดใส่แท็บเล็ตได้ 2 แผ่น'), ('เคลียร์มอนสเตอร์ให้หมดแมพ', 'ม็อดแมพไหนบิลด์ไม่ไหวให้ข้าม'), ('Divine Orb', 'Chaos Orb'),
      ('ตายแล้วเสีย EXP ใกล้เลเวลอัปให้เลือกแมพง่ายลง',), 'https://www.poe2way.com/db/item/irradiated-tablet/en')),
)}
STYLE = {x[0]: x for its in STYLES.values() for x in its}


def named(farm, key):
    """What a farm is called in the log when it has more than one way: 'แมพปกติ (เงินตรา)'"""
    return CONTENT[farm].name + (f' ({STYLE[key][1]})' if key in STYLE else '')


def sets(farm):
    """{level: things to buy}; farm: key of CONTENT or of STYLE"""
    if farm in STYLE and STYLE[farm][3]:
        return dict(zip(LEVELS, STYLE[farm][3]))
    if farm not in SETS:
        return {l: SHOP[farm] for l in LEVELS}
    guide, others = GUIDE.get(farm, 'แพง'), iter(SETS[farm])
    return {l: SHOP[farm] if l == guide else next(others) for l in LEVELS}


# maps an hour and costs a map in divines behind the figures of the guides (profit an hour / profit a map)
PACE = {'expedition': (9.4, .6), 'ritual': (10, .8), 'breach': (10.2, .06), 'essence': (20, .044)}
TABLETS = Content('tablets', 'ราคา Tablet', (), None, '')       # not a farm: the page with their prices
UNITS = {'c': 'chaos', 'd': 'divine', 'ex': 'exalted'}


def costs(things, maps, price, put=None, lasts=None, least=None):
    """(chaos for all, chaos a map, [things without a sure price]) price: (Buy) -> chaos of one, or None; put, lasts: (Buy) -> see Buy.plan(); least: (Buy) -> the price is only the least it costs"""
    total, each, missing = 0, 0, []
    for b in things:
        many, used, _ = b.plan(maps, put(b) if put else b.n, lasts(b) if lasts else b.uses)
        if not used:
            continue
        p = price(b)
        if p is None:
            missing.append(b)
        else:
            total += p * many
            each += p * used
            if least and least(b):
                missing.append(b)
    return total, each, missing


ASK = re.compile(r'(?<![\d.,])(\d+(?:[.,]\d+)?)\s*[×xX]?\s*(?:(Divine|Chaos|Exalted) Orbs?\b|(divine|chaos|exalted|div|ex)\b)')


def read_prices(text, rates):
    """(middle price in chaos of the ten cheapest offers, offers found) in the text of a page of the trade site; (None, n) below three offers.
    rates: {'divine': chaos, 'exalted': chaos}"""
    found = []
    for n, long, short in ASK.findall(text):
        unit = {'div': 'divine', 'ex': 'exalted'}.get((long or short).lower(), (long or short).lower())
        value = float(n.replace(',', '.')) * (1 if unit == 'chaos' else rates[unit])
        if value > 0:
            found.append(value)
    if len(found) < 3:
        return None, len(found)
    first = sorted(found)[:10]
    return first[len(first) // 2], len(found)


ICON = {'normal': 'Waystone (Tier 15)', 'expedition': 'Expedition Logbook', 'ritual': 'Head of the King', 'abyss': 'Abyss Tablet', 'breach': 'Breachstone', 'essence': 'Perfect Essence of Battle', 'boss': 'Ancient Crisis Fragment',
        'delirium': 'Delirium Tablet', 'conquerors': 'Overseer Tablet', 'temple': 'Temple Tablet', 'auto': 'AUTO'}       # AUTO: a sign of its own, no item
HARD = {'ทุกระดับ': 5, 'ไม่เกิน 4': 4, 'ไม่เกิน 3': 3, 'ไม่เกิน 2': 2}
BUDGET = {'ไม่จำกัด': 1e9, 'ไม่เกิน 1 div/รอบ': 1, 'ไม่เกิน 0.1 div/รอบ': .1}


def lines(data):
    """[{name, chaos, change, volume}] of one poe.ninja list; volume in chaos, change in % over 7 days or None."""
    items, core = {i['id']: i for i in data['items']}, data['core']
    chaos = 1 if core['primary'] == 'chaos' else core['rates']['chaos']
    out = []
    for v in data['lines']:
        if v['id'] in items and v.get('primaryValue'):
            out.append({'name': items[v['id']]['name'], 'chaos': v['primaryValue'] * chaos, 'change': (v.get('sparkline') or {}).get('totalChange'), 'days': (v.get('sparkline') or {}).get('data'), 'volume': (v.get('volumePrimaryValue') or 0) * chaos})
    return out


def tablet(all, buy):
    """Chaos of a tablet to buy: the cheapest kind when any will do, else a rare one, which is the least that one with wishes costs. None when it is not known."""
    known = {k: v[0] for k, v in all.get(buy.item, {}).items() if v[2] >= prices.FEW}
    return (min(known.values()) if buy.plain else known.get('Rare')) if known else None


def file(league):
    return prices.DIR / f'farm-{league}.json'


def load(league, name):
    """{content key: lines} now; what cannot be downloaded keeps its last copy. name: of the league, as the site writes it."""
    try:
        old = json.loads(file(league).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        old = {}
    out, got = {c.key: [] for c in CONTENTS}, 0
    for c in CONTENTS:
        for kind in c.kinds:
            try:
                found = lines(json.loads(prices.get(f'{prices.NINJA}?league={quote(name)}&type={kind}')))
            except Exception as e:
                print('farm prices failed:', kind, e)
                found = None
            if found is None:
                out[c.key] = old.get('items', {}).get(c.key, [])
                break
            got += 1
            for i in found:
                out['abyss' if i['name'] in ABYSS else c.key].append(i)
    extra = []
    for kind in EXTRA:
        try:
            extra += lines(json.loads(prices.get(f'{prices.NINJA}?league={quote(name)}&type={kind}')))
        except Exception as e:
            print('farm prices failed:', kind, e)
    data = {'tablets': prices.about(league), 'time': time.time() if got else old.get('time', 0), 'league': name, 'items': out, 'extra': extra or old.get('extra', [])}
    if got:
        prices.save(file(league), json.dumps(data).encode())
    return data


def trend(items):
    """The change in % that half of the trade is above: one odd item does not decide it. None without trade."""
    known = sorted((i['change'], i['volume']) for i in items if i['change'] is not None and i['volume'] > 0)
    half, seen = sum(v for _, v in known) / 2, 0
    for change, volume in known:
        seen += volume
        if seen >= half:
            return change
    return None


def best(items, n=3):
    """Dear items that really trade: at least 10 sold for their own price in the period of the site."""
    return sorted((i for i in items if i['volume'] >= 10 * i['chaos']), key=lambda i: -i['chaos'])[:n]


class Mine:
    """Your own loot by content, kept between starts."""

    def __init__(self):
        self.file = prices.DIR / 'myloot.json'
        try:
            d = json.loads(self.file.read_text(encoding='utf-8'))
            self.sums = {k: float(v) for k, v in d.items() if k in CONTENT or k == 'other'}
        except (OSError, ValueError, AttributeError, TypeError):
            self.sums = {}
        self.of = {}

    def learn(self, data):
        self.of = {i['name']: k for k, items in data['items'].items() for i in items}

    def add(self, name, chaos):
        k = self.of.get(name, 'other')
        self.sums[k] = self.sums.get(k, 0) + chaos
        try:
            prices.save(self.file, json.dumps(self.sums).encode())
        except OSError as e:
            print('own loot not saved:', e)

    def share(self, key):
        total = sum(self.sums.values())
        return self.sums.get(key, 0) / total if total else None


def rank(data, hard=5, budget=1e9, by='rate', mine=None):
    """[(Content, trend, trade in chaos, dear items, fits)]; what does not fit the limits goes last."""
    out = []
    for c in CONTENTS:
        items = data['items'].get(c.key, []) if data else []
        fits = (c.hard is None or c.hard <= hard) and (c.cost is None or c.cost <= budget)
        out.append((c, trend(items), sum(i['volume'] for i in items), best(items), fits))
    keys = {'rate': lambda r: r[0].rate or 0, 'trend': lambda r: -1e9 if r[1] is None else r[1], 'trade': lambda r: r[2], 'mine': lambda r: (mine.sums.get(r[0].key, 0) if mine else 0, r[0].rate or 0)}
    return sorted(out, key=lambda r: (r[4], keys[by](r)), reverse=True)


def moved(used, noted):
    """What was kept as pieces a map (0.3 tablets) as pieces that are put in at once: ({'farm/set': {Buy.key: pieces}}, prices to type again).
    One tablet a map or more is the older way, with the share of one map typed as the price: nobody can tell what the tablet cost."""
    out, ask = {}, set()
    for k, own in used.items():
        key, _, level = k.partition('/')
        if key not in CONTENT and key not in STYLE or level not in LEVELS:
            continue
        for b in sets(key)[level]:
            v = own.get(b.key)
            if v is None:
                continue
            old = b.uses > 1 and v >= 1
            out.setdefault(k, {})[b.key] = max(1, round(v if old else v * b.uses / b.share)) if v else 0
            if old and b.key in noted and not noted[b.key].get('offers'):
                ask.add(b.key)
    return out, ask


def split(chaos, rates):
    """(number, unit) to show a price in a box"""
    if chaos is None:
        return '', 'c'
    if chaos >= rates['divine']:
        return f'{chaos / rates["divine"]:.3g}', 'd'
    return (f'{chaos:.3g}', 'c') if chaos >= .5 else (f'{chaos / rates["exalted"]:.3g}', 'ex')
