"""The colours of every look, and a small picture of each to choose from. No window here.
The palettes with a name of their own are well known open ones (Dracula, Nord, Catppuccin, Tokyo Night, Gruvbox, Rose Pine, Everforest, Solarized),
fitted to this program: letters a little stronger where they were too faint to read on a card."""
import pathlib

from PIL import Image, ImageDraw, ImageFont

KEYS = 'BG', 'CARD', 'TEXT', 'DIM', 'ACCENT', 'GREEN', 'RED', 'BLUE', 'GOLD', 'EDGE', 'SOFT', 'ON', 'FROM', 'TO'      # FROM and TO: a main button, from left to right

NAMES = {'ม่วงดำ (เดิม)': 'violet', 'ม่วงดำ เรืองแสง แสงวิ่ง': 'neon', 'ม่วงเขียว เรียบ': 'calm', 'ม่วงเขียว กรอบเรืองแสง มุมทอง': 'flame', 'สไตล์ PoE ภาพเคลื่อนไหว': 'exile', 'Dracula ม่วงชมพู': 'dracula', 'Catppuccin Mocha นุ่มๆ': 'mocha', 'Tokyo Night น้ำเงินม่วง': 'tokyo',
         'Nord ฟ้าหิมะ': 'nord', 'Rosé Pine กุหลาบ': 'rose', 'Gruvbox น้ำตาลอุ่น': 'gruvbox', 'Everforest เขียวป่า': 'forest', 'พาสเทล กลางคืน': 'dream', 'พาสเทล หม่น ไม่แสบตา': 'dusk', 'พาสเทล ใสๆ น่ารัก': 'cute', 'Catppuccin Latte ขาวฟ้า': 'latte',
         'Solarized ครีม': 'cream'}
LIGHT = 'dusk', 'cute', 'latte', 'cream'
SCENES = 'exile',         # with a moving picture behind the pages, see scene.py
METAL = 'calm', 'flame', 'exile', 'neon'         # with corners of metal
CORNERS = {'neon': '#d9b8ff'}       # of another colour than brass
MOVING = 'neon',          # a light runs along the lines of the cards, see glow.py

SETS = {
    'violet': ('#0e0e11', '#1a1a20', '#f1eff5', '#a59fb4', '#cdbdff', '#5fe07a', '#ff7a7a', '#9bb4ff', '#ffc857', '#2d2a38', '#272631', '#7a26d6', '#8e2de2', '#6900b3'),
    'calm': ('#0b0d17', '#121a24', '#f2f5f7', '#98a3b3', '#c3a6ff', '#5fe3a1', '#ff7d7d', '#8fd0f5', '#f0c46c', '#26433f', '#1e2a36', '#6a3fd0', '#7440dc', '#1c8f7c'),
    'dracula': ('#1d1e28', '#282a36', '#f8f8f2', '#a7acc9', '#bd93f9', '#50fa7b', '#ff7272', '#8be9fd', '#ffb86c', '#44475a', '#383a4b', '#9250d8', '#cf4a9c', '#8450d6'),
    'mocha': ('#14141f', '#1e1e2e', '#cdd6f4', '#a0a8c6', '#cba6f7', '#a6e3a1', '#f38ba8', '#89b4fa', '#f9e2af', '#3b3c52', '#2d2e42', '#7e55cf', '#a05bd0', '#4f78d6'),
    'tokyo': ('#13141c', '#1e202e', '#c8d3f5', '#929bc4', '#bb9af7', '#9ece6a', '#f7768e', '#7aa2f7', '#e0af68', '#30364f', '#292e42', '#4668d0', '#3f73d8', '#8456cf'),
    'nord': ('#232831', '#2e3440', '#eceff4', '#aab5c9', '#88c0d0', '#a3be8c', '#e88f98', '#9dbfe3', '#ebcb8b', '#454f62', '#3b4252', '#4c74a6', '#4f79ad', '#3f8587'),
    'rose': ('#171521', '#211f30', '#e0def4', '#a19dbd', '#c4a7e7', '#8fd3b6', '#eb6f92', '#9ccfd8', '#f6c177', '#3d3952', '#2c2940', '#8a5bb5', '#c4577d', '#7a5cb8'),
    'gruvbox': ('#1d2021', '#2a2928', '#ebdbb2', '#b3a48e', '#e39ab0', '#b8bb26', '#fb6a56', '#8fb5a6', '#fabd2f', '#4c453f', '#3c3836', '#b0591c', '#c05a1c', '#8c6a14'),
    'forest': ('#20272b', '#2d353b', '#e2d8bf', '#a4ada0', '#8fcfa0', '#a7c080', '#ec8a8c', '#7fbbb3', '#dfc186', '#46535a', '#3a454b', '#4f8757', '#5b8a4a', '#34817a'),
    'exile': ('#0b0a0b', '#171311', '#eee3cd', '#b0a289', '#e0b972', '#93d07c', '#f27d66', '#93bbdb', '#ffcf6b', '#4a3a28', '#2c231a', '#93401f', '#b04a1f', '#7d2c1c'),
    'dream': ('#2a2534', '#363042', '#f0e6f2', '#b9acc4', '#e3b5ea', '#a5dfc0', '#f5a0b3', '#a9c8f2', '#f5d3a0', '#50475f', '#463e55', '#a8639f', '#c0648f', '#8466bd'),
    'dusk': ('#c6bccd', '#d5ccda', '#352b45', '#5c506d', '#6b3fa0', '#0f6344', '#a32847', '#2b5a96', '#7c4708', '#b9acc3', '#c3b6cd', '#a04a88', '#b8507f', '#7c55b8'),
    'cute': ('#f3ecf5', '#fdf8fb', '#4b4160', '#7f7391', '#8f5fc4', '#1f8a62', '#cc4767', '#3f78bd', '#b06a1c', '#e6d9ea', '#eadff0', '#c565a6', '#dd6d9f', '#9a70d8'),
    'latte': ('#e4e7ee', '#f4f6fa', '#4c4f69', '#6c6f85', '#8839ef', '#2c8420', '#d20f39', '#1e66f5', '#a8620a', '#cfd4e0', '#dbdfe9', '#8250df', '#8a4bea', '#2f6ff0'),
    'cream': ('#eee8d5', '#fdf6e3', '#43565d', '#6a7b80', '#6469bd', '#617000', '#cb3330', '#1f76b5', '#9a6a00', '#ddd5bf', '#e6dec9', '#2a7ab5', '#2478b4', '#1c8279')}
SETS['flame'] = SETS['calm']
SETS['neon'] = SETS['violet']


def mix(a, b, part):
    """a with a part of b"""
    x, y = ([int(c[i:i + 2], 16) for i in (1, 3, 5)] for c in (a, b))
    return '#%02x%02x%02x' % tuple(round(p + (q - p) * part) for p, q in zip(x, y))


def colours(look):
    """{name: colour} of a look, with those that follow from the others"""
    c = dict(zip(KEYS, SETS[look]))
    if look in LIGHT:
        c.update(WELL=mix(c['CARD'], c['BG'], .5), RAISED=mix(c['CARD'], c['SOFT'], .5), MARKED=mix(c['SOFT'], c['ACCENT'], .1), RIM=mix(c['SOFT'], c['ACCENT'], .16),
                 LEFT=mix(c['FROM'], c['CARD'], .45), RIGHT=mix(c['GREEN'], c['CARD'], .6))
    else:
        c.update(WELL=mix(c['BG'], '#000000', .22), RAISED=mix(c['CARD'], c['SOFT'], .6), MARKED=mix(c['SOFT'], c['ACCENT'], .14), RIM=mix(c['EDGE'], c['TEXT'], .06),
                 LEFT=mix(c['FROM'], c['CARD'], .35), RIGHT=mix(c['TO'], c['CARD'], .2))
    c.update({'violet': {'WELL': '#0b0b0e', 'RAISED': '#22212b', 'MARKED': '#34323f', 'RIM': None},
              'cute': {'LEFT': '#f0b0d0', 'RIGHT': '#a4d6cd'}}.get(look, {}))
    if look == 'exile':
        c.update(LEFT='#9a7440', RIGHT='#5b4325', RIM='#4c3b27')
    elif look == 'neon':
        c.update(WELL='#0b0b0e', RAISED='#22212b', MARKED='#34323f', RIM='#443a5e', LEFT='#b45cff', RIGHT='#6a2be0')
    elif look in METAL:
        c.update(WELL='#080c13', RAISED='#1a2531', MARKED='#22384a', RIM='#33505a', LEFT='#7054be', RIGHT='#34b084')
    return c


def preview(look, w, h, name=''):
    """A picture of a small window of the program in a look"""
    s, c, light = 3, colours(look), look in LIGHT
    im = Image.new('RGB', (w * s, h * s), c['BG'])
    here = pathlib.Path(__file__).parent
    if look in SCENES:
        art = Image.open(here / 'backdrop.jpg').convert('RGB')
        k = im.width / art.width
        art = art.resize((im.width, round(art.height * k)), Image.LANCZOS)
        im.paste(art, (0, im.height - art.height))
    d, u = ImageDraw.Draw(im), w * s / 300
    letters = {}

    def text(x, y, words, size, colour, anchor='lm', bold=True):
        f = letters.setdefault((size, bold), ImageFont.truetype(str(here / ('font-bold.ttf' if bold else 'font.ttf')), round(size * u)))
        d.text((x * u, y * u), words, font=f, fill=colour, anchor=anchor)

    def pill(x, y, wide, high, colour, words='', ink=None):
        box = [round(v * u) for v in (x, y, x + wide, y + high)]
        if isinstance(colour, tuple):
            size = box[2] - box[0], box[3] - box[1]
            across, mask = Image.linear_gradient('L').rotate(90).resize(size), Image.new('L', size, 0)
            ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), size[1] // 2, fill=255)
            im.paste(Image.composite(Image.new('RGB', size, colour[1]), Image.new('RGB', size, colour[0]), across), box[:2], mask)
        else:
            d.rounded_rectangle(box, round(high * u / 2), fill=colour)
        if words:
            text(x + wide / 2, y + high / 2, words, 9.5, ink, 'mm')

    def card(x, y, wide, high):
        box = [round(v * u) for v in (x, y, x + wide, y + high)]
        lined = look != 'violet'
        if not lined:
            return d.rounded_rectangle(box, round(8 * u), fill=c['CARD'], outline=c['EDGE'], width=round(u))
        size = box[2] - box[0], box[3] - box[1]
        across, mask = Image.linear_gradient('L').rotate(90).resize(size), Image.new('L', size, 0)
        ImageDraw.Draw(mask).rounded_rectangle((0, 0, size[0] - 1, size[1] - 1), round(8 * u), fill=255)
        im.paste(Image.composite(Image.new('RGB', size, c['RIGHT']), Image.new('RGB', size, c['LEFT']), across), box[:2], mask)
        d.rounded_rectangle([box[0] + round(1.2 * u), box[1] + round(1.2 * u), box[2] - round(1.2 * u), box[3] - round(1.2 * u)], round(7 * u), fill=c['CARD'])
        if look in ('flame', 'exile', 'neon'):
            for a, b, p, q in ((x, y, 1, 1), (x + wide, y, -1, 1), (x, y + high, 1, -1), (x + wide, y + high, -1, -1)):
                d.line([(a * u, (b + 14 * q) * u), (a * u, (b + 6 * q) * u), ((a + 6 * p) * u, b * u), ((a + 14 * p) * u, b * u)], fill=CORNERS.get(look, '#c49e5c'), width=round(1.6 * u))

    pill(10, 9, 62, 18, (c['FROM'], c['TO']), 'Farm', '#ffffff')
    pill(78, 9, 50, 18, c['SOFT'], 'Log', c['DIM'])
    pill(134, 9, 50, 18, c['SOFT'], 'Build', c['DIM'])
    for i, k in enumerate(('RED', 'GOLD', 'GREEN', 'BLUE', 'ACCENT')):
        d.ellipse([v * u for v in (230 + 12 * i, 13.5, 239 + 12 * i, 22.5)], fill=c[k])
    for x, small, big, k in ((10, 'Profit', '+4.2d', 'GREEN'), (106, 'Cost', '-15c', 'RED'), (202, 'Loot', '4.8d', 'GOLD')):
        card(x, 36, 88, 42)
        text(x + 10, 48, small, 9, c['DIM'], bold=False)
        text(x + 10, 64, big, 15, c[k])
    card(10, 86, 280, 74)
    text(22, 99, 'Last 7 days', 10, c['ACCENT'])
    pill(236, 91, 44, 16, c['SOFT'], 'More', c['TEXT'])
    bar = mix(c['GREEN'], c['CARD'], .45) if light else c['GREEN']
    for i, v in enumerate((9, 16, 12, 24, 18, 32, 27)):
        d.rounded_rectangle([a * u for a in (24 + 37 * i, 153 - v, 46 + 37 * i, 153)], round(3 * u), fill=bar)
    if h * 300 / w > 170:
        text(10, 174, name, 11.5, c['TEXT'])
    return im.resize((w, h), Image.LANCZOS)
