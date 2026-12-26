"""The language of the game: names of items and areas, search texts and item texts go by it. The language of the program itself: tongue.py."""
import os
import pathlib
import re

GAME = 'th'         # or 'en'; set once at the start, before the pages are built
CHOICES = {'อัตโนมัติ': None, 'ไทย': 'th', 'English': 'en'}


def detect():
    """What the settings file of the game says (only read), or None."""
    homes = {pathlib.Path(p) for p in (os.environ.get('USERPROFILE'), os.environ.get('OneDrive')) if p}
    files = [h / d / 'My Games' / 'Path of Exile 2' / 'poe2_production_Config.ini' for h in homes for d in ('Documents', 'เอกสาร')]
    for f in files:
        try:
            m = re.search(r'^\s*language\s*=\s*"?([\w-]+)', f.read_text(encoding='utf-8-sig', errors='ignore'), re.I | re.M)
        except OSError:
            continue
        if m:
            return 'th' if m[1].lower().startswith('th') else 'en'
    return None


def choose(saved):
    global GAME
    GAME = saved if saved in ('th', 'en') else detect() or 'th'
    return GAME


def names(thai):
    """{English name: name to show}"""
    return thai if GAME == 'th' else {n: n for n in thai}


def tidy(text):
    """Without 'X (X)', which comes from writing both names when they are the same."""
    return re.sub(r'([A-Z][\w\' ]+?) \(\1\)', r'\1', text)
