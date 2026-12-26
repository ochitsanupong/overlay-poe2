"""New versions, installed only when the user clicks the button. This copy runs from source: version.json beside this file lists every file with its
checksum, and the same list on GitHub tells what is new (fresh, renew). The rest is the self-update of the one-file .exe of the original."""
import hashlib
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote

import prices

VERSION = '1.5.0'       # the release tag must be the same with a v in front
OWN = True              # changed copy: never look for, or install, releases of the original
HOME = 'ochitsanupong/overlay-poe2'     # where new versions of this copy come from; quiet while it is private or not there
RAW = f'https://raw.githubusercontent.com/{HOME}/main/'
ROOT = pathlib.Path(__file__).parents[2]
LIST = 'developer/src/version.json'
MINE = re.compile(r'(?:developer/(?:src|tools|docs)/)?[\w-]+(?:\.[\w-]+)*')      # files that an update may write: nothing outside the program, and never the cache
REPO = 'drydream/priceoverlay'
PAGE = f'https://github.com/{REPO}/releases/latest'
ASSET = 'PriceOverlay.exe'
MAX_EXE = 200_000_000
FROZEN = getattr(sys, 'frozen', False)
EXE = pathlib.Path(sys.executable)
UNPACKED = pathlib.Path(getattr(sys, '_MEIPASS', EXE.parent))
SINGLE = FROZEN and UNPACKED.parent != EXE.parent      # the one-file program; the zipped folder cannot swap itself
OLD, NEW = EXE.with_name(EXE.name + '.old'), EXE.with_name(EXE.name + '.new')
UPDATED = SINGLE and OLD.exists()      # install() left the previous version: this start comes right after an update; clean() deletes it


def number(tag):
    m = re.fullmatch(r'v?(\d+)\.(\d+)\.(\d+)', tag)
    return tuple(map(int, m.groups())) if m else (0,)


def check():
    """{tag, url, sha256, notes} of a newer release, or None."""
    try:
        r = json.loads(prices.get(f'https://api.github.com/repos/{REPO}/releases/latest'))
    except prices.HTTPError as e:
        if e.code == 404:       # nothing released yet
            return None
        raise
    if number(r['tag_name']) <= number(VERSION):
        return None
    a = next(a for a in r['assets'] if a['name'] == ASSET)
    return {'tag': r['tag_name'], 'url': a['browser_download_url'], 'sha256': a['digest'].removeprefix('sha256:'),
            'notes': plain(r.get('body'))}


def notes():
    """Release notes of this version, for the window after an update."""
    return plain(json.loads(prices.get(f'https://api.github.com/repos/{REPO}/releases/tags/v{VERSION}')).get('body'))


def plain(body):
    return re.sub(r'\*\*|`|^#+ ', '', body or '', flags=re.M).replace('\r', '').strip()[:1500]


def install(new):
    """Download, compare with the checksum GitHub gives, then swap the files. Windows lets a running .exe be renamed, not replaced."""
    if not new['url'].startswith(f'https://github.com/{REPO}/releases/download/'):
        raise ValueError('unexpected download address: ' + new['url'])
    data = prices.get(new['url'], MAX_EXE)
    if hashlib.sha256(data).hexdigest() != new['sha256']:
        raise ValueError('checksum does not match')
    NEW.write_bytes(data)
    EXE.replace(OLD)
    try:
        NEW.replace(EXE)
    except OSError:
        OLD.replace(EXE)
        raise


def stamp():
    """Changes when files of the source version were replaced."""
    return max((f.stat().st_mtime_ns, f.name) for f in pathlib.Path(__file__).parent.glob('*.*') if f.suffix in ('.py', '.json', '.png'))


def restart():
    if not FROZEN:
        subprocess.Popen([sys.executable, str(pathlib.Path(__file__).with_name('app.py'))], cwd=pathlib.Path(__file__).parents[1])
        return
    # without this variable the new program would use the unpacked files of this one
    subprocess.Popen([str(EXE)], env={**os.environ, 'PYINSTALLER_RESET_ENVIRONMENT': '1'}, cwd=EXE.parent)


def clean():
    """Delete unpacked files left by a crash, and the previous version; it may still be closing."""
    if SINGLE:
        for d in UNPACKED.parent.glob('_MEI*'):
            if UNPACKED.parent.name == 'run' and d != UNPACKED and time.time() - d.stat().st_mtime > 3600:
                shutil.rmtree(d, ignore_errors=True)
        for _ in range(30):
            try:
                OLD.unlink(missing_ok=True)
                return
            except OSError:
                time.sleep(1)


def local():
    try:
        return json.loads((ROOT / LIST).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {'version': '0', 'notes': '', 'files': {}}


def order(version):
    return tuple(int(n) for n in re.findall(r'\d+', version))


def fresh():
    """{tag, notes, files} of a newer version of this copy, or None."""
    try:
        new = json.loads(prices.get(RAW + LIST))
    except prices.HTTPError as e:
        if e.code == 404:
            return None
        raise
    if order(new['version']) <= order(local()['version']):
        return None
    return {'tag': new['version'], 'notes': plain(new.get('notes')), 'files': new['files']}


def renew(new):
    """Download what differs, check all of it, and only then write. A failure puts the old files back."""
    todo = {}
    for name, want in new['files'].items():
        f = ROOT / name
        if not MINE.fullmatch(name) or '..' in name:
            raise ValueError('unexpected file: ' + name)
        if f.is_file() and hashlib.sha256(f.read_bytes()).hexdigest() == want:
            continue
        data = prices.get(RAW + quote(name))
        if hashlib.sha256(data).hexdigest() != want:
            raise ValueError('checksum does not match: ' + name)
        todo[f] = data
    todo[ROOT / LIST] = prices.get(RAW + LIST)
    if json.loads(todo[ROOT / LIST])['files'] != new['files']:
        raise ValueError('a newer version came in between')
    needs = pathlib.Path(__file__).with_name('requirements.txt')
    if needs in todo and not FROZEN:
        with tempfile.TemporaryDirectory() as d:
            f = pathlib.Path(d, 'requirements.txt')
            f.write_bytes(todo[needs])
            subprocess.run([sys.executable, '-m', 'pip', 'install', '-r', str(f)], check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
    was = {f: f.read_bytes() if f.is_file() else None for f in todo}
    done = []
    try:
        for f, data in todo.items():
            f.parent.mkdir(parents=True, exist_ok=True)
            done.append(f)
            prices.save(f, data)
    except OSError:
        for f in done:
            if was[f] is None:
                f.unlink(missing_ok=True)
            else:
                f.write_bytes(was[f])
        raise
    return len(todo)
