"""The language of the program. The sources speak Thai; for English every text is changed by en.json while a module is loaded, so the
rest of the program does not know about it. What is kept in files stays Thai, so both languages read the same records.
Texts that are missing in en.json are shown in Thai. After a change of texts: python tools/texts.py"""
import ast
import ctypes
import importlib.abc
import importlib.util
import json
import pathlib
import re
import string
import sys

HERE = pathlib.Path(__file__).parent
CHOICES = {'ไทย': 'th', 'English': 'en'}
UI = 'th'
LOOK = None      # of theme.LOOKS; that is read here because both have to be known before anything else is loaded
TEXTS, KEPT, BACK = {}, {}, {}      # {Thai: English}; those that also stand in files, and the other way round
RAW = {'tongue.py', 'mapper.py', 'rolls.py'}    # these look for texts of the game
GAME = {'craft.py': {'ธรรมดา', 'ปกติ', 'เมจิก', 'แรร์', 'ยูนิค'}}
SPLIT = re.compile(r'(/|\+| · )')


def key(node):
    """The Thai text a constant or an f-string stands for in en.json"""
    if isinstance(node, ast.Constant):
        return node.value
    n, out = 0, ''
    for v in node.values:
        if isinstance(v, ast.Constant):
            out += v.value.replace('{', '{{').replace('}', '}}')
        else:
            out += '{%d}' % n
            n += 1
    return out


class English(ast.NodeTransformer):
    def __init__(self, file):
        self.keep = GAME.get(file, ())

    def visit_Constant(self, node):
        if isinstance(node.value, str) and node.value not in self.keep:
            new = TEXTS.get(node.value)
            if new is not None:
                return ast.copy_location(ast.Constant(new), node)
        return node

    def visit_JoinedStr(self, node):
        its = [v for v in node.values if isinstance(v, ast.FormattedValue)]
        new = TEXTS.get(key(node))
        for v in its:
            v.value = self.visit(v.value)
        if new is None:
            return node
        parts = []
        for text, at, _, _ in string.Formatter().parse(new):
            if text:
                parts.append(ast.copy_location(ast.Constant(text), node))
            if at is not None:
                parts.append(its[int(at)])
        return ast.copy_location(ast.JoinedStr(parts), node)


def code(file):
    tree = English(file.name).visit(ast.parse(file.read_text(encoding='utf-8'), str(file)))
    return compile(tree, str(file), 'exec')


class Loader(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    def find_spec(self, name, path=None, target=None):
        f = HERE / f'{name}.py'
        if path is None and f.is_file() and f.name not in RAW:
            return importlib.util.spec_from_file_location(name, f, loader=self)

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        exec(code(pathlib.Path(module.__file__)), module.__dict__)


def usual():
    """For someone who opens the program the first time: Thai when Windows or the player's region is Thai."""
    try:
        k = ctypes.windll.kernel32
        return 'th' if 0x41E in (k.GetUserDefaultUILanguage() & 0xffff, k.GetUserDefaultLCID() & 0xffff) else 'en'
    except (AttributeError, OSError):
        return 'th'


def start(folder, main=None):
    """Chooses the language, before the other modules are loaded. In English, runs the main file `main` again and gives True."""
    global UI, LOOK
    if TEXTS:
        return False
    try:
        d = json.loads((folder / 'settings.json').read_text(encoding='utf-8'))
        UI, LOOK = d.get('ui', 'th'), d.get('look')
    except FileNotFoundError:
        UI = usual()
    except (OSError, ValueError, AttributeError):
        pass
    if UI != 'en':
        return False
    try:
        d = json.loads((HERE / 'en.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):       # not there yet, in the middle of an update
        UI = 'th'
        return False
    TEXTS.update(d['texts'])
    KEPT.update({k: TEXTS[k] for k in d['kept']})
    BACK.update({v: k for k, v in KEPT.items()})
    sys.meta_path.insert(0, Loader())
    if main:
        exec(code(pathlib.Path(main)), sys.modules['__main__'].__dict__)
    return True


def swap(x, words):
    if isinstance(x, str):
        return words.get(x) or ''.join(words.get(p, p) for p in SPLIT.split(x))
    if isinstance(x, dict):
        return {swap(k, words): swap(v, words) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [swap(v, words) for v in x]
    return x


def read(x):
    """What a file has, with its names in the language of the program"""
    return swap(x, KEPT) if KEPT else x


def write(x):
    """The same for a file"""
    return swap(x, BACK) if BACK else x


def notes(text):
    """What is new: every line has both languages, 'ไทย | English'"""
    return '\n'.join(line.split(' | ')[-1 if UI == 'en' else 0] if line.count(' | ') == 1 else line for line in (text or '').splitlines()) if text else text
