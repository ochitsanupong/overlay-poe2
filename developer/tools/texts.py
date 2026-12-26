"""The English texts: python tools/texts.py [new.txt]
Takes over lines 'ไทย<tab>English' of new.txt, drops texts that no source has any more, and lists those without English."""
import ast
import json
import pathlib
import re
import sys

SRC = pathlib.Path(__file__).parents[1] / 'src'
sys.path.insert(0, str(SRC))
import tongue  # noqa: E402

THAI = re.compile('[ก-๙]')
FILE = SRC / 'en.json'
# texts of the game, or the same in both languages
SAME = {'ไทย', 'ไ', 'เอกสาร', 'ชนิดไอเทม', 'ความหายาก', 'พรีฟิกซ์|Prefix', 'ซัฟฟิกซ์|Suffix', 'แตกร้าว|racture', 'สามานย์|esecrat', 'คราฟท์|rafted'}


def texts(file):
    """{Thai text: line} of a source, without its comments"""
    tree, out = ast.parse(file.read_text(encoding='utf-8')), {}
    skip = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.ClassDef, ast.FunctionDef)) and n.body and isinstance(n.body[0], ast.Expr)}
    for n in ast.walk(tree):
        if isinstance(n, ast.JoinedStr):
            skip |= {id(v) for v in n.values if isinstance(v, ast.Constant)}
    for n in ast.walk(tree):
        if id(n) not in skip and (isinstance(n, ast.JoinedStr) or isinstance(n, ast.Constant) and isinstance(n.value, str)):
            k = tongue.key(n)
            if THAI.search(k) and k not in SAME and not re.search(r'\\[sSd]|^\^|Implicit', k):
                out.setdefault(k, n.lineno)
    return out


def kept():
    """What also stands in files: names of farms and sets, and choices of lists"""
    import farm, farmwin, hotkeys, predictwin       # noqa: E401
    names = [*farm.LEVELS, *farm.HARD, *farm.BUDGET, *farmwin.SORT, *predictwin.SORT, *predictwin.PRICE, farm.AUTO.name, 'ทุนต่อแมพ', 'เมาส์ข้าง 1', 'เมาส์ข้าง 2']
    names += [c.name for c in farm.CONTENTS] + [s[1] for its in farm.STYLES.values() for s in its]
    return [n for n in dict.fromkeys(names) if THAI.search(n)]


if __name__ == '__main__':
    old = json.loads(FILE.read_text(encoding='utf-8'))['texts'] if FILE.exists() else {}
    for line in pathlib.Path(sys.argv[1]).read_text(encoding='utf-8').splitlines() if len(sys.argv) > 1 else ():
        a, b = line.split('\t')
        old[a.replace('\\n', '\n')] = b.replace('\\n', '\n')
    now = {k: f'{f.name}:{n}' for f in sorted(SRC.glob('*.py')) if f.name not in tongue.RAW for k, n in texts(f).items()}
    d = {'kept': kept(), 'texts': {k: old[k] for k in now if k in old}}
    ways = [d['texts'][k] for k in d['kept'] if k in d['texts']]
    assert len(set(ways)) == len(ways), 'two names in files have the same English'
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=0), encoding='utf-8', newline='\n')
    for k, at in now.items():
        if k not in old:
            print(at, k.replace('\n', '\\n'), sep='\t')
