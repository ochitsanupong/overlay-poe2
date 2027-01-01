"""Price Overlay: the control window. Run: python src/app.py

No login, no account data, no game memory or files, no clicks or keys sent to the game.
"""
import pathlib
import re
import sys

import tongue

if __name__ == '__main__' and tongue.start(pathlib.Path(__file__).parents[1] / 'cache', __file__):       # ran as a whole in English in there
    sys.exit()

import ctypes
import json
import os
import threading
import time
import tkinter as tk
import traceback
import webbrowser
from ctypes import wintypes

from PIL import ImageTk
from tkinter import messagebox, ttk

import board
import buildwin
import craft
import convertwin
import craftwin
import deaths
import dashwin
import farm
import farmwin
import hotkeys
import idle
import lang
import looks
import lookwin
import logo
import mapper
import overlay
import panel
import pipwin
import playwin
import predictwin
import prices
import rates
import rolls
import runwin
import sales
import sell
import soft
import taskbar
import theme
import update
import wealth

NAME = 'Overlay POE2 By CO2 Dev'
LABELS = {'th': 'labels', 'en': 'labels_en'}     # settings with the texts of a waystone
SIZES = {'อัตโนมัติ': 1, 'เล็ก': .88, 'ใหญ่': 1.1}      # of the letters
REFRESH = 30 * 60       # s between price downloads
RETRY = 60              # s before the next try after a failed one, and the shortest time between two clicks
from theme import ACCENT, BG, CARD, DIM, GOLD, GREEN, ON, RED, SOFT, TEXT
SAFE = ('✓ ไม่มีการล็อกอิน ไม่ขอรหัสผ่านหรือข้อมูลบัญชี\n'
        '✓ อ่านจอเฉพาะตอนคุณกดปุ่ม กด 1 ครั้ง อ่าน 1 ครั้ง ตามกฎของ GGG\n'
        '✓ อ่านไฟล์ log ของเกม เพื่อดูโซน เวลา และการตาย\n'
        '✓ ไม่อ่านหน่วยความจำเกม ไม่แก้ไฟล์เกม\n'
        '✓ ไม่กดปุ่มหรือคลิกแทนผู้เล่น')
STATUS = {'off': ('ปิดอยู่', 'กดปุ่ม "ปิดอยู่" ด้านบนเพื่อเปิด', DIM),
          'nogame': ('พร้อม รอเปิดเกม', 'เปิด Path of Exile 2 แบบ Windowed Fullscreen', GOLD),
          'back': ('พร้อม เจอเกมแล้ว', 'กลับไปที่เกม แล้วกด {bag} เปิดกระเป๋า หรือกด {scan} ที่หน้าอื่น', GREEN),
          'quiet': ('ซ่อนราคาอยู่ ยังจดให้', 'กดปุ่ม "ราคาในเกม" ด้านบนเพื่อแสดง', GREEN),
          'wait': ('พร้อม', '{bag} = เปิดกระเป๋าพร้อมราคา · {scan} = อ่านหน้าที่เปิดอยู่ (Stash, Ritual, ตั้งขาย)', GREEN),
          'show': ('กำลังแสดงราคา', '{} ชิ้น · กด {scan} อ่านใหม่', GREEN),
          'error': ('อ่านหน้าจอไม่ได้', 'กดปุ่มอ่านอีกครั้ง', RED)}

LEAST = {'แสดงทั้งหมด': 0, 'ซ่อนที่ต่ำกว่า 1 chaos': 1, 'ซ่อนที่ต่ำกว่า 5 chaos': 5, 'ซ่อนที่ต่ำกว่า 10 chaos': 10,
         'ซ่อนที่ต่ำกว่า 1 divine': 'divine'}
HIGH = {'ไม่เน้น': 0, 'เน้นตั้งแต่ 5 chaos': 5, 'เน้นตั้งแต่ 10 chaos': 10, 'เน้นตั้งแต่ 1 divine': 'divine'}
VERSION_TEXT = {'files': ('★ มีอัปเดตใหม่ · กดเพื่อเปิดใหม่', GOLD, BG),
                'own': ('รุ่น {old}', CARD, DIM),
                '': ('รุ่น {old}', CARD, DIM),
                'check': ('รุ่น {old} · กำลังเช็กเวอร์ชันใหม่...', CARD, DIM),
                'latest': ('รุ่น {old} ล่าสุดแล้ว · กดเพื่อเช็กอีกครั้ง', CARD, TEXT),
                'unknown': ('รุ่น {old} · เช็กเวอร์ชันไม่ได้ กดเพื่อลองใหม่', CARD, TEXT),
                'new': ('มีเวอร์ชันใหม่ {new} · กดดูว่ามีอะไรใหม่', GOLD, BG),
                'install': ('กำลังดาวน์โหลด {new} แล้วจะเปิดใหม่เอง...', CARD, DIM),
                'failed': ('อัปเดตไม่ได้ · กดเพื่อเปิดหน้าดาวน์โหลด', RED, BG)}
PARTS = (('bag', 'กระเป๋า (กด i)'), ('currency_tab', 'แท็บ Currency ใน Stash'), ('breach_tab', 'แท็บ Breach ใน Stash'), ('favours', 'Ritual Favours'), ('expedition', 'สมุด rune Expedition'), ('abyss', 'แท็บ Abyss ใน Stash'),
         ('ritual_tab', 'แท็บ Ritual ใน Stash'), ('essence', 'แท็บ Essence ใน Stash'), ('delirium', 'แท็บ Delirium ใน Stash'),
         ('expedition_tab', 'แท็บ Expedition ใน Stash'), ('fragment', 'แท็บ Fragment ใน Stash'),
         ('rune', 'แท็บ Rune ใน Stash'), ('exchange', 'Currency Exchange'), ('sell', 'แนะนำราคาตอนตั้งขาย'))


MORE = {'convert': 'แปลงเงิน', 'predict': 'เก็งราคา', 'craft': 'คราฟต์'}      # pages behind the button at the end of the tabs


class App:
    def __init__(self, root, unlock=lambda: None):
        self.root, self.unlock = root, unlock
        self.league = None              # slug in use
        self.names = {}                 # {league name: slug}
        self.busy, self.done, self.failed = False, None, False
        self.farm = None                # (league, farm.load()) of the last download, until poll() shows it
        self.progress, self.due, self.tried = '', 0, -RETRY
        self.new, self.version = None, 'own' if update.OWN and update.FROZEN else ''     # newer release, and what the version button is doing: see VERSION_TEXT
        self.files, self.changed, self.look_at = None if update.FROZEN else update.stamp(), None, 0     # to see that an update was put in the folder
        self.whatsnew = None            # release notes to show once, after an update
        self.mine = update.local()['version']
        if update.OWN and not update.FROZEN and settings().get('seen') != self.mine:
            self.whatsnew = settings().get('seen') and update.plain(update.local()['notes'])
            save_settings(seen=self.mine)
        self.overlay = None             # the pages ask for prices while they are built
        self.build()
        self.overlay = overlay.Overlay(root)
        self.overlay.keys = hotkeys.Keys(settings().get('keys'))
        self.overlay.play = lambda: self.play.turn_on(not self.play.frame)
        self.overlay.pip = lambda: self.pip.turn_on(not self.pip.win)
        self.key_names()
        self.overlay.parts = {k: v.get() for k, v in self.parts.items()}
        self.pick_options(save=False)
        self.overlay.on_quiet = lambda quiet: save_settings(quiet=quiet)
        self.overlay.hush(settings().get('quiet') is True)
        threading.Thread(target=update.clean, daemon=True).start()
        if update.UPDATED:      # also after an update from v1.1.0, which installs without showing the notes
            threading.Thread(target=self.read_notes, daemon=True).start()
        self.overlay.craft, self.overlay.web, self.overlay.copied = self.open_craft, self.check, self.card
        self.overlay.on_sell = self.show_sell
        self.overlay.tablets = self.turn_tablets
        self.overlay.sold = lambda name: self.farming.sales.told(name)
        self.watch = deaths.Watch(self.building.falls.store, self.where, self.died)
        self.overlay.on_frame = self.see_frame
        self.overlay.note = self.farming.rounds.stamp
        self.overlay.called = lambda n: self.crafting.data.names.get(n, n)
        self.overlay.on_bag, self.overlay.on_rich = self.board.bag, self.board.rich
        self.farming.rounds.playing = overlay.running
        self.farming.rounds.away = idle.Hands(overlay.game_rect).away
        self.farming.uniques = lambda: {n: i.get('url') or '' for n, i in self.overlay.reader.items.items() if i.get('unique')} if self.overlay.reader else {}
        self.overlay.on_stash, self.overlay.on_market = self.see_stash, lambda: self.board.market()
        self.farming.rounds.alarm = overlay.beep
        self.overlay.on_gold, self.overlay.on_ritual = self.farming.rounds.gold, self.farming.rounds.ritual
        self.poll()

    def see_frame(self, frame):
        try:
            self.watch.see(frame)
        except Exception as e:      # the prices on the screen do not depend on it
            print('death not read:', repr(e))

    def hero(self):
        """(numbers, name, what the last deaths were from) of the player's build, for the maps that suit it"""
        v = next(iter(self.building.own), None)
        return v['stats'] if v else {}, v['name'] if v else '', [deaths.main(d) for d in self.building.deaths_now()[:10]]

    def build_now(self):
        """(numbers, class) of the player's build, without the name it was given"""
        v = next(iter(self.building.own), None)
        return (v['stats'], f'{v.get("class", "")} {v.get("level", "")}'.strip()) if v else ({}, '')

    def where(self):
        """What is kept with a death: the map, the farm, and the numbers of the build of that time."""
        j, r = self.board.journal, self.farming.rounds
        v = next(iter(self.building.own), None)
        return {'map': j.now.name if j.now else '', 'level': j.now.level if j.now else 0, 'farm': r.title(r.now) if r.now else '', 'build': v['name'] if v else '', 'stats': v['stats'] if v else {}, 'hero': self.building.heroes.now['id']}

    def played(self, name):
        """The log told who plays: the build goes with it."""
        h = self.building.played(name)
        if h:
            self.board.say('note', f'สลับไปที่ build ของ {h["name"]}')
            if self.showing == 'build':
                self.building.show()

    def died(self, d):
        t = deaths.main(d)
        self.board.say('death', f'บันทึกการตาย: {d["total"] or sum(d["took"].values()):,} ดาเมจ' + (f' ใน {d["sec"]:g} วิ' if d['sec'] is not None else '') + f' · {deaths.NAMES[t]}มากสุด')
        self.building.falls.view = d
        if self.showing == 'build' and self.building.falling:
            self.building.show()

    zone = None     # key of the place in the game, from its log
    copy = ''       # text of the last item that was copied in the game

    def taken(self):
        """The text of the item in the clipboard, or of the last one: other programs put the old clipboard back. '' without any"""
        try:
            text = self.root.clipboard_get()
        except tk.TclError:
            text = ''
        if rolls.is_item(text):
            self.copy = text
        return self.copy

    def nothing(self):
        self.overlay.say([[('ยังไม่ได้ก๊อปไอเทม', theme.GOLD, True)], [('ชี้ที่ของในเกม แล้วกด Ctrl+Alt+C ก่อน', TEXT, False)]], 2.5)

    def open_craft(self):
        """Puts the item that was copied into the crafting part."""
        text = self.taken()
        if not text and overlay.game_rect():
            return self.nothing()
        if self.root.state() == 'iconic':
            self.root.deiconify()
        if mapper.is_waystone(text):
            found, _ = mapper.learn(text)       # how the game writes the properties, for the search texts
            if found:
                save_settings(**{LABELS[lang.GAME]: {**settings().get(LABELS[lang.GAME], {}), **found}})
            self.board.say('note', 'จำข้อความจากศิลานำทางแล้ว: ' + ', '.join(mapper.PROPS[p][0] for p in found) if found else 'อ่านศิลานำทางไม่ได้')
            return
        if self.unique(text):
            return self.check(text)
        self.page('craft')
        self.crafting.open(text)

    def unique(self, text):
        rd = self.overlay.reader
        return rolls.read(text, {k for k, v in rd.items.items() if v.get('unique')} if rd else ())

    def item(self, text):
        """(rolls.Unique or None, craft.Item or None, why there is neither)"""
        u = self.unique(text)
        if u:
            return u, None, ''
        try:
            i = craft.parse(text, self.crafting.data)
            return None, i if i.mods else None, 'ของชิ้นนี้ไม่มีม็อดให้เทียบ'
        except craft.Problem as e:
            try:
                prices.save(prices.DIR / 'last-item.txt', text.encode())     # to see why
            except OSError:
                pass
            return None, None, str(e)

    def card(self):
        """Something was copied in the game: what is good about it, over the game"""
        if settings().get('cards', True) is False:
            return
        self.root.after(60, self.show_card)      # the game may still be writing

    def show_card(self):
        old, self.copy = self.copy, ''
        text = self.taken()
        self.copy = text or old
        if not text:
            return
        u, i, _ = self.item(text)
        if u or i:
            self.show_item(self.face(u, i, False), (0x11, 0x12))        # while Ctrl or Alt is held

    # ---- cards over the game that can be moved

    def screen(self):
        """The game's part of the screen, or the first screen"""
        return overlay.game_area() or next((m[:4] for m in monitors() if m[4]), (0, 0, 1920, 1080))

    def show_item(self, lines, held=()):
        x, y, w, h = self.screen()
        self.cards['item'].show(repr(lines), panel.lines(lines), lambda a, b: (x + (w - a) / 2, y + h * .04), h / 1440, held)

    @property
    def gadget(self):
        """The list of the tablets: upright, or lying like the taskbar. Each keeps its own place and size"""
        return self.cards['tabletbar' if self.lying else 'tablets']

    def lay_tablets(self):
        self.gadget.close()
        self.lying = not self.lying
        save_settings(tablet_bar=self.lying)
        self.show_tablets()

    def turn_tablets(self, near=None):
        """Shows or hides the list of the tablets. near: the button in this window, else it was a key in the game. One that was opened with the button is there again after a start."""
        p = self.gadget
        if p.win:
            p.pinned = False
            p.close()
            return self.tablets_off()
        self.pictured, self.spot = 0, near and (near.winfo_rootx(), near.winfo_rooty() + near.winfo_height() + 8, near.winfo_width())
        self.show_tablets()
        if near:
            save_settings(gadget=True)

    def tablets_off(self):
        if settings().get('gadget'):
            save_settings(gadget=False)
        put(self.listing, text='▣ Tablet', bg=SOFT)

    spot, hint = None, None      # hint: (text, colour, until when) at the foot of the list

    def open_sales(self):
        webbrowser.open(sales.URL)
        self.hint = 'ในหน้าเว็บกด Ctrl+A, Ctrl+C แล้วกด "อัปเดตราคา"', theme.night.GOLD, time.monotonic() + 120
        self.show_tablets()

    def paste_sales(self):
        ok = self.farming.paste()
        self.hint = self.farming.pasted[0] if ok else 'ไม่เจอ: ในหน้า History กด Ctrl+A, Ctrl+C ก่อน', theme.night.GREEN if ok else theme.night.RED, time.monotonic() + 8
        self.show_tablets()

    def show_tablets(self):
        """What the player's own tablets went for, the dearest first, over the game until the key is pressed again"""
        page, rates = self.farming, self.farming.rates()
        worth = {'c': 1, 'd': rates['divine'], 'ex': rates['exalted']}
        rows = []
        for name in mapper.KINDS:
            last = page.sales.of(name, 1)
            rows.append((last[0][1] * worth.get(sales.SHORT.get(last[0][2]), 0) if last else -1, name, page.thai.get(name, name), page.sales.told(name), page.market(name, last[0][1] * worth.get(sales.SHORT.get(last[0][2]), 0)) if last else None))
        rows = [r[1:] for r in sorted(rows, key=lambda r: -r[0])]
        when = page.sales.d['time']
        foot = self.hint[:2] if self.hint and time.monotonic() < self.hint[2] else (f'วางหน้า History ล่าสุด: {sales.ago(when)}' if when else 'ยังไม่มีราคา กด "เปิด History" เพื่อเริ่ม', theme.night.DIM)
        missing = []

        def picture(name, n):
            path, one = page.path(name)
            im = page.art.get(path, n, n, panel.CARD, one) if page.art and path else None
            if path and not im:
                missing.append(name)
            return im
        x, y, w, h = self.screen()
        p, s = self.gadget, self.spot
        put(self.listing, text='▣ Tablet', bg=ON)
        if self.lying:
            note = foot if self.hint and time.monotonic() < self.hint[2] or not when else None
            buttons = ('History ↗', self.open_sales, 84), ('อัปเดตราคา', self.paste_sales, 108), ('แนวตั้ง', self.lay_tablets, 66)
            a, b, c, d = p.screen_at(self.root.winfo_rootx() + 200, self.root.winfo_rooty() + 200) if s else (x, y, w, h)
            p.show((rows, note, self.pictured), lambda c, k: sales.bar(c, k, rows, note, picture, buttons), lambda m, n: (a + (c - m) / 2, b + d - n if s else b), h / 1440)
        else:
            p.show((rows, foot, self.pictured), lambda c, k: sales.card(c, k, rows, foot, picture, (('เปิด History ↗', self.open_sales), ('อัปเดตราคา', self.paste_sales)), ('แนวนอน', self.lay_tablets)), lambda a, b: (s[0] + s[2] - a, s[1]) if s else (x + w / 2 + h * .27, y + h * .2), h / 1440)
        self.pictured += bool(missing) and self.pictured < 20       # drawn again when they may have come
        self.listed = time.monotonic()

    pictured, listed = 0, 0

    def show_sell(self, advice, rect):
        """What to ask for an item, above the window of the game where its price is set"""
        p = self.cards['sell']
        if not advice:
            return p.hide()
        what, (left, top), k = advice
        x, y = rect[0] + left + sell.UNDER[0] * k, rect[1] + top - 10 * k
        p.show(what, self.sell_face(what), lambda a, b: (x - a / 2, max(rect[1], y - b)), k)

    def sell_face(self, what):
        rd = self.overlay.reader
        icon = rd.items.get(what[0], {}).get('icon') if rd else None

        def draw(c, k):
            w, h = sell.size(what, k)
            sell.card(c, w / 2, 0, k, what, icon)
            return w, h
        return draw

    def card_off(self, flag, save, name):
        flag.set(False)
        save()
        self.overlay.tell(name, False)
        self.arranged()

    def arrange(self):
        """Examples of the cards stay up until the player says done, to put them in their places."""
        on = not any(p.pinned for p in self.cards.values())
        x, y, w, h = self.screen()
        rd, k = self.overlay.reader, h / 1440
        if on:
            what = sell.advice('Irradiated Tablet', {'chaos': 3, 'about': True, 'kinds': {'Magic': [3, 12, 9000]}}, 'Magic', rd.divine if rd else 25, rd.exalted if rd else .07, 'Irradiated Tablet', ('4c', sales.ago(time.time() - 1200), ('4c', '4c', '3c'), True))
            self.cards['sell'].pin(True, self.sell_face(what), lambda a, b: (x + (w - a) / 2, y + h * .22), k)
            lines = [[('Hyrri\'s Ire', TEXT, True), (f'   โรล {90}%', theme.GREEN, True)], [('100%   ', theme.GREEN, True), ('Dexterity +40', '#d9d3e6', False)], [('ตัวอย่าง การ์ดตอนกด Ctrl+Alt+C', theme.DIM, False)]]
            self.cards['item'].pin(True, panel.lines(lines), lambda a, b: (x + (w - a) / 2, y + h * .04), k)
        else:
            for p in self.cards.values():
                p.pin(False)
        self.arranged()

    def arranged(self):
        on = any(p.pinned for p in self.cards.values())
        put(self.arranging, text='เสร็จแล้ว' if on else 'จัดตำแหน่งการ์ดในเกม', bg=GOLD if on else SOFT, fg=BG if on else TEXT)

    def check(self, text=None):
        """Offers like the item that was copied, on the trade site. text: when it was read already: one read for a key press"""
        text = text or self.taken()
        if not text:
            return self.nothing()
        u, i, why = self.item(text)
        if not u and not i:
            return self.overlay.say([[('เช็คราคาไม่ได้', theme.GOLD, True)], [(why, TEXT, False)]], 3)
        league = (self.farming.data or {}).get('league') or 'Conquerors of Wraeclast'
        keys = [hotkeys.parse(self.overlay.keys.text[k]) for k in ('web', 'craft')]
        self.show_item(self.face(u, i, True), [k[1] for k in keys if k] or (0x11,))
        webbrowser.open(u.link(league) if u else rolls.similar(i, league))

    def face(self, u, i, opened):
        """The lines of the card, for panel.lines()"""
        plain, keys = '#d9d3e6', self.overlay.keys.text
        way = 'เปิดเว็บเทรดของใกล้กันให้แล้ว' if opened else f'กด {keys["web"]} หาของใกล้กันในเว็บเทรด' if keys['web'] else ''
        if i:
            ink = lambda n: theme.DIM if not n else theme.GREEN if n <= 2 else theme.GOLD if n <= 4 else theme.DIM
            top = sum(1 for m in i.mods if m.tier and m.tier <= 2)
            lines = [[(i.name or i.base, TEXT, True), (f'   ม็อดชั้นสูง {top} อัน' if top else '   ไม่มีม็อดชั้นสูง', theme.GREEN if top > 2 else theme.GOLD if top else theme.DIM, True)]]
            lines += [[(f'T{m.tier}   ' if m.tier else '–   ', ink(m.tier), True), (runwin.cut(re.sub(r'\([^)]*\)', '', m.text).replace('\n', ' / '), 60), plain, False)] for m in i.mods]
            return lines + ([[(way + (f' · {keys["craft"]} หน้าคราฟต์' if keys['craft'] and not opened else ''), theme.DIM, False)]] if way else [])
        rd, part = self.overlay.reader, u.part
        it = rd and rd.items.get(u.name)
        ink = lambda p: theme.DIM if p is None else theme.GREEN if p >= rolls.HIGH else theme.GOLD if p >= rolls.MIDDLE else theme.RED
        lines = [[(u.name or u.base, TEXT, True)] + ([(f'   โรล {part:.0f}%', ink(part), True)] if part is not None else [])]
        lines += [[(f'{r.part:.0f}%   ', ink(r.part), True), (runwin.cut(r.line, 60), plain, False)] for r in u.rolls if r.part is not None]
        if it:
            lines.append([('แบบทั่วไปราว ', theme.DIM, False), (self.price_of(it['chaos']), theme.GOLD, True)])
        lines.append([('โรลสูง ขายได้แพงกว่าราคาทั่วไป' if part >= rolls.HIGH else 'โรลกลางๆ เช็คราคาก่อนขาย' if part >= rolls.MIDDLE else 'โรลต่ำ ใกล้ราคาทั่วไป', TEXT, False)] if part is not None else
                     [('ไม่มีช่วงโรลในข้อความ ให้กด Ctrl+Alt+C แทน Ctrl+C', TEXT, False)])
        return lines + ([[(way, theme.DIM, False)]] if way else [])

    def all_prices(self):
        try:
            return prices.by_name(self.league)
        except (OSError, ValueError, TypeError):
            return {}

    def begin(self, key, level, name=''):
        """The start page of a farm, with the set that was used."""
        c = farm.CONTENT[key]
        kind = next((x[0] for x in farm.STYLES.get(key, ()) if farm.named(key, x[0]) == name), None)
        if kind:
            self.farming.save_settings(kinds={**self.farming.settings().get('kinds', {}), key: kind})
        self.page('farm')
        self.farming.read(c)
        if level in farm.LEVELS:
            self.farming.pick_set(c, level)

    def open_day(self, day):
        """The maps of a day in the log of everything, or all its days."""
        self.logging.view, self.logging.every, self.logging.day, self.logging.whole, self.logging.at = None, True, day, False, 0
        self.page('log')

    def see_stash(self, key, details):
        w = self.logging.wealth
        if w and self.overlay.reader and w.see(key, details, self.all_prices(), self.overlay.reader.divine) and self.showing == 'log' and self.logging.every == 'stash':
            self.logging.show()

    def rates(self):
        r = self.overlay and self.overlay.reader
        return {'divine': r.divine, 'exalted': r.exalted} if r else {'divine': 25, 'exalted': .1}

    def price_of(self, chaos):
        r = self.overlay and self.overlay.reader
        return overlay.price_text(chaos, *(r.divine, r.exalted) if r else (25, .1))[0]

    def build(self):
        r = self.root
        r.title(NAME)
        r.iconbitmap(default=str(pathlib.Path(__file__).parent / 'logo.ico'))
        r.configure(bg=BG)
        theme.combo_style(r, ttk)
        theme.thai_keys(r)
        r.columnconfigure(0, weight=1)
        r.rowconfigure(1, weight=1)
        head, middle, right = (tk.Frame(r, bg=BG) for _ in range(3))
        head.grid(row=0, column=0, columnspan=2, sticky='ew', padx=14, pady=(12, 4))
        middle.grid(row=1, column=0, sticky='nsew', padx=(14, 7), pady=(4, 12))
        right.grid(row=1, column=1, sticky='nsew', padx=(7, 14), pady=(4, 12))
        self.middle, self.right, self.narrow, self.side = middle, right, False, False      # a narrow window shows the live numbers in place of the page, on a button
        self.pages, self.tabs = {}, {}
        for k, name in (('home', 'Dashboard'), ('farm', 'ฟาร์ม'), ('log', 'ประวัติ'), ('build', 'Build'), ('convert', None), ('predict', None), ('craft', None), ('settings', '⚙')):
            self.pages[k] = tk.Frame(middle, bg=BG)
            if not name:
                continue
            self.tabs[k] = theme.Button(head, text=name, command=lambda k=k: self.page(k), size=13, padx=24 if k != 'settings' else 14, pady=6)
            self.tabs[k].pack(side='right' if k == 'settings' else 'left', padx=(6, 0) if k == 'settings' else (0, 6))
        self.more = theme.Button(head, text='เพิ่มเติม ▾', command=self.open_more, size=13, padx=20, pady=6)
        self.more.pack(side='left', padx=(0, 6))
        self.sign = ImageTk.PhotoImage(logo.wordmark(30, BG), master=r)
        self.brand = tk.Label(head, image=self.sign, bg=BG, bd=0)
        self.brand.pack(side='left', padx=(18, 0))
        self.coin = theme.Button(head, text='1 dv = –', command=lambda: self.page('convert'), size=11, pady=6, padx=12, bg=SOFT, fg=GOLD)      # what a divine is worth, on every page
        self.live = theme.Button(head, text='ข้อมูลสด', command=lambda: theme.fader.over(r, lambda: self.show_side(not self.side)), size=11, pady=6, bg=SOFT, fg=TEXT)
        self.away = settings().get('panel') is False        # the live numbers were slid out of the window
        self.handle = tk.Label(r, text='›', bg=SOFT, fg=DIM, font=(theme.FONT, 13, 'bold'), cursor='hand2')
        self.handle.bind('<Button-1>', lambda e: self.slide())
        self.handle.bind('<Enter>', lambda e: self.handle.configure(bg=ON, fg='#ffffff'))
        self.handle.bind('<Leave>', lambda e: self.handle.configure(bg=SOFT, fg=DIM))
        self.sliding = False
        r.bind('<Configure>', lambda e: e.widget is r and self.fit(e.width), add='+')
        r.after_idle(lambda: self.show_side(False))
        self.switch = theme.Button(head, command=self.toggle, size=11, pady=6)
        self.switch.pack(side='right', padx=(6, 0))
        self.hush = theme.Button(head, command=lambda: self.set_quiet(not self.overlay.quiet), size=11, pady=6)
        self.hush.pack(side='right', padx=(6, 0))
        theme.Button(head, text='▣ โหมดเล่น', command=lambda: self.play.turn_on(), size=11, pady=6, bg=SOFT, fg=TEXT).pack(side='right', padx=(14, 0))
        self.listing = theme.Button(head, text='▣ Tablet', command=lambda: self.turn_tablets(self.listing), size=11, pady=6, bg=SOFT, fg=TEXT)      # the list as a small window, from every page
        self.listing.pack(side='right', padx=(14, 0))
        self.head = tk.Label(head, bg=BG, fg=TEXT, font=(theme.FONT, 12, 'bold'))
        self.head.pack(side='right')
        self.news = theme.Button(head, text='★ มีอัปเดต กดเปิดใหม่', command=self.click_version, size=11, pady=6, bg=GOLD, fg=BG)     # shown when there is one
        self.lamp = tk.Label(head, text='●', bg=BG, fg=DIM, font=(theme.FONT, 14))
        self.lamp.pack(side='right', padx=(0, 6))
        # the farm that goes on, to end it from any page
        self.current = tk.Frame(head, bg=BG)
        theme.Button(self.current, text='■ จบ', command=lambda: self.farming.rounds.now and self.farming.rounds.finish(True), size=11, pady=6, padx=12, bg='#c23a4e').pack(side='right', padx=(4, 0))
        self.farm_on = theme.Button(self.current, command=lambda: self.farming.rounds.now and self.farming.rounds.open(), size=11, pady=6, padx=14, bg=SOFT, fg=GOLD)
        self.farm_on.pack(side='right')
        self.farm_was = None
        self.crafting = craftwin.Window(r, self.pages['craft'], self.all_prices, self.price_of)
        self.farming = farmwin.Page(self.pages['farm'], self.price_of, self.crafting.data.names, settings, save_settings, self.all_prices, self.crafting.art, self.crafting.data.art, lambda: settings().get(LABELS[lang.GAME], {}), self.rates)
        self.logging = runwin.Log(self.pages['log'], self.farming.rounds)
        self.logging.on_open = lambda: self.page('log')
        self.farming.rounds.changed = self.show_current
        self.logging.falls, self.logging.hero = lambda: self.building.deaths_now(), self.build_now
        self.building = buildwin.Page(self.pages['build'], settings, save_settings)
        self.farming.hero = self.hero
        self.guessing = predictwin.Page(self.pages['predict'], self.price_of, self.crafting.data.names, settings, save_settings, self.crafting.art, self.crafting.data.art)
        self.money = convertwin.Page(self.pages['convert'], self.all_prices, self.crafting.data.names, settings, save_settings, self.crafting.art, self.crafting.data.art,
                                     lambda: self.league and prices.price_file(self.league).stat().st_mtime, self.again_now)
        self.crafting.others += [lambda: self.showing == 'convert' and self.money.show(), lambda: self.states.clear(), self.farming.fill, lambda: self.showing == 'predict' and self.guessing.show()]     # pictures came
        self.dash = dashwin.Dash(self.pages['home'], self.farming.rounds, self.logging, self.begin, self.open_day)
        self.money.held = self.held
        self.dash.moved = lambda: self.money.book and self.money.book.change()
        self.dash.convert = lambda: self.page('convert')
        self.watch()
        self.page('home')
        self.board = board.Board(r, right, self.price_of, self.crafting.data.names, settings, save_settings, self.farming.got)
        self.board.rounds, self.farming.rounds.board = self.farming.rounds, self.board
        self.board.journal.on_name = self.played
        self.play = playwin.Play(r, self.farming.rounds, self.board)
        self.cards = {'sell': panel.Panel(r, 'sell', settings, save_settings, monitors, lambda: self.card_off(self.parts['sell'], self.pick_parts, 'แนะนำราคาตอนตั้งขาย')),
                      'item': panel.Panel(r, 'item', settings, save_settings, monitors, lambda: self.card_off(self.flags['cards'], self.pick_options, 'การ์ดบอกโรล')),
                      'tablets': panel.Panel(r, 'tablets', settings, save_settings, monitors, self.tablets_off),
                      'tabletbar': panel.Panel(r, 'tabletbar', settings, save_settings, monitors, self.tablets_off)}
        self.cards['tabletbar'].snap = True
        self.lying = bool(settings().get('tablet_bar'))
        if settings().get('gadget'):
            r.after(1500, lambda: self.gadget.win or self.turn_tablets(self.listing))
        self.pip = pipwin.Pip(r, self.farming.rounds, settings, save_settings, monitors)
        self.play.pip, self.pip.whole = self.pip.turn_on, self.play.turn_on
        self.farming.rounds.pip = self.pip.turn_on
        self.farming.on_open = lambda: self.showing == 'farm' or self.page('farm')
        r.bind('<F11>', lambda e: r.attributes('-fullscreen', not r.attributes('-fullscreen')))
        r.bind('<Escape>', lambda e: self.play.turn_on(False) if self.play.frame else r.attributes('-fullscreen', False))
        self.fill_settings(self.pages['settings'])

    def fit(self, width):
        if (width < 1700) != self.narrow:
            self.narrow = width < 1700
            self.live.pack(side='right', padx=(8, 0), before=self.switch) if self.narrow else self.live.pack_forget()
            self.head.configure(font=(theme.FONT, 10 if self.narrow else 12, 'bold'))
            self.brand.pack_forget() if self.narrow else self.brand.pack(side='left', padx=(18, 0))     # still in the title of the window
            self.show_side(False)

    def show_current(self):
        """The farm that goes on, at the top of every page. What is recorded without being told needs no end."""
        x = self.farming.rounds
        n = x.now if not x.by_itself else None
        if n:
            put(self.farm_on, text=('● ' if n['going'] else '❚❚ ') + runwin.cut(x.title(n), 10 if self.root.winfo_width() < 1600 else 26))
        words = not (n and self.root.winfo_width() < 1600)      # no room for both: the lamp says it alone
        if words != bool(self.head.winfo_manager()):
            self.head.pack(side='right', before=self.lamp) if words else self.head.pack_forget()
        if bool(n) != bool(self.current.winfo_manager()):
            self.current.pack(side='right', padx=(0, 16)) if n else self.current.pack_forget()
        now, was = n and n['start'], self.farm_was
        self.farm_was = now
        if was and now != was and self.showing in ('log', 'home'):      # its last map is in the lists now
            (self.logging if self.showing == 'log' else self.dash).show()

    def pick_soft(self, save=True):
        theme.fader.on = self.soft.get()
        if save:
            save_settings(soft=self.soft.get())

    def show_side(self, on):
        self.side = on and self.narrow
        self.live.configure(bg=ON if self.side else SOFT)
        self.right.grid_forget()
        self.middle.grid_forget()
        gone = self.away and not self.narrow
        if not self.side:
            self.middle.grid(row=1, column=0, sticky='nsew', padx=(14, 18 if gone else 7), pady=(4, 12))
        if self.side or not self.narrow and not gone:
            self.right.grid(row=1, column=0 if self.side else 1, columnspan=2 if self.side else 1, sticky='nsew', padx=(14 if self.side else 7, 14), pady=(4, 12))

        self.hold()

    def hold(self):
        """The handle between the page and the live numbers, or at the edge of the window when they are away"""
        if self.narrow:
            return self.handle.place_forget()
        self.handle.configure(text='‹' if self.away else '›')
        if self.away:
            self.handle.place(relx=1, x=-15, rely=.5, width=15, height=74, anchor='w')
        else:
            self.handle.place(in_=self.right, x=-14, rely=.5, width=13, height=74, anchor='w', bordermode='outside')
        self.handle.lift()

    def slide(self):
        """The live numbers go out of the window at the right, or come back. The page changes its width once, not at every step."""
        if self.sliding or self.narrow:
            return
        r, p = self.root, self.right
        self.sliding, out = True, not self.away
        self.away = out
        save_settings(panel=not out)
        if out:
            r.update_idletasks()
            x, y, w, h = p.winfo_x(), p.winfo_y(), p.winfo_width(), p.winfo_height()
            self.lane = w, h, r.winfo_width() - x - w, y
        elif not hasattr(self, 'lane'):
            r.update_idletasks()
            self.lane = p.winfo_reqwidth(), self.middle.winfo_height(), 14, self.middle.winfo_y()
        w, _, gap, y = self.lane
        h = self.middle.winfo_height()
        full = r.winfo_width()
        first, last = (full - w - gap, full) if out else (full, full - w - gap)
        self.handle.place_forget()

        def end():
            p.place_forget()
            self.sliding = False
            theme.fader.over(self.middle, lambda: (self.show_side(False), r.update_idletasks(), self.states.pop(self.showing, None), self.swap(self.showing)))
        if not theme.fader.on:
            return end()
        p.grid_forget() if out else None
        r.columnconfigure(1, minsize=w + 7 + gap if out else 0)        # the page keeps its width until the end
        p.place(x=first, y=y, width=w, height=h)
        p.lift()
        began = time.perf_counter()

        def step():
            t = min(1, (time.perf_counter() - began) / .22)
            p.place_configure(x=round(first + (last - first) * (1 - (1 - t) ** 3)))
            if t < 1:
                return r.after(10, step)
            r.columnconfigure(1, minsize=0)
            end()
        step()

    def open_more(self):
        if self.menu and self.menu.winfo_exists():
            return self.close_more()
        m = self.menu = theme.card(self.root, padx=8, pady=8)
        for k, name in MORE.items():
            on = k == self.showing
            theme.Button(m, text=name, command=lambda k=k: (self.close_more(), self.page(k)), size=13, pady=7, padx=24, bg=ON if on else CARD, fg='#ffffff' if on else TEXT).pack(fill='x', pady=1)
        m.place(x=self.more.winfo_rootx() - self.root.winfo_rootx(), y=self.more.winfo_rooty() - self.root.winfo_rooty() + self.more.winfo_height() + 6)
        theme.settle(m)
        m.lift()
        self.leave = self.root.bind('<Button-1>', lambda e: str(e.widget).startswith((str(m), str(self.more))) or self.close_more(), add='+')

    menu = None

    def close_more(self):
        if self.menu:
            self.menu.destroy()
            self.menu = None
            self.root.unbind('<Button-1>', self.leave)

    showing = None

    def swap(self, key):
        self.showing, new = key, self.pages[key]
        if not new.winfo_manager():      # under the one that is seen, until it is finished
            new.place(x=0, y=0, relwidth=1, relheight=1)
            new.lower()
            new.update_idletasks()
        its = self.drawn_by(key)
        if its and self.state(key) != self.states.get(key):      # else it is as it was left: nothing to draw
            its.show()
        theme.settle(new)
        new.lift()
        for f in self.pages.values():
            if f is not new:
                f.place_forget()

    def drawn_by(self, key):
        return {'home': self.dash, 'farm': self.farming, 'convert': self.money, 'predict': self.guessing, 'log': self.logging, 'build': self.building}.get(key)

    def watch(self):
        """Remembers for each page what it was drawn from, whoever draws it."""
        self.states = {}
        for key in ('home', 'farm', 'convert', 'predict', 'log', 'build'):
            its = self.drawn_by(key)

            def show(key=key, draw=its.show):
                draw()
                self.states[key] = self.state(key)
            its.show = show

    def state(self, key):
        """What a page shows, short: when it is another one, the page has to be drawn again."""
        r, store, w = self.rates(), self.farming.rounds.store, self.logging.wealth
        out = [self.middle.winfo_width(), self.middle.winfo_height(), round(r['divine'], 1), round(r['exalted'], 3), len(self.farming.pictures), time.strftime('%x')]
        if key in ('home', 'log', 'farm'):
            live = store.live
            out += [hash(repr([x.d for x in store.past])), live and (id(live), live.d['count'], round(live.net, 1)), w and hash(repr(w.d['points'][-3:]))]
        if key == 'log':
            g = self.logging
            out += [str(g.view)[:80], g.every, g.day, g.at, g.only, g.whole, settings().get('log_look')]
        elif key == 'farm':
            f = self.farming
            out += [f.reading and f.reading.key, f.counting, f.data and f.data['time'], hash(repr([settings().get(k) for k in settings() if k != 'page']))]
        elif key == 'build':
            b = self.building
            out += [hash(repr(b.store.all)), hash(repr(b.heroes.d)), b.duel, b.falling, b.part, b.mapped, b.stage.winfo_width(), len(b.falls.store.all)]
        elif key == 'convert':
            out += [self.league, self.due]
        elif key == 'predict':
            out += [id(self.guessing.forecast), hash(repr(self.guessing.record and self.guessing.record.score()))]
        return out

    def see_rates(self, league):
        """After a download: remembers what a divine is worth, and tells when that moved much."""
        m, b = self.money, self.board
        if not m.book or m.book.league != league:
            m.book = rates.Book(league)
            if len(m.book.d['points']) < 2:
                w = self.logging.wealth
                m.book.seed([(r.d['s'], r.d['divine']) for r in self.farming.rounds.store.past if league == prices.LEAGUE] + [(p[0], p[2]) for p in (w.d['points'] if w else [])] +
                            [(t, names.get('Divine Orb')) for t, names in b.history.entries[:-1]])
        moved = m.book.add(self.overlay.reader.divine, self.overlay.reader.exalted)
        m.book.today(b.history.entries)
        if moved:
            old, new, hours = moved
            b.say('rich' if new > old else 'death', f'‼ Divine {"ขึ้น" if new > old else "ลง"} {abs(new / old - 1):.0%} ใน {max(1, hours):.0f} ชม.: {old:.1f} → {new:.1f} chaos')
            if settings().get('sound', True):
                overlay.beep()

    def held(self):
        """{currency: pieces} in the stash tabs that were read"""
        w = self.logging.wealth
        return {n: c for n, c, _ in w.items({})} if w else {}

    def again_now(self):
        """New prices, asked for by a click. False: it is too soon, or on its way."""
        if self.busy or time.monotonic() - self.tried < RETRY:
            return False
        self.start()
        return True

    def page(self, key):
        if self.side:
            self.show_side(False)
        key = key if key in self.pages else 'farm'
        for k, b in self.tabs.items():
            b.configure(bg=ON if k == key else SOFT, fg='#ffffff' if k == key else DIM)
        self.more.configure(text=f'{MORE[key]} ▾' if key in MORE else 'เพิ่มเติม ▾', bg=ON if key in MORE else SOFT, fg='#ffffff' if key in MORE else DIM)
        if self.showing == key or not self.showing:
            self.states.pop(key, None)
            self.swap(key)
        else:
            head = self.head.master
            head.update_idletasks()     # the button answers at once
            theme.fader.over(self.middle, lambda: self.swap(key), key=key, was=self.showing)
        if key != 'settings':
            save_settings(page=key)

    def fill_settings(self, page):
        """Everything that is set once and left alone."""
        page.columnconfigure((0, 1), weight=1, uniform='s')
        r, other = tk.Frame(page, bg=BG), tk.Frame(page, bg=BG)
        r.grid(row=0, column=0, sticky='new', padx=(0, 14))
        other.grid(row=0, column=1, sticky='new', padx=(14, 0))
        self.sub = self.text(r, 11, DIM, wrap=600)
        self.text(r, 12, ACCENT, True, value='แสดงราคาในเกมที่')
        shown = settings().get('show', {})
        self.parts, self.example = {}, None
        box = theme.card(r, padx=10, pady=6)
        box.pack(fill='x', pady=(0, 6))
        for i, (k, name) in enumerate(PARTS):
            v = self.parts[k] = tk.BooleanVar(value=shown.get(k, True) is not False)
            row = tk.Frame(box, bg=CARD)
            row.grid(row=i // 2, column=i % 2, sticky='ew', padx=4, pady=1)
            box.columnconfigure(i % 2, weight=1, uniform='c')
            theme.check(row, name, v, self.pick_parts, size=11).pack(side='left')
            if (pathlib.Path(__file__).parent / f'example-{k}.png').exists():
                theme.Button(row, text='ดู', command=lambda k=k: self.show_example(k), size=8, pady=1, padx=8, bg=SOFT, fg=TEXT).pack(side='right')

        self.text(r, 12, ACCENT, True, value='ของราคาต่ำ')
        saved = settings().get('least')
        self.least = theme.Combobox(r, state='readonly', values=list(LEAST), font=(theme.FONT, 10), width=38)
        self.least.set(next((n for n, v in LEAST.items() if v == saved), next(iter(LEAST))))
        self.least.pack(fill='x', pady=(2, 10))
        self.least.bind('<<ComboboxSelected>>', self.pick_options)
        self.text(r, 12, ACCENT, True, value='ของแพง (กรอบแดงตั้งแต่ 1 divine)')
        saved = settings().get('high', 'divine')
        self.high = theme.Combobox(r, state='readonly', values=list(HIGH), font=(theme.FONT, 10), width=38)
        self.high.set(next((n for n, v in HIGH.items() if v == saved), 'เน้นตั้งแต่ 1 divine'))
        self.high.pack(fill='x', pady=(2, 4))
        self.high.bind('<<ComboboxSelected>>', self.pick_options)
        self.flags = {}
        for k, name in (('stack', 'คิดราคาทั้งกอง'), ('sums', 'แสดงยอดรวมกระเป๋าและแท็บ Stash'), ('sound', 'เสียงเตือนของแพงใน Ritual'), ('coins', 'ราคาในเกมใช้รูปเหรียญแทน c d ex'), ('cards', 'ก๊อปไอเทม (Ctrl+Alt+C) ค้างไว้ เพื่อดูการ์ดบอกโรลในเกม')):
            v = self.flags[k] = tk.BooleanVar(value=settings().get(k, k != 'coins') is not False)
            theme.check(r, name, v, self.pick_options).pack(fill='x')
        v = self.soft = tk.BooleanVar(value=settings().get('soft', True) is not False)
        theme.check(r, 'ภาพเคลื่อนไหว: โลโก้ตอนเปิด และตอนเปลี่ยนหน้า', v, self.pick_soft).pack(fill='x')
        self.pick_soft(save=False)
        w = tk.Frame(r, bg=BG)
        w.pack(fill='x', pady=(10, 0))
        self.arranging = theme.Button(w, text='จัดตำแหน่งการ์ดในเกม', command=self.arrange, size=12, pady=6, padx=16, bg=SOFT, fg=TEXT)
        self.arranging.pack(side='left')
        theme.help(w, 'การ์ดแนะนำราคาตอนขาย และการ์ดบอกโรล (Ctrl+Alt+C)\nลากไปวางตรงไหนก็ได้ ชี้ที่การ์ดจะมีปุ่มปรับความเข้ม ขนาด ล็อก และปิด\nหมุนลูกกลิ้งบนการ์ด = ปรับความเข้ม', padx=8)
        r = other
        self.text(r, 12, ACCENT, True, value='ภาษาและจอ')
        box = theme.card(r, padx=12, pady=8)
        box.pack(fill='x', pady=(2, 10))
        box.columnconfigure(1, weight=1)
        now = settings()
        screens = {'อัตโนมัติ': None, **{f'จอ {i}: {w} × {h}' + (' (หลัก)' if first else ''): i for i, (_, _, w, h, first) in enumerate(monitors(), 1)}}
        self.start_with = {}
        for i, (key, name, options, saved) in enumerate((('ui', 'ภาษาโปรแกรม', tongue.CHOICES, now.get('ui', tongue.UI)), ('game_lang', 'ภาษาในเกม', lang.CHOICES, now.get('game_lang')), ('screen', 'โปรแกรมอยู่ที่', screens, now.get('screen')), ('size', 'ขนาดตัวหนังสือ', SIZES, now.get('size', 1)))):
            tk.Label(box, text=name, bg=CARD, fg=TEXT, font=(theme.FONT, 11)).grid(row=i, column=0, sticky='w', padx=(0, 12), pady=3)
            b = theme.Combobox(box, state='readonly', values=list(options), font=(theme.FONT, 10), width=26)
            b.set(next((n for n, v in options.items() if v == saved), 'อัตโนมัติ'))
            b.grid(row=i, column=1, sticky='ew', pady=3)
            b.bind('<<ComboboxSelected>>', lambda _, key=key, b=b, options=options: self.pick_start(key, options[b.get()], b))
            self.start_with[key] = saved
        tk.Label(box, text='ธีม', bg=CARD, fg=TEXT, font=(theme.FONT, 11)).grid(row=4, column=0, sticky='w', padx=(0, 12), pady=3)
        theme.Button(box, text='● ' + next(n for n, k in looks.NAMES.items() if k == theme.LOOK) + '   ▾', command=lambda: lookwin.Picker(self.root, self.use_look, settings().get('backdrop')), size=11, pady=5, padx=14, bg=SOFT, fg=ACCENT).grid(row=4, column=1, sticky='ew', pady=3)
        self.playing = tk.Label(box, bg=CARD, fg=DIM, font=(theme.FONT, 10), anchor='w', justify='left')
        self.playing.grid(row=5, column=0, columnspan=2, sticky='w', pady=(4, 0))
        self.anew = theme.Button(box, text='เปิดใหม่เพื่อใช้ค่าที่เลือก', command=self.restart, size=11, bg=GOLD, fg=BG)
        self.text(r, 12, ACCENT, True, value='ปุ่มลัด')
        box = theme.card(r, padx=12, pady=8)
        box.pack(fill='x', pady=(2, 10))
        box.columnconfigure(0, weight=1)
        self.key_buttons = {}
        for i, (a, name) in enumerate(hotkeys.ACTIONS.items()):
            tk.Label(box, text=name, bg=CARD, fg=TEXT, font=(theme.FONT, 11)).grid(row=i, column=0, sticky='w', pady=2)
            b = self.key_buttons[a] = theme.Button(box, text='–', command=lambda a=a: self.catch(a), size=11, pady=4, padx=14, bg=SOFT, fg=GOLD)
            b.grid(row=i, column=1, sticky='ew', padx=(8, 0), pady=2)
        row = tk.Frame(box, bg=CARD)
        row.grid(row=len(hotkeys.ACTIONS), column=0, columnspan=2, sticky='ew', pady=(6, 0))
        self.key_said = tk.Label(row, text='กดที่ปุ่มเพื่อเปลี่ยน', bg=CARD, fg=DIM, font=(theme.FONT, 10), anchor='w', justify='left', wraplength=420)
        self.key_said.pack(side='left')
        theme.Button(row, text='คืนค่าเดิม', command=self.usual_keys, size=10, pady=3, padx=10, bg=SOFT, fg=TEXT, bold=False).pack(side='right')
        self.text(r, 10, DIM, value='กฎของ GGG: กดปุ่ม 1 ครั้ง อ่านจอได้ 1 ครั้ง ย้ายของหรือเปลี่ยนแท็บแล้วให้กดอ่านใหม่ ราคาหายเมื่อกด Esc, Space เดินออก หรือครบ 1 นาที')
        self.text(r, 12, ACCENT, True, value='ลีก')
        self.box = theme.Combobox(r, state='disabled', font=(theme.FONT, 10), width=38)
        self.box.pack(fill='x', pady=(2, 10))
        self.box.bind('<<ComboboxSelected>>', self.choose)
        self.price = self.text(r, 12, TEXT)
        self.again = theme.Button(r, text='อัปเดตราคาตอนนี้', command=lambda: self.start(True), bg=SOFT, fg=TEXT)
        self.again.pack(fill='x', pady=(8, 14))
        self.text(r, 10, GREEN, value=SAFE)
        self.ver = theme.Button(r, command=self.click_version, size=9, bold=False, pady=4)
        self.ver.pack(fill='x', pady=(12, 8))
        self.text(r, 10, DIM, value=NAME + '\nดัดแปลงจาก drydream/priceoverlay (MIT)')
        self.text(r, 10, DIM, value='ราคาจาก poe2scout.com และ poe.ninja · โปรแกรมนี้ไม่เกี่ยวข้องและไม่ได้รับการรับรองจาก Grinding Gear Games')

    @staticmethod
    def text(parent, size, colour, bold=False, value='', wrap=380):
        w = tk.Label(parent, text=value, bg=parent['bg'], fg=colour, justify='left', anchor='w', wraplength=wrap,
                     font=(theme.FONT, size, 'bold' if bold else 'normal'))
        w.pack(fill='x', pady=1)
        return w

    # ---- keys

    catching = None     # (action, None or the combination that is held)

    def key_names(self):
        k = self.overlay.keys
        for a, b in self.key_buttons.items():
            put(b, text=k.text[a] or 'ไม่ใช้', bg=SOFT, fg=GOLD if k.text[a] else DIM)
        self.crafting.key = k.label('craft')
        self.crafting.key_name()

    def catch(self, action):
        """Waits for the next key and takes it for this."""
        if self.catching:
            self.key_names()
        first = not self.catching
        self.catching, self.overlay.keys.paused = action, True
        put(self.key_buttons[action], text='กดปุ่มที่ต้องการ…', bg=ON, fg='#ffffff')
        put(self.key_said, text='กดปุ่มหรือชุดปุ่มใหม่ เช่น Ctrl+1 หรือปุ่มข้างเมาส์ · Backspace = ไม่ใช้ · Esc = ยกเลิก', fg=TEXT)
        if first:
            self.waiting = True         # keys that are held now do not count
            self.root.after(30, self.caught)

    def caught(self):
        if not self.catching:
            return
        now, stop, none = hotkeys.caught(overlay.down), overlay.down(hotkeys.ESCAPE), overlay.down(hotkeys.BACK)
        if self.waiting:
            self.waiting = bool(now or stop or none)
        elif not overlay.in_front(self.root.title()) or self.showing != 'settings' or stop:
            return self.caught_done('ยกเลิกแล้ว ใช้ปุ่มเดิม', DIM)
        elif none:
            return self.new_key(self.catching, '')
        elif now:
            wrong = self.overlay.keys.problem(self.catching, now)
            if not wrong:
                return self.new_key(self.catching, now)
            put(self.key_said, text=wrong, fg=RED)
            self.waiting = True
        self.root.after(30, self.caught)

    def new_key(self, action, text):
        k = self.overlay.keys
        k.text[action] = text
        save_settings(keys=dict(k.text))
        self.caught_done(f'{hotkeys.ACTIONS[action]}: ' + (text or 'ไม่ใช้ปุ่มลัด'), GREEN)

    def caught_done(self, text, colour):
        k = self.overlay.keys
        self.catching, k.paused, k.held = None, False, set(hotkeys.ACTIONS)       # the key is still down
        self.key_names()
        put(self.key_said, text=text, fg=colour)

    def usual_keys(self):
        self.overlay.keys.text = dict(hotkeys.USUAL)
        save_settings(keys=None)
        self.caught_done('คืนค่าเดิมแล้ว', GREEN)

    def set_quiet(self, quiet):
        self.overlay.hush(quiet)
        save_settings(quiet=quiet)

    def toggle(self):
        self.overlay.toggle()

    def pick_start(self, key, value, box):
        """A choice that counts from the next start."""
        box.selection_clear()
        save_settings(**{key: value})
        now = settings()
        if any(now.get(k, {'size': 1, 'ui': tongue.UI}.get(k)) != v for k, v in self.start_with.items()):
            self.anew.grid(row=6, column=0, columnspan=2, sticky='ew', pady=(8, 0))
        else:
            self.anew.grid_forget()

    def use_look(self, look, picture=None):
        save_settings(look=look, backdrop=picture)
        self.restart()

    def restart(self):
        self.farming.rounds.store.save()
        self.version = 'restart'

    def pick_parts(self):
        self.overlay.parts = {k: v.get() for k, v in self.parts.items()}
        self.overlay.clear()
        save_settings(show=self.overlay.parts)

    def pick_options(self, _=None, save=True):
        self.least.selection_clear()
        self.high.selection_clear()
        new = {'least': LEAST[self.least.get()], 'high': HIGH[self.high.get()], **{k: v.get() for k, v in self.flags.items()}}
        for k, v in new.items():
            setattr(self.overlay, k, v)
        self.overlay.clear()        # the next key press shows them the new way
        if save:
            save_settings(**new)

    def show_example(self, part):
        """A picture of what the labels look like on that part, until the user closes it. One at a time."""
        w = self.window('ตัวอย่าง: ' + dict(PARTS)[part])
        row = tk.Frame(w, bg=BG)
        row.pack()
        w.pictures = []     # kept, or Tk shows nothing
        for ui, name in (('', 'เมาส์ + คีย์บอร์ด'), ('-pad', 'จอย')):
            f = pathlib.Path(__file__).parent / f'example-{part}{ui}.png'
            if f.exists():
                col = tk.Frame(row, bg=BG, padx=4)
                col.pack(side='left', anchor='n')
                tk.Label(col, text=name, bg=BG, fg=GOLD, font=(theme.FONT, 10, 'bold')).pack(pady=(0, 4))
                w.pictures.append(tk.PhotoImage(file=str(f)))
                tk.Label(col, image=w.pictures[-1], bg=BG).pack()
        tk.Label(w, text='ป้ายราคาจะขึ้นทับแบบนี้ ราคาในภาพเป็นตัวอย่าง', bg=BG, fg=DIM, font=(theme.FONT, 9)).pack(pady=(8, 4))
        self.button(w, 'ปิด', w.destroy)

    def window(self, title):
        """A dark window beside the control window; the one open before closes. One at a time."""
        if self.example and self.example.winfo_exists():
            self.example.destroy()
        w = self.example = tk.Toplevel(self.root, bg=BG, padx=12, pady=12)
        w.title(title)
        w.resizable(False, False)
        w.geometry(f'+{self.root.winfo_rootx() + 440}+{self.root.winfo_rooty() + 40}')
        w.transient(self.root)
        theme.dark_title(w)
        return w

    @staticmethod
    def button(parent, text, command, colour=CARD):
        theme.Button(parent, text=text, command=command, size=11, bg=SOFT if colour == CARD else colour, fg=TEXT if colour == CARD else '#ffffff').pack(fill='x', pady=(4, 0))

    def show_notes(self, head, notes, install=False):
        """Release notes: before an update with a button to install it, or after one."""
        w = self.window(f'{NAME} · มีอะไรใหม่')
        card = tk.Frame(w, bg=CARD, padx=16, pady=12)
        card.pack(fill='x')
        tk.Label(card, text=head, bg=CARD, fg=GOLD, font=(theme.FONT, 14, 'bold'), anchor='w').pack(fill='x')
        body = tk.Frame(w, bg=BG, pady=8)
        body.pack(fill='x')
        for line in filter(None, (tongue.notes(notes) or 'ไม่มีรายละเอียด').splitlines()):
            bullet = line.startswith('- ')
            tk.Label(body, text='•  ' + line[2:] if bullet else line, bg=BG, fg=TEXT if bullet else GOLD, anchor='w', justify='left', wraplength=420,
                     font=(theme.FONT, 10, 'normal' if bullet else 'bold')).pack(fill='x', padx=(10 if bullet else 0, 0), pady=(0 if bullet else 8, 0))
        if install:
            self.button(w, 'อัปเดตเลย', lambda: (w.destroy(), self.start_install()), GOLD)
            self.button(w, 'ไว้ก่อน', w.destroy)
        else:
            self.button(w, 'ปิด', w.destroy)

    def click_version(self):
        if self.version == 'files':
            self.restart()
        elif self.version == 'failed' or self.version == 'new' and update.FROZEN and not update.SINGLE:     # that page has the notes too
            webbrowser.open(f'https://github.com/{update.HOME}' if update.OWN else update.PAGE)
        elif self.version == 'new':
            self.show_notes(f'มีเวอร์ชันใหม่ {self.new["tag"]}', self.new['notes'], install=True)
        else:
            self.check_version()

    def start_install(self):
        if self.version == 'new':
            self.version = 'install'
            threading.Thread(target=self.install, daemon=True).start()

    def check_version(self):
        self.version = 'check'
        threading.Thread(target=self.look, daemon=True).start()

    def look(self):
        try:
            self.new = update.fresh() if update.OWN else update.check()
            self.version = 'new' if self.new else 'latest'
        except Exception as e:
            print('version check failed:', e)
            self.version = 'unknown'

    def read_notes(self):
        try:
            self.whatsnew = update.notes() or 'ไม่มีรายละเอียด'
        except Exception as e:
            print('release notes failed:', e)

    def install(self):
        try:
            update.renew(self.new) if update.OWN else update.install(self.new)
            self.version = 'restart'
        except Exception as e:
            print('update failed:', e)
            self.version = 'failed'

    def choose(self, _):
        slug = self.names[self.box.get()]
        self.box.selection_clear()
        if slug != self.league:
            self.league = slug
            self.overlay.reader = None      # never show prices of the other league
            save_settings(league=slug)
            self.start()

    def start(self, full=False):
        """full: also read icons of items that are new on the price sites; the automatic one only changes prices, so the game never stutters."""
        if not self.busy:
            self.busy, self.progress, self.tried = True, '', time.monotonic()
            threading.Thread(target=self.work, args=(self.league, self.overlay.reader and self.overlay.reader.h, bool(self.overlay.reader) and not full), daemon=True).start()

    def work(self, league, height, quick=False):
        """Download in the background. tkinter is not thread-safe, so results wait in self.done for poll()."""
        names, reader, fresh = None, None, False
        try:
            if not self.names:
                names = prices.leagues()
        except Exception as e:
            print('league list failed:', e)
        league = league or pick(names)
        f = prices.price_file(league)
        before = f.stat().st_mtime_ns if f.exists() else 0
        try:
            items = prices.load(league=league, progress=lambda n, total: setattr(self, 'progress', f'{n}/{total}'), icons=not quick)
            fresh = f.stat().st_mtime_ns != before      # load() falls back to the old file without an error
            reader = (items, prices.by_name(league)) if quick else overlay.Reader(items, prices.by_name(league))
            if height and not quick:
                reader.resize(height)       # slow, so not in the window's thread
        except Exception as e:
            print('price download failed:', e)
        try:
            called = next(n for n, slug in (names or self.names).items() if slug == league)
            self.farm = league, farm.load(league, called)
        except Exception as e:
            print('farm page failed:', e)
        self.done = league, names, reader, fresh

    def poll(self):
        if self.done:
            (league, names, reader, fresh), self.done, self.busy = self.done, None, False
            self.league, self.failed = league, not fresh
            if not self.logging.wealth or self.logging.wealth.league != league:
                self.logging.wealth = wealth.Wealth(league)
            if names:
                self.names = names
                self.box['values'] = list(names)
                self.box.set(next((n for n, s in names.items() if s == league), ''))
            if isinstance(reader, tuple):       # prices only
                self.overlay.reader.reprice(*reader)
            else:
                self.overlay.reader = reader or self.overlay.reader
            if fresh:
                self.board.prices(league, self.all_prices(), self.overlay.reader.divine)
                self.see_rates(league)
            if self.farm and self.farm[0] == league and self.overlay.reader:
                self.farming.update(self.farm[1], self.overlay.reader.divine)
                self.guessing.update(league, self.farm[1], self.overlay.reader.divine)
                if self.money.book:
                    d = self.farm[1]
                    self.money.book.week([i for its in d['items'].values() for i in its] + d.get('extra', []), d.get('time') or time.time())
            self.farm = None
            self.due = time.monotonic() + (REFRESH if fresh else RETRY)
            if self.showing == 'convert':
                self.money.show()
        if not self.busy and time.monotonic() >= self.due:
            self.start()
            if self.version in ('', 'latest', 'unknown'):
                self.check_version()
        if self.files and self.version in ('own', '', 'latest', 'unknown', 'new') and time.monotonic() >= self.look_at:
            self.look_at = time.monotonic() + 5
            try:
                now = update.stamp()
            except (OSError, ValueError):       # being replaced right now
                now = None
            if now and now != self.files and now == self.changed:       # and nothing more came in 5 s
                self.version = 'files'
            self.changed = now
        if self.version == 'restart':
            self.unlock()       # or the new program says it is already open
            update.restart()
            return self.root.quit()
        self.show()
        self.board.poll()
        if self.board.journal.key != self.zone:      # another place: windows of the game are closed
            self.zone = self.board.journal.key
            self.overlay.clear()
        self.play.tick()
        if self.gadget.win and time.monotonic() - self.listed > 1.5:
            self.show_tablets()
        if self.whatsnew:
            self.show_notes(f'อัปเดตเป็นรุ่น {self.mine} แล้ว', self.whatsnew)
            self.whatsnew = None
        self.root.after(200, self.poll)

    def show(self):
        o, rd = self.overlay, self.overlay.reader
        if rd or not o.on:
            head, sub, colour = STATUS[o.status]
        elif self.busy:
            head, sub, colour = 'กำลังโหลดราคา', f'รูปไอเทม {self.progress} (ครั้งแรกใช้เวลาสักครู่)' if self.progress else 'รอสักครู่', GOLD
        else:
            head, sub, colour = 'โหลดราคาไม่ได้', 'เช็กอินเทอร์เน็ต โปรแกรมจะลองใหม่เองใน 1 นาที', RED
        late = rd and self.failed and not self.busy     # the settings page says more
        put(self.head, text=head + (' · ' + sub if colour == RED else ' · ใช้ราคาเก่าอยู่' if late else ''), fg=RED if late else colour)
        if self.showing == 'home':
            self.dash.tick()
        put(self.news, text='★ มีอัปเดต กดเปิดใหม่' if self.version == 'files' else 'กำลังอัปเดต...' if self.version == 'install' else '★ มีเวอร์ชันใหม่ กดดู')
        some = self.version in ('files', 'new', 'install')
        if some != bool(self.news.winfo_manager()):
            self.news.pack(side='right', padx=(0, 14), after=self.lamp) if some else self.news.pack_forget()
        put(self.sub, text=sub.format(o.count, scan=o.keys.text['scan'] or 'ปุ่มอ่านราคา', bag=o.keys.text['bag'] or 'i'))
        put(self.switch, text=('เปิดอยู่' if o.on else 'ปิดอยู่') + o.keys.label('on'),
            bg=ON if o.on else SOFT, fg=TEXT)
        put(self.hush, text='ราคาในเกม: ปิด' if o.quiet else 'ราคาในเกม: เปิด', bg=SOFT if o.quiet else ON, fg=DIM if o.quiet else TEXT)
        put(self.lamp, fg=colour)
        if rd:
            moved = self.money.book and self.money.book.change()
            some = moved and abs(moved[0]) >= .01 and not self.narrow
            put(self.coin, text=f'1 dv = {rd.divine:.1f}c' + (f'  {"▲" if moved[0] > 0 else "▼"} {abs(moved[0]):.0%}' if some else ''), fg=(GREEN if moved[0] > 0 else RED) if some else GOLD)
        room = bool(rd) and not (self.narrow and (self.current.winfo_manager() or self.root.winfo_width() < 1600))
        if room != bool(self.coin.winfo_manager()):
            self.coin.pack(side='left', padx=(14, 0)) if room else self.coin.pack_forget()
        if rd:
            at = time.strftime('%d/%m %H:%M', time.localtime(prices.price_file(self.league).stat().st_mtime))
            old = self.failed and not self.busy
            put(self.price, text=f'1 Divine = {rd.divine:.1f} chaos · ' + (f'โหลดใหม่ไม่ได้ ใช้ราคาเก่า {at}' if old else f'ราคาเมื่อ {at}'), fg=RED if old else TEXT)
        else:
            put(self.price, text='ยังไม่มีราคา', fg=DIM)
        put(self.again, text='กำลังอัปเดต...' if self.busy else 'อัปเดตราคาตอนนี้',
            state='disabled' if self.busy or time.monotonic() - self.tried < RETRY else 'normal')
        text, bg, fg = VERSION_TEXT[self.version]
        put(self.ver, text=text.format(old=self.mine, new=self.new and self.new['tag']), bg=bg, activebackground=bg, fg=fg,
            state='disabled' if self.version in ('own', '', 'check', 'install') else 'normal')
        r = overlay.game_rect()
        if r:
            self.seen_game = r[2:]
        size = getattr(self, 'seen_game', None)
        put(self.playing, text='จอเกม: ' + (f'{size[0]} × {size[1]}' if size else 'ยังไม่เห็นเกม') + ' · ตรวจเอง ไม่ต้องตั้ง\nภาษาที่ใช้อยู่: ' + ('ไทย' if lang.GAME == 'th' else 'English'))
        put(self.box, state='readonly' if self.names and not self.busy else 'disabled')


def monitors():
    """[(x, y, w, h, primary)] of the part of every screen without the taskbar."""
    out = []

    class Info(ctypes.Structure):
        _fields_ = [('size', wintypes.DWORD), ('all', wintypes.RECT), ('work', wintypes.RECT), ('flags', wintypes.DWORD)]

    def one(handle, *_):
        i = Info(size=ctypes.sizeof(Info))
        if ctypes.windll.user32.GetMonitorInfoW(ctypes.c_void_p(handle), ctypes.byref(i)):
            out.append((i.work.left, i.work.top, i.work.right - i.work.left, i.work.bottom - i.work.top, bool(i.flags & 1)))
        return 1
    try:
        kind = ctypes.WINFUNCTYPE(ctypes.c_int, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_ssize_t)
        ctypes.windll.user32.EnumDisplayMonitors(None, None, kind(one), 0)
    except (AttributeError, OSError) as e:
        print('no list of screens:', e)
    return out


def place(root):
    """On the second screen when there is one: the game is on the first. Else in the middle of the only one."""
    found = monitors()
    now = settings()
    n, size = now.get('screen'), now.get('size', 1)
    if isinstance(n, int) and 1 <= n <= len(found):
        x, y, w, h, first = found[n - 1]
    else:
        x, y, w, h, first = min(found, key=lambda m: m[4]) if found else (0, 0, 1920, 1040, True)
    big = h / 1300 if h > 1300 else max(.72, h / 1020) if h < 1020 else 1        # letters as on a normal Full HD screen, whatever the first screen uses
    root.tk.call('tk', 'scaling', 4 / 3 * big * (size if size in SIZES.values() else 1))
    if first and w > 2000:
        root.geometry(f'1900x{min(1000, h - 60)}+{x + (w - 1900) // 2}+{y + 20}')
    else:
        root.geometry(f'{w - 40}x{h - 60}+{x + 10}+{y + 10}')
        try:
            root.state('zoomed')
        except tk.TclError:
            pass
    root.minsize(min(1360, w - 20), min(720, h - 60))


def put(widget, **new):
    """Change only what differs: a widget redraws on every configure."""
    new = {k: v for k, v in new.items() if str(widget[k]) != str(v)}
    if new:
        widget.configure(**new)


def settings():
    try:
        s = json.loads((prices.DIR / 'settings.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return tongue.read(s) if isinstance(s, dict) else {}


def save_settings(**new):
    prices.save(prices.DIR / 'settings.json', json.dumps(tongue.write({**settings(), **new})).encode())


def pick(names):
    """The league the user chose last time while it still runs, else the current softcore one."""
    saved = settings().get('league')
    known = list((names or {'': prices.LEAGUE}).values())
    # league list down: trust the saved one only if we have its prices, which also proves it is a real slug
    if saved in known or not names and isinstance(saved, str) and saved.isalnum() and prices.price_file(saved).exists():
        return saved
    return known[0]


def alone(kernel32, user32, wait=5):
    """The lock that says this program is open, or None when it is open already: then its window comes to the front.
    One that is closed but not gone yet, or stuck without a window, does not keep a new one from opening."""
    user32.FindWindowW.argtypes, user32.FindWindowW.restype = [ctypes.c_wchar_p, ctypes.c_wchar_p], ctypes.c_void_p
    for f in (user32.IsWindowVisible, user32.IsIconic, user32.IsHungAppWindow, user32.SetForegroundWindow):
        f.argtypes = [ctypes.c_void_p]
    user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    user32.MessageBoxW.argtypes = [ctypes.c_void_p, ctypes.c_wchar_p, ctypes.c_wchar_p, ctypes.c_uint]
    end = time.monotonic() + wait
    while True:
        lock = kernel32.CreateMutexW(None, False, NAME)
        if ctypes.get_last_error() != 183:      # ERROR_ALREADY_EXISTS
            return lock
        w = user32.FindWindowW('TkTopLevel', NAME)
        seen = w and user32.IsWindowVisible(w)
        if seen and not user32.IsHungAppWindow(w):
            if user32.IsIconic(w):
                user32.ShowWindow(w, 9)     # SW_RESTORE
            user32.SetForegroundWindow(w)
            return None
        if time.monotonic() > end:
            if not seen or user32.MessageBoxW(None, 'โปรแกรมที่เปิดอยู่ค้าง ไม่ตอบสนอง\n\nเปิดใหม่เลยไหม', NAME, 0x40034) == 6:       # yes and no, a warning, on top
                return lock
            return None
        kernel32.CloseHandle(lock)
        time.sleep(.2)


def leave(kernel32):
    """Ends at once. The usual way waits for downloads and for windows of other threads, and the program stayed in the memory without a window."""
    kernel32.TerminateProcess.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    sys.stdout and sys.stdout.flush()
    kernel32.TerminateProcess(ctypes.c_void_p(-1), 0)
    os._exit(0)


def main():
    if sys.stdout is None:      # started without a console: messages go to a file, a new one each start
        try:
            prices.DIR.mkdir(parents=True, exist_ok=True)
            sys.stdout = sys.stderr = open(prices.DIR / 'log.txt', 'w', encoding='utf-8', buffering=1)
        except OSError:
            pass
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
    kernel32 = ctypes.WinDLL('kernel32', use_last_error=True)
    kernel32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
    kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x4000)      # this program, below normal: the game goes first
    kernel32.CreateMutexW.restype, kernel32.CloseHandle.argtypes = ctypes.c_void_p, [ctypes.c_void_p]
    lock = alone(kernel32, ctypes.WinDLL('user32'))
    if not lock:
        leave(kernel32)
    taskbar.name_process()
    root = tk.Tk()
    root.protocol('WM_DELETE_WINDOW', root.quit)
    prices.backup()
    if 'ui' not in settings():
        save_settings(ui=tongue.UI)
    lang.choose(settings().get('game_lang'))
    root.configure(bg=BG)
    root.title(NAME)
    root.iconbitmap(default=str(pathlib.Path(__file__).parent / 'logo.ico'))
    place(root)
    theme.dark_title(root)
    theme.fader = soft.Fader()
    intro = None
    if settings().get('soft', True) is not False:
        try:
            intro = logo.Intro(root)
            intro.play()
        except (OSError, ValueError, tk.TclError) as e:     # only the opening; the program does without
            print('no opening:', e)
    try:
        app = App(root, lambda: kernel32.CloseHandle(lock))
    except Exception as e:
        traceback.print_exc()
        theme.fader.park()
        root.withdraw()
        messagebox.showerror(NAME, f'เปิดไม่ได้: {e}')
        leave(kernel32)
    root.update_idletasks()
    taskbar.pinnable(int(root.wm_frame(), 16))
    if intro:
        intro.leave()
    if theme.LOOK in looks.SCENES:
        try:
            import scene
            root.scene = scene.Scene(root, settings().get('backdrop'))
        except (AttributeError, OSError, ValueError, tk.TclError) as e:     # then the pages are just dark
            print('no moving picture:', e)
            root.attributes('-transparentcolor', '', '-alpha', 1)
            theme.fader.behind = None
    if theme.MOVING:
        import glow
        root.glow = glow.Lights(root)
    root.mainloop()
    try:
        root.withdraw()
        app.farming.rounds.store.save()
    except tk.TclError:
        pass
    leave(kernel32)


if __name__ == '__main__':
    main()
