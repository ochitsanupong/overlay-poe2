"""Writes src/version.json for a new version; push to the main branch afterwards, that is all a release takes.
python tools/release.py "- what is new" ["- more"]
"""
import hashlib
import json
import pathlib
import sys
import time

ROOT = pathlib.Path(__file__).parents[2]
LIST = ROOT / 'developer/src/version.json'
old = json.loads(LIST.read_text(encoding='utf-8'))['version'] if LIST.exists() else ''
day = time.strftime('%Y.%m.%d')
version = f'{day}.{int(old.rsplit(".", 1)[1]) + 1 if old.startswith(day + ".") else 1}'
files = [f for d in ('.', 'developer/src', 'developer/tools') for f in (ROOT / d).iterdir() if f.is_file() and f != LIST and not f.name.startswith('.') and f.suffix not in ('.tmp', '.pyc')]
sums = {f.relative_to(ROOT).as_posix(): hashlib.sha256(f.read_bytes()).hexdigest() for f in sorted(files)}
LIST.write_text(json.dumps({'version': version, 'notes': '\n'.join(sys.argv[1:]), 'files': sums}, ensure_ascii=False, indent=1), encoding='utf-8', newline='\n')
print(version, len(sums), 'files')
