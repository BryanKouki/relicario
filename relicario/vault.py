"""Cofre: uma pasta no HD/SSD externo com Photos/, Drive/, Trash/ e .relicario/ (banco e miniaturas).
Os nomes das pastas são em inglês em qualquer idioma da tela: o mesmo HD abre igual em qualquer idioma.

Regra de ouro: nada aqui apaga arquivo do usuário. Mover para a Lixeira é reversível, gravar nunca
sobrescreve (o nome ganha " (1)") e os únicos unlink são de cópias temporárias feitas pelo próprio programa.
"""
import hashlib
import json
import os
import re
import shutil
import sqlite3
import struct
import subprocess
import threading
import time
import uuid
from pathlib import Path

from PIL import ExifTags, Image, ImageOps

from . import ai

try:
    import pillow_heif
    pillow_heif.register_heif_opener()
    HEIF = True
except ImportError:  # shortcut: sem pillow-heif o HEIC do iPhone é guardado, mas fica sem miniatura
    HEIF = False

PHOTO = {'.jpg', '.jpeg', '.png', '.heic', '.heif', '.webp', '.gif', '.bmp', '.tif', '.tiff', '.avif',
         '.dng', '.cr2', '.cr3', '.nef', '.arw', '.raf', '.orf', '.rw2'}
VIDEO = {'.mp4', '.mov', '.m4v', '.3gp', '.avi', '.mkv', '.mts', '.m2ts', '.webm'}
MEDIA = PHOTO | VIDEO
WEB = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp', '.avif'}  # o navegador abre direto
THUMB, PREVIEW = 360, 2048
BUF = 1 << 20
FFMPEG = shutil.which('ffmpeg')
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
BAD_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')
MONTHS = {m: i + 1 for i, m in enumerate(
    'janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro'.split())}




def numbered(name):
    """'a.jpg', 'a (1).jpg', 'a (2).jpg'... igual ao Windows."""
    stem, ext = os.path.splitext(name)
    yield name
    n = 1
    while True:
        yield f'{stem} ({n}){ext}'
        n += 1


def free_name(name, taken):
    """Primeiro nome da sequência que não está em `taken` (nomes em minúsculas)."""
    return next(c for c in numbered(name) if c.lower() not in taken)


def place(src: Path, dest: Path) -> Path:
    """Move sem nunca sobrescrever: no Windows o rename falha se o destino existe."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    for cand in numbered(dest.name):
        try:
            os.rename(src, dest.with_name(cand))
            return dest.with_name(cand)
        except FileExistsError:
            continue


def safe_name(name):
    name = BAD_CHARS.sub('_', str(name)).strip(' .')  # / e \ viram _: nada de caminho escondido no nome
    if not name:
        raise ValueError('Nome inválido')
    return name


def hash_file(p):
    h = hashlib.blake2b(digest_size=20)
    with open(p, 'rb') as f:
        while b := f.read(BUF):
            h.update(b)
    return h.hexdigest()


def copy_hash(src, dst):
    """Copia lendo a origem uma vez só; devolve o hash. 'xb' nunca sobrescreve."""
    h = hashlib.blake2b(digest_size=20)
    with open(src, 'rb') as i, open(dst, 'xb') as o:
        while b := i.read(BUF):
            h.update(b)
            o.write(b)
        o.flush()
        os.fsync(o.fileno())
    st = os.stat(src)
    os.utime(dst, (st.st_atime, st.st_mtime))
    return h.hexdigest()


# ---------- metadados ----------

def _clean(v):
    if isinstance(v, bytes):
        return None if len(v) > 64 else v.decode('latin-1').strip('\x00 ')
    if isinstance(v, tuple):
        return [_clean(x) for x in v]
    if isinstance(v, (int, str)):
        return v.strip('\x00 ') if isinstance(v, str) else v
    try:
        f = float(v)
        return round(f, 6) if f == f and abs(f) != float('inf') else None
    except (TypeError, ValueError, ZeroDivisionError):
        return str(v)


def _exif(im):
    ex = im.getexif()
    tags = {ExifTags.TAGS.get(k, str(k)): v for k, v in ex.items()}
    try:
        tags.update({ExifTags.TAGS.get(k, str(k)): v for k, v in ex.get_ifd(0x8769).items()})
        gps = {ExifTags.GPSTAGS.get(k, str(k)): v for k, v in ex.get_ifd(0x8825).items()}
    except Exception:
        gps = {}
    for k in ('MakerNote', 'ExifOffset', 'GPSInfo', 'PrintImageMatching', 'UserComment'):
        tags.pop(k, None)
    clean = {k: c for k, v in tags.items() if (c := _clean(v)) not in (None, '', [])}
    return clean, gps


def _date(s):
    try:
        return int(time.mktime(time.strptime(str(s)[:19], '%Y:%m:%d %H:%M:%S')))
    except (ValueError, OverflowError):
        return None


def _deg(v, ref):
    d, m, s = (float(x) for x in v)
    r = d + m / 60 + s / 3600
    return -r if ref in ('S', 'W') else r


def _save_thumb(im, thumb: Path):
    im.thumbnail((THUMB, THUMB))
    im = im.convert('RGB')
    thumb.parent.mkdir(parents=True, exist_ok=True)
    im.save(thumb, 'WEBP', quality=72, method=4)
    return im


def _photo(path: Path, thumb: Path, r, name=None):
    with Image.open(path) as im:
        tags, gps = _exif(im)
        w, h = im.size
        if tags.get('Orientation') in (5, 6, 7, 8):
            w, h = h, w
        im.draft('RGB', (THUMB, THUMB))  # JPEG decodifica já reduzido: bem mais rápido
        small = _save_thumb(ImageOps.exif_transpose(im), thumb)
    r.update(w=w, h=h, make=tags.get('Make'), model=tags.get('Model'),
             taken=_date(tags.get('DateTimeOriginal') or tags.get('DateTimeDigitized') or tags.get('DateTime')))
    r['dhash'], r['blur'] = ai.analyze(small)
    r['screenshot'] = int(ai.is_screenshot(name or path.name, path.suffix.lower(), tags))  # name: o nome original, não o da cópia temporária
    try:
        r['lat'] = _deg(gps['GPSLatitude'], gps.get('GPSLatitudeRef'))
        r['lon'] = _deg(gps['GPSLongitude'], gps.get('GPSLongitudeRef'))
        if gps.get('GPSAltitude') is not None:
            tags['Altitude'] = round(float(gps['GPSAltitude']), 1)
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        pass
    r['meta'] = tags


def _mp4(path: Path, r):
    """Lê data (mvhd, em UTC) e GPS (©xyz) de MP4/MOV sem ffmpeg."""
    end = path.stat().st_size
    with open(path, 'rb') as f:
        def boxes(stop):
            while f.tell() + 8 <= stop:
                start = f.tell()
                size, typ = struct.unpack('>I4s', f.read(8))
                hdr = 8
                if size == 1:
                    size, hdr = struct.unpack('>Q', f.read(8))[0], 16
                elif size == 0:
                    size = stop - start
                if size < hdr:
                    return
                yield typ, start + hdr, start + size
                f.seek(start + size)

        for typ, _, e in boxes(end):
            if typ != b'moov':
                continue
            for t2, s2, e2 in boxes(e):
                if t2 == b'mvhd':
                    f.seek(s2)
                    v = f.read(4)[0]
                    c, _, ts, dur = struct.unpack('>QQIQ' if v == 1 else '>IIII', f.read(28 if v == 1 else 16))
                    if c > 2082844800:
                        r['taken'] = c - 2082844800  # época de 1904
                    if ts:
                        r['duration'] = round(dur / ts, 2)
                elif t2 == b'udta':
                    for t3, s3, e3 in boxes(e2):
                        if t3 == b'\xa9xyz':
                            f.seek(s3)
                            m = re.match(rb'.{4}([+-]\d+\.\d+)([+-]\d+\.\d+)', f.read(min(e3 - s3, 64)), re.S)
                            if m:
                                r['lat'], r['lon'] = float(m[1]), float(m[2])
            break


def _video(path: Path, thumb: Path, r):
    if path.suffix.lower() in ('.mp4', '.mov', '.m4v', '.3gp'):
        _mp4(path, r)
    if FFMPEG:
        thumb.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run([FFMPEG, '-v', 'quiet', '-y', '-ss', '1', '-i', str(path), '-frames:v', '1',
                        '-vf', f'scale={THUMB}:-2', str(thumb)], timeout=60, creationflags=NO_WINDOW)


def read_meta(path: Path, thumb: Path, name=None):
    r = {'kind': 'video' if path.suffix.lower() in VIDEO else 'photo'}
    try:
        _video(path, thumb, r) if r['kind'] == 'video' else _photo(path, thumb, r, name)
    except Exception as e:  # metadado ruim não impede guardar o arquivo
        r.setdefault('meta', {})['erro_leitura'] = str(e)[:200]
    r['meta'] = json.dumps(r.get('meta') or {}, ensure_ascii=False)
    return r


# ---------- cofre ----------

MEDIA_TABLE = """
CREATE TABLE IF NOT EXISTS media(id INTEGER PRIMARY KEY, hash TEXT NOT NULL, path TEXT NOT NULL,
  name TEXT, size INTEGER, kind TEXT, taken INTEGER, w INTEGER, h INTEGER, duration REAL,
  make TEXT, model TEXT, lat REAL, lon REAL, dhash INTEGER, blur REAL, screenshot INTEGER DEFAULT 0,
  source TEXT, added INTEGER, fav INTEGER DEFAULT 0, trashed INTEGER DEFAULT 0, meta TEXT,
  grp INTEGER NOT NULL DEFAULT 1, caption TEXT, place TEXT, archived INTEGER DEFAULT 0, locked INTEGER DEFAULT 0,
  UNIQUE(grp, hash));
"""
SCHEMA = """
CREATE TABLE IF NOT EXISTS seen(dev TEXT, path TEXT, size INTEGER, mtime INTEGER, hash TEXT,
  PRIMARY KEY(dev, path, size, mtime)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS trash(id INTEGER PRIMARY KEY, orig TEXT NOT NULL, here TEXT NOT NULL,
  media INTEGER, at INTEGER, grp INTEGER DEFAULT 1, why TEXT);
CREATE TABLE IF NOT EXISTS groups(id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, dir TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS devices(key TEXT PRIMARY KEY, name TEXT, grp INTEGER, last INTEGER, scan_at INTEGER, full_at INTEGER);
CREATE TABLE IF NOT EXISTS scan_dirs(dev TEXT, rel TEXT, PRIMARY KEY(dev, rel)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS albums(id INTEGER PRIMARY KEY, grp INTEGER, name TEXT, created INTEGER, changed INTEGER);
CREATE TABLE IF NOT EXISTS album_items(album INTEGER, media INTEGER, PRIMARY KEY(album, media)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS stars(grp INTEGER, path TEXT, PRIMARY KEY(grp, path)) WITHOUT ROWID;
CREATE TABLE IF NOT EXISTS people(id INTEGER PRIMARY KEY, grp INTEGER, name TEXT, cover INTEGER, hidden INTEGER DEFAULT 0);
CREATE TABLE IF NOT EXISTS faces(id INTEGER PRIMARY KEY, media INTEGER, person INTEGER,
  x1 REAL, y1 REAL, x2 REAL, y2 REAL, score REAL, emb BLOB);
CREATE TABLE IF NOT EXISTS ai_done(media INTEGER, kind TEXT, PRIMARY KEY(media, kind)) WITHOUT ROWID;
"""
INDEXES = """
CREATE INDEX IF NOT EXISTS media_grp ON media(grp, trashed, taken);
CREATE INDEX IF NOT EXISTS album_media ON album_items(media);
CREATE INDEX IF NOT EXISTS faces_media ON faces(media);
CREATE INDEX IF NOT EXISTS faces_person ON faces(person);
"""
RESERVED = {'photos', 'drive', 'trash', 'fotos', 'lixeira', '.relicario'}  # inclui os nomes antigos
# Coleções do Google Fotos -> filtro SQL (as da Pasta trancada nunca aparecem fora dela)
VIEWS = {
    'all': 'archived=0 AND locked=0', 'fav': 'fav=1 AND locked=0', 'videos': "kind='video' AND locked=0",
    'recent': 'locked=0', 'archive': 'archived=1 AND locked=0', 'locked': 'locked=1',
    'shots': "(screenshot=1 OR name LIKE '%screenshot%' OR name LIKE 'captura%' OR name LIKE '%screen%record%' "
             "OR name LIKE '%gravação%tela%') AND locked=0",
    'album': 'locked=0', 'search': 'locked=0',
}
EDITABLE = {'taken', 'lat', 'lon', 'place', 'caption'}
FLAGS = {'fav', 'archived', 'locked'}


class Vault:
    def __init__(self, root):
        self.root = Path(root).resolve()
        self.trash = self.root / 'Trash'
        self.sys = self.root / '.relicario'
        self.thumbs, self.tmp = self.sys / 'thumbs', self.sys / 'tmp'
        shutil.rmtree(self.tmp, ignore_errors=True)  # só cópias temporárias nossas de uma execução interrompida
        for d in (self.thumbs, self.tmp):
            d.mkdir(parents=True, exist_ok=True)
        self.lock = threading.RLock()
        self.db = sqlite3.connect(self.sys / 'relicario.db', check_same_thread=False, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        self.db.executescript('PRAGMA journal_mode=WAL; PRAGMA synchronous=NORMAL;' + SCHEMA)
        self._migrate()
        self._english_folders()
        self.trash.mkdir(exist_ok=True)
        self.db.executescript(INDEXES)
        self.gate = threading.Semaphore(4)  # miniaturas geradas sob demanda em paralelo, sem travar a máquina

    def _migrate(self):
        """Cofre da primeira versão: tudo vira o grupo 1 ("Principal"), sem mover nenhum arquivo."""
        cols = [r[1] for r in self.db.execute('PRAGMA table_info(media)')]
        if cols and 'grp' not in cols:
            c = ','.join(cols)
            self.db.executescript(f'BEGIN; ALTER TABLE media RENAME TO media_v1; {MEDIA_TABLE}'
                                  f'INSERT INTO media({c}) SELECT {c} FROM media_v1; DROP TABLE media_v1; COMMIT;')
        else:
            self.db.executescript(MEDIA_TABLE)
        tcols = [r[1] for r in self.db.execute('PRAGMA table_info(trash)')]
        for col in ('grp INTEGER DEFAULT 1', 'why TEXT'):
            if col.split()[0] not in tcols:
                self.db.execute(f'ALTER TABLE trash ADD COLUMN {col}')
        dcols = [r[1] for r in self.db.execute('PRAGMA table_info(devices)')]
        for col in ('last', 'scan_at', 'full_at'):
            if col not in dcols:
                self.db.execute(f'ALTER TABLE devices ADD COLUMN {col} INTEGER')
        if not self.db.execute('SELECT 1 FROM groups').fetchone():
            self.db.execute("INSERT INTO groups VALUES(1, 'Principal', '')")  # o grupo 1 fica na raiz do cofre

    def _move_prefix(self, old, new):
        """Renomeia uma pasta do cofre (caminho relativo) e corrige os caminhos guardados no banco.
        Se a pasta nova já existir, não mexe: os caminhos antigos continuam valendo."""
        src, dst = self.root / old, self.root / new
        if not src.is_dir() or dst.exists():
            return False
        dst.parent.mkdir(parents=True, exist_ok=True)
        os.rename(src, dst)  # no mesmo HD é instantâneo: nada é copiado nem apagado
        for table, col in (('media', 'path'), ('trash', 'orig'), ('trash', 'here')):
            self.db.execute(f'UPDATE {table} SET {col} = ? || substr({col}, ?) WHERE {col} = ? OR substr({col}, 1, ?) = ?',
                            (new, len(old) + 1, old, len(old) + 1, old + '/'))
        return True

    def _english_folders(self):
        """Cofres de antes dos nomes em inglês: Fotos -> Photos, Lixeira -> Trash,
        Drive/Celular -> Drive/Phone e Drive/Apresentações -> Drive/Slideshows."""
        with self.lock:
            self._move_prefix('Lixeira', 'Trash')
            for gid, d in self.db.execute('SELECT id, dir FROM groups').fetchall():
                p = f'{d}/' if d else ''
                for old, new in (('Fotos', 'Photos'), ('Drive/Celular', 'Drive/Phone'), ('Drive/Apresentações', 'Drive/Slideshows')):
                    moved = self._move_prefix(p + old, p + new)
                    self._move_prefix(f'Trash/{p}{old}', f'Trash/{p}{new}')
                    if moved and old.startswith('Drive/'):  # estrelas guardam o caminho dentro do Drive; só se a pasta foi renomeada agora
                        o, n = old[6:], new[6:]
                        self.db.execute('UPDATE OR IGNORE stars SET path = ? || substr(path, ?) '
                                        'WHERE grp=? AND (path=? OR substr(path, 1, ?) = ?)', (n, len(o) + 1, gid, o, len(o) + 1, o + '/'))

    def q(self, sql, args=()):
        with self.lock:
            return self.db.execute(sql, args).fetchall()

    def rel(self, p: Path):
        return p.relative_to(self.root).as_posix()

    def staging(self):
        return self.tmp / uuid.uuid4().hex

    def thumb_file(self, h):
        return self.thumbs / h[:2] / f'{h}.webp'

    # --- aparelhos: cada um tem Fotos e Drive próprios; aparelhos combinados dividem os mesmos ---
    def libraries(self):
        out = []
        for g in self.q('SELECT id, name, dir FROM groups ORDER BY id'):
            n = self.q('SELECT COUNT(*) FROM media WHERE grp=? AND trashed=0 AND locked=0', (g[0],))[0][0]
            devs = [dict(r) for r in self.q('SELECT key, name, last, full_at FROM devices WHERE grp=? ORDER BY name', (g[0],))]
            out.append({'id': g[0], 'name': ' + '.join(d['name'] for d in devs) or g[1], 'itens': n, 'devices': devs})
        return out

    def group_dir(self, g):
        r = self.q('SELECT dir FROM groups WHERE id=?', (int(g),))
        if not r:
            raise FileNotFoundError(f'aparelho {g}')
        return self.root / r[0][0] if r[0][0] else self.root

    def _new_library(self, name):
        base = safe_name(name)
        taken = {r[0].lower() for r in self.q('SELECT dir FROM groups')} | RESERVED
        d = free_name(base, taken | {p.name.lower() for p in self.root.iterdir()})
        gid = self.db.execute('INSERT INTO groups(name, dir) VALUES(?,?)', (name, d)).lastrowid
        (self.root / d).mkdir(exist_ok=True)
        return gid

    def library_for(self, key, name):
        """Biblioteca do aparelho. Um aparelho novo ganha a sua; o primeiro usa a raiz do cofre, se ela estiver vazia."""
        with self.lock:
            r = self.q('SELECT grp FROM devices WHERE key=?', (key,))
            if r:
                return r[0][0]
            old = self.q("SELECT key FROM devices WHERE name=? AND key LIKE 'mtp:::%'", (name,))
            if old:  # cadastrado na versão que usava o endereço da porta USB: troca pela identidade fixa
                self._rekey(old[0][0], key)
                return self.library_for(key, name)
            root_free = not self.q('SELECT 1 FROM devices WHERE grp=1') and not self.q('SELECT 1 FROM media WHERE grp=1')
            gid = 1 if root_free else self._new_library(name)
            self.db.execute('INSERT INTO devices(key, name, grp) VALUES(?,?,?)', (key, name, gid))
            return gid

    def scan_info(self, key):
        r = self.q('SELECT scan_at, full_at FROM devices WHERE key=?', (key,))
        leaves = [x[0] for x in self.q('SELECT rel FROM scan_dirs WHERE dev=?', (key,))]
        return {'scan_at': r[0][0] if r else None, 'full_at': r[0][1] if r else None, 'leaves': leaves}

    def save_scan(self, key, started, full, leaves):
        """Só depois de um backup sem erro: a próxima leitura procura a partir daqui."""
        with self.lock:
            self.db.execute('UPDATE devices SET scan_at=?, full_at=COALESCE(?, full_at) WHERE key=?',
                            (int(started), int(started) if full else None, key))
            self.db.execute('DELETE FROM scan_dirs WHERE dev=?', (key,))
            self.db.executemany('INSERT OR IGNORE INTO scan_dirs VALUES(?,?)', [(key, r) for r in leaves])

    def _rekey(self, old, new):
        self.db.execute('UPDATE devices SET key=? WHERE key=?', (new, old))
        self.db.execute('UPDATE scan_dirs SET dev=? WHERE dev=?', (new, old))
        self.db.execute("UPDATE OR IGNORE seen SET dev = substr(dev, 1, instr(dev, '|')) || ? "
                        "WHERE substr(dev, instr(dev, '|') + 1) = ?", (new, old))

    def mark_backup(self, key):
        with self.lock:
            self.db.execute('UPDATE devices SET last=? WHERE key=?', (int(time.time()), key))

    def combine(self, key, other_key):
        """Junta o aparelho `key` com `other_key`: daqui para a frente os dois dividem Fotos e Drive.
        O que cada um já tinha também se junta; repetidas e versões mais velhas vão para a Lixeira."""
        with self.lock:
            a, b = (self.q('SELECT grp FROM devices WHERE key=?', (k,)) for k in (key, other_key))
            if not a or not b:
                raise FileNotFoundError('Aparelho desconhecido. Faça um backup dele primeiro.')
            a, b = a[0][0], b[0][0]
            if a == b:
                return a
            if len(self.q('SELECT 1 FROM devices WHERE grp=?', (a,))) == 1:  # estava sozinho: as bibliotecas se juntam
                keep, gone = min(a, b), max(a, b)  # a raiz do cofre (1) nunca some
                self._merge(gone, keep)
                return keep
            # sai de uma combinação maior: só ele muda; o que já foi guardado fica com os outros
            self.db.execute('UPDATE devices SET grp=? WHERE key=?', (b, key))
            return b

    def separate(self, key):
        """Tira o aparelho da combinação. Os próximos backups vão para uma biblioteca só dele;
        o que já foi guardado continua com os outros aparelhos."""
        with self.lock:
            r = self.q('SELECT name, grp FROM devices WHERE key=?', (key,))
            if not r:
                raise FileNotFoundError(key)
            if len(self.q('SELECT 1 FROM devices WHERE grp=?', (r[0][1],))) < 2:
                return r[0][1]
            gid = self._new_library(r[0][0])
            self.db.execute('UPDATE devices SET grp=? WHERE key=?', (gid, key))
            return gid

    def _merge(self, src, dst):
        d_src, d_dst = self.group_dir(src), self.group_dir(dst)
        for m in self.q('SELECT id, hash, path, trashed FROM media WHERE grp=?', (src,)):
            dup = self.q('SELECT 1 FROM media WHERE grp=? AND hash=?', (dst, m['hash']))
            p = self.root / m['path']
            if dup:  # a mesma foto já existe no outro aparelho: a cópia vai para a Lixeira
                if not m['trashed'] and p.exists():
                    self._to_trash(p, dst, why='repetida ao combinar')
                self.db.execute('UPDATE trash SET media=NULL WHERE media=?', (m['id'],))
                self.db.execute('DELETE FROM album_items WHERE media=?', (m['id'],))
                self.db.execute('DELETE FROM faces WHERE media=?', (m['id'],))
                self.db.execute('DELETE FROM media WHERE id=?', (m['id'],))
                continue
            new = m['path']
            if not m['trashed'] and p.exists():
                sub = p.relative_to(d_src / 'Photos') if (d_src / 'Photos') in p.parents else Path(p.name)
                new = self.rel(place(p, d_dst / 'Photos' / sub))
            self.db.execute('UPDATE media SET grp=?, path=? WHERE id=?', (dst, new, m['id']))
        if (d_src / 'Drive').exists():
            self._merge_dir(d_src / 'Drive', self.drive_dir(dst), dst)
        for t in ('albums', 'trash', 'people'):
            self.db.execute(f'UPDATE {t} SET grp=? WHERE grp=?', (dst, src))
        self.db.execute('UPDATE OR IGNORE stars SET grp=? WHERE grp=?', (dst, src))
        self.db.execute('DELETE FROM stars WHERE grp=?', (src,))
        self.db.execute("UPDATE OR IGNORE seen SET dev=? || substr(dev, ?) WHERE dev LIKE ?",
                        (f'{dst}|', len(f'{src}|') + 1, f'{src}|%'))
        self.db.execute('DELETE FROM seen WHERE dev LIKE ?', (f'{src}|%',))
        self.db.execute('UPDATE devices SET grp=? WHERE grp=?', (dst, src))
        if src != 1:
            self.db.execute('DELETE FROM groups WHERE id=?', (src,))
            for dirpath, _, _ in sorted(os.walk(d_src), key=lambda w: -len(w[0])):  # só pastas que ficaram vazias
                try:
                    os.rmdir(dirpath)
                except OSError:
                    pass

    def _merge_dir(self, src: Path, dst: Path, grp):
        dst.mkdir(parents=True, exist_ok=True)
        for e in list(src.iterdir()):
            t = dst / e.name
            if not t.exists():
                os.rename(e, t)
            elif e.is_dir() and t.is_dir():
                self._merge_dir(e, t, grp)
            elif e.is_file() and t.is_file():
                if hash_file(e) == hash_file(t):
                    self._to_trash(e, grp, why='repetida ao combinar')
                elif e.stat().st_mtime > t.stat().st_mtime:  # fica a versão mais nova no lugar
                    self._to_trash(t, grp, why='versão anterior')
                    os.rename(e, t)
                else:
                    self._to_trash(e, grp, why='versão anterior')
            else:
                place(e, t)

    # --- backup ---
    def seen_set(self, dev):
        return {(r[0], r[1], r[2]) for r in self.q('SELECT path, size, mtime FROM seen WHERE dev=?', (dev,))}

    def _seen(self, dev, item, h):
        if dev and item:
            self.db.execute('INSERT OR IGNORE INTO seen VALUES(?,?,?,?,?)', (dev, item['p'], item['s'], item['m'], h))

    def ingest(self, staged: Path, name, mtime, source, grp=1, h=None, dev=None, item=None):
        """Guarda um arquivo já copiado para .relicario/tmp. Devolve (id, novo?)."""
        h = h or hash_file(staged)
        sql = 'SELECT id FROM media WHERE grp=? AND hash=?'
        row = self.q(sql, (grp, h))
        if not row:
            ext = staged.suffix.lower() or os.path.splitext(name)[1].lower()
            if staged.suffix.lower() != ext:  # o Pillow precisa da extensão certa
                staged = staged.rename(staged.with_suffix(ext))
            info = read_meta(staged, self.thumb_file(h), name)
            taken = info.get('taken') or int(mtime or time.time())
            t = time.localtime(taken)
            folder = self.group_dir(grp) / 'Photos' / f'{t.tm_year}' / f'{t.tm_year}-{t.tm_mon:02d}'
            with self.lock:
                row = self.q(sql, (grp, h))
                if not row:
                    if mtime:
                        os.utime(staged, (mtime, mtime))
                    dest = place(staged, folder / safe_name(name))
                    cols = dict(info, hash=h, path=self.rel(dest), name=dest.name, size=dest.stat().st_size,
                                taken=taken, source=source, added=int(time.time()), grp=grp)
                    new_id = self.db.execute(f'INSERT INTO media({",".join(cols)}) VALUES({",".join("?" * len(cols))})',
                                             tuple(cols.values())).lastrowid
        if row:
            staged.unlink()  # cópia temporária idêntica a algo já guardado
        with self.lock:
            self._seen(dev, item, h)
        return (row[0][0], False) if row else (new_id, True)

    def put_phone_file(self, grp, rel, staged: Path, mtime, h=None, dev=None, item=None):
        """Arquivo do celular para o Drive do grupo. Vale a versão mais nova; a anterior vai para a Lixeira.
        Devolve 'novo', 'atualizado', 'igual' ou 'antigo' (o cofre já tinha uma versão mais nova)."""
        h = h or hash_file(staged)
        dest = self.drive_path(grp, rel)
        with self.lock:
            if dest.exists() and hash_file(dest) == h:
                staged.unlink()
                r = 'igual'
            elif dest.exists() and dest.stat().st_mtime >= mtime:
                staged.unlink()  # a cópia temporária é mais velha; o arquivo continua no aparelho
                r = 'antigo'
            else:
                r = 'novo'
                if dest.exists():
                    self._to_trash(dest, grp, why='versão anterior')
                    r = 'atualizado'
                os.utime(staged, (mtime, mtime))
                place(staged, dest)
            self._seen(dev, item, h)
        return r

    # --- consulta ---
    def list_media(self, grp, q='', view='all', album=None, person=None, limit=None):
        where, args = ['trashed=0', 'grp=?', VIEWS.get(view, VIEWS['all'])], [int(grp)]
        if person:
            where.append('id IN (SELECT media FROM faces WHERE person=?)')
            args.append(int(person))
        if album:
            where.append('id IN (SELECT media FROM album_items WHERE album=?)')
            args.append(int(album))
        for tok in q.lower().split():
            if tok in ('video', 'vídeo', 'videos', 'vídeos'):
                where.append("kind='video'")
                continue
            if tok in MONTHS:
                tok = f'-{MONTHS[tok]:02d}-'
            where.append("(name LIKE ? OR make LIKE ? OR model LIKE ? OR caption LIKE ? OR place LIKE ? OR "
                         "strftime('%Y-%m-%d', taken, 'unixepoch', 'localtime') LIKE ? OR id IN (SELECT f.media FROM faces f "
                         "JOIN people p ON p.id=f.person WHERE p.name LIKE ? AND p.hidden=0))")
            args += [f'%{tok}%'] * 7
        when = 'added' if view == 'recent' else 'taken'
        rows = self.q(f'SELECT id, {when}, kind, w, h, duration, fav FROM media WHERE {" AND ".join(where)} '
                      f'ORDER BY {when} DESC, id DESC' + (f' LIMIT {int(limit)}' if limit else ''), args)
        return [[r[0], r[1], int(r[2] == 'video'), round((r[3] / r[4]) if r[3] and r[4] else 1, 3),
                 r[5] or 0, r[6]] for r in rows]

    def get(self, mid):
        r = self.q('SELECT * FROM media WHERE id=?', (int(mid),))
        if not r:
            raise FileNotFoundError(mid)
        d = dict(r[0])
        d['meta'] = json.loads(d['meta'] or '{}')
        d.pop('dhash', None)
        d['people'] = self.media_people(d['id'])
        d['albums'] = [dict(a) for a in self.q('SELECT a.id, a.name FROM albums a JOIN album_items i ON i.album=a.id '
                                               'WHERE i.media=?', (d['id'],))]
        return d

    def file(self, mid):
        return self.root / self.get(mid)['path']

    def thumb(self, mid):
        r = self.get(mid)
        t = self.thumb_file(r['hash'])
        if not t.exists():
            with self.gate:
                if not t.exists():
                    read_meta(self.root / r['path'], t)
        return t if t.exists() else None

    def preview(self, mid):
        """Arquivo que o navegador consegue mostrar: o original, ou um WEBP grande (HEIC, TIFF, RAW)."""
        r = self.get(mid)
        src = self.root / r['path']
        if r['kind'] == 'video' or src.suffix.lower() in WEB:
            return src
        p = self.thumbs / r['hash'][:2] / f'{r["hash"]}_p.webp'
        if not p.exists():
            with self.gate, Image.open(src) as im:
                im.draft('RGB', (PREVIEW, PREVIEW))
                im = ImageOps.exif_transpose(im)
                im.thumbnail((PREVIEW, PREVIEW))
                im.convert('RGB').save(p, 'WEBP', quality=85)
        return p

    def stats(self):
        r = self.q("SELECT SUM(kind='photo'), SUM(kind='video'), SUM(size) FROM media WHERE trashed=0")[0]
        du = shutil.disk_usage(self.root)
        return {'fotos': r[0] or 0, 'videos': r[1] or 0, 'bytes': r[2] or 0, 'livre': du.free, 'total': du.total}

    def set_flag(self, ids, flag, on):
        if flag not in FLAGS:
            raise ValueError(flag)
        with self.lock:
            self.db.executemany(f'UPDATE media SET {flag}=? WHERE id=?', [(int(bool(on)), int(i)) for i in ids])

    def edit(self, mid, fields):
        """Edita data, local e descrição só no banco: o arquivo original nunca é reescrito."""
        f = {k: v for k, v in fields.items() if k in EDITABLE}
        if f:
            with self.lock:
                self.db.execute(f'UPDATE media SET {",".join(k + "=?" for k in f)} WHERE id=?', (*f.values(), int(mid)))

    def map_points(self, grp):
        return [list(r) for r in self.q('SELECT id, lat, lon FROM media WHERE grp=? AND trashed=0 AND locked=0 '
                                        'AND lat IS NOT NULL', (int(grp),))]

    # --- pessoas (IA de rostos; tudo no banco, os arquivos não mudam) ---
    def ai_mark(self, mid, kind):
        with self.lock:
            self.db.execute('INSERT OR IGNORE INTO ai_done VALUES(?,?)', (int(mid), kind))

    def face_matrix(self, grp):
        rows = self.q('SELECT f.emb, f.person FROM faces f JOIN media m ON m.id=f.media WHERE m.grp=?', (int(grp),))
        if not rows:
            return [], []
        import numpy as np
        return np.vstack([np.frombuffer(r[0], np.float32) for r in rows]), [r[1] for r in rows]

    def add_face(self, mid, grp, person, box, score, emb):
        with self.lock:
            if person is None:
                person = self.db.execute('INSERT INTO people(grp) VALUES(?)', (int(grp),)).lastrowid
            fid = self.db.execute('INSERT INTO faces(media, person, x1, y1, x2, y2, score, emb) VALUES(?,?,?,?,?,?,?,?)',
                                  (int(mid), person, *map(float, box), float(score), emb.tobytes())).lastrowid
            self.db.execute('UPDATE people SET cover=? WHERE id=? AND (cover IS NULL OR '
                            '(SELECT score FROM faces WHERE id=cover) < ?)', (fid, person, float(score)))
        return person

    def people(self, grp, min_faces=3):
        return [dict(r) for r in self.q(
            'SELECT p.id, p.name, (SELECT f2.id FROM faces f2 JOIN media m2 ON m2.id=f2.media WHERE f2.person=p.id AND m2.trashed=0 AND m2.locked=0 ORDER BY f2.score DESC LIMIT 1) AS cover, COUNT(DISTINCT f.media) AS itens FROM people p '
            'JOIN faces f ON f.person=p.id JOIN media m ON m.id=f.media AND m.trashed=0 AND m.locked=0 '
            'WHERE p.grp=? AND p.hidden=0 GROUP BY p.id HAVING itens >= ? OR p.name IS NOT NULL '
            'ORDER BY p.name IS NULL, itens DESC', (int(grp), min_faces))]

    def person(self, pid):
        r = self.q('SELECT p.id, p.name, (SELECT f2.id FROM faces f2 JOIN media m2 ON m2.id=f2.media WHERE f2.person=p.id AND m2.trashed=0 AND m2.locked=0 ORDER BY f2.score DESC LIMIT 1) AS cover, p.hidden FROM people p WHERE p.id=?', (int(pid),))
        if not r:
            raise FileNotFoundError(pid)
        return dict(r[0])

    def media_people(self, mid):
        return [dict(r) for r in self.q(
            'SELECT DISTINCT p.id, p.name, f.id AS face FROM faces f JOIN people p ON p.id=f.person '
            'WHERE f.media=? AND p.hidden=0', (int(mid),))]

    def rename_person(self, pid, name):
        with self.lock:
            self.db.execute('UPDATE people SET name=? WHERE id=?', (name.strip() or None, int(pid)))

    def merge_people(self, pid, into):
        """"É a mesma pessoa": os rostos de `pid` passam para `into`."""
        with self.lock:
            if self.person(pid) and self.person(into) and int(pid) != int(into):
                self.db.execute('UPDATE faces SET person=? WHERE person=?', (int(into), int(pid)))
                self.db.execute('UPDATE people SET name=COALESCE(name, (SELECT name FROM people WHERE id=?)) WHERE id=?',
                                (int(pid), int(into)))
                self.db.execute('DELETE FROM people WHERE id=?', (int(pid),))

    def hide_person(self, pid, on=True):
        with self.lock:
            self.db.execute('UPDATE people SET hidden=? WHERE id=?', (int(bool(on)), int(pid)))

    def face_crop(self, fid):
        """Recorte quadrado do rosto, guardado em cache."""
        out = self.thumbs / 'rostos' / f'{int(fid)}.webp'
        if out.exists():
            return out
        r = self.q('SELECT m.path, f.x1, f.y1, f.x2, f.y2 FROM faces f JOIN media m ON m.id=f.media WHERE f.id=?', (int(fid),))
        if not r:
            raise FileNotFoundError(fid)
        path, x1, y1, x2, y2 = r[0]
        with self.gate, Image.open(self.root / path) as im:
            im.draft('RGB', (1600, 1600))
            im = ImageOps.exif_transpose(im).convert('RGB')
            w, h = im.size
            cx, cy, s = (x1 + x2) / 2 * w, (y1 + y2) / 2 * h, max((x2 - x1) * w, (y2 - y1) * h) * 0.7
            face = im.crop((int(cx - s), int(cy - s), int(cx + s), int(cy + s))).resize((192, 192), Image.LANCZOS)
        out.parent.mkdir(parents=True, exist_ok=True)
        face.save(out, 'WEBP', quality=80)
        return out

    # --- álbuns (só agrupam: excluir um álbum não mexe nas fotos) ---
    def albums(self, grp):
        return [dict(r) for r in self.q(
            'SELECT a.id, a.name, a.created, a.changed, COUNT(m.id) AS itens, MAX(m.taken) AS recente, '
            '(SELECT i2.media FROM album_items i2 JOIN media m2 ON m2.id=i2.media WHERE i2.album=a.id AND m2.trashed=0 '
            ' AND m2.locked=0 ORDER BY m2.taken DESC LIMIT 1) AS capa '
            'FROM albums a LEFT JOIN album_items i ON i.album=a.id '
            'LEFT JOIN media m ON m.id=i.media AND m.trashed=0 AND m.locked=0 WHERE a.grp=? GROUP BY a.id', (int(grp),))]

    def album_create(self, grp, name, ids=()):
        now = int(time.time())
        with self.lock:
            aid = self.db.execute('INSERT INTO albums(grp, name, created, changed) VALUES(?,?,?,?)',
                                  (int(grp), name.strip() or 'Sem título', now, now)).lastrowid
        self.album_add(aid, ids)
        return aid

    def album_add(self, aid, ids):
        with self.lock:
            self.db.executemany('INSERT OR IGNORE INTO album_items VALUES(?,?)', [(int(aid), int(i)) for i in ids])
            self.db.execute('UPDATE albums SET changed=? WHERE id=?', (int(time.time()), int(aid)))

    def album_remove(self, aid, ids):
        with self.lock:
            self.db.executemany('DELETE FROM album_items WHERE album=? AND media=?', [(int(aid), int(i)) for i in ids])
            self.db.execute('UPDATE albums SET changed=? WHERE id=?', (int(time.time()), int(aid)))

    def album_rename(self, aid, name):
        with self.lock:
            self.db.execute('UPDATE albums SET name=?, changed=? WHERE id=?', (name.strip(), int(time.time()), int(aid)))

    def album_delete(self, aid):
        with self.lock:
            self.db.execute('DELETE FROM album_items WHERE album=?', (int(aid),))
            self.db.execute('DELETE FROM albums WHERE id=?', (int(aid),))

    # --- lixeira (reversível; o programa nunca apaga de vez) ---
    def _to_trash(self, src: Path, grp, media=None, why=None):
        orig = self.rel(src)
        dest = place(src, self.trash / orig)
        self.db.execute('INSERT INTO trash(orig, here, media, at, grp, why) VALUES(?,?,?,?,?,?)',
                        (orig, self.rel(dest), media, int(time.time()), int(grp), why))
        return dest

    def trash_media(self, ids):
        with self.lock:
            for i in ids:
                r = self.get(i)
                if not r['trashed']:
                    dest = self._to_trash(self.root / r['path'], r['grp'], i)
                    self.db.execute('UPDATE media SET trashed=1, path=? WHERE id=?', (self.rel(dest), i))

    def trash_drive(self, grp, rels):
        with self.lock:
            for rel in rels:
                p = self.drive_path(grp, rel)
                if p == self.drive_dir(grp):
                    raise PermissionError('A pasta Drive em si não pode ir para a lixeira')
                self._to_trash(p, grp)
                self.db.execute('DELETE FROM stars WHERE grp=? AND (path=? OR path LIKE ?)', (int(grp), rel, rel + '/%'))

    def list_trash(self, grp, kind=None):
        """kind: 'fotos' (o que saiu das Fotos) ou 'drive' (arquivos e versões anteriores); None = tudo."""
        out = [dict(r) | {'name': Path(r['orig']).name} for r in
               self.q('SELECT id, orig, here, media, at, why FROM trash WHERE grp=? ORDER BY at DESC', (int(grp),))]
        if kind:
            out = [t for t in out if (t['media'] is not None or bool(re.search(r'(^|/)(Photos|Fotos)/', t['orig']))) == (kind == 'fotos')]
        return out

    def restore(self, ids):
        with self.lock:
            for i in ids:
                r = self.q('SELECT orig, here, media FROM trash WHERE id=?', (int(i),))
                if not r:
                    continue
                orig, here, media = r[0]
                dest = place(self.root / here, self.root / orig)
                if media:
                    self.db.execute('UPDATE media SET trashed=0, path=? WHERE id=?', (self.rel(dest), media))
                self.db.execute('DELETE FROM trash WHERE id=?', (int(i),))

    # --- sugestões da IA ---
    def suggestions(self, grp):
        base = 'trashed=0 AND locked=0 AND grp=?'
        rows = self.q(f"SELECT id, taken, dhash, blur FROM media WHERE {base} AND kind='photo' "
                      'AND dhash IS NOT NULL ORDER BY taken', (int(grp),))
        blurry = self.q(f'SELECT id FROM media WHERE {base} AND blur < ? ORDER BY taken DESC', (int(grp), ai.BLURRY))
        shots = self.q(f'SELECT id FROM media WHERE {base} AND screenshot=1 ORDER BY taken DESC', (int(grp),))
        return {'parecidas': ai.similar_groups([tuple(r) for r in rows]),
                'borradas': [r[0] for r in blurry], 'capturas': [r[0] for r in shots]}

    # --- drive (é só uma pasta; o Explorer também pode mexer nela) ---
    def drive_dir(self, grp):
        d = self.group_dir(grp) / 'Drive'
        d.mkdir(parents=True, exist_ok=True)
        return d

    def drive_path(self, grp, rel=''):
        base = self.drive_dir(grp)
        p = (base / (rel or '')).resolve()
        if p != base and base not in p.parents:
            raise PermissionError('Fora do Drive')
        return p

    def _entry(self, grp, p: Path, st=None, stars=None):
        base = self.drive_dir(grp)
        st = st or p.stat()
        rel = p.relative_to(base).as_posix()
        if stars is None:
            stars = {r[0] for r in self.q('SELECT path FROM stars WHERE grp=?', (int(grp),))}
        return {'path': rel, 'name': p.name, 'dir': p.is_dir(), 'size': 0 if p.is_dir() else st.st_size,
                'mtime': int(st.st_mtime), 'star': rel in stars}

    def list_drive(self, grp, rel=''):
        stars = {r[0] for r in self.q('SELECT path FROM stars WHERE grp=?', (int(grp),))}
        out = []
        with os.scandir(self.drive_path(grp, rel)) as it:
            for e in it:
                if not e.name.startswith(('.', '~$')):
                    out.append(self._entry(grp, Path(e.path), e.stat(), stars))
        return sorted(out, key=lambda e: (not e['dir'], e['name'].lower()))

    def _walk(self, grp):
        base = self.drive_dir(grp)
        for dirpath, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for name in dirs + files:
                if not name.startswith(('.', '~$')):
                    yield Path(dirpath, name)

    def search_drive(self, grp, q, limit=300):
        q = q.lower()
        hits = [p for p in self._walk(grp) if q in p.name.lower()]
        return [self._entry(grp, p) for p in hits[:limit]]

    def recent_drive(self, grp, limit=100):
        files = sorted((p for p in self._walk(grp) if p.is_file()), key=lambda p: p.stat().st_mtime, reverse=True)
        return [self._entry(grp, p) for p in files[:limit]]

    def starred(self, grp):
        out = []
        for (rel,) in self.q('SELECT path FROM stars WHERE grp=? ORDER BY path', (int(grp),)):
            p = self.drive_path(grp, rel)
            if p.exists():
                out.append(self._entry(grp, p))
        return out

    def star(self, grp, rels, on):
        with self.lock:
            for rel in rels:
                self.drive_path(grp, rel)
                self.db.execute('INSERT OR IGNORE INTO stars VALUES(?,?)' if on else
                                'DELETE FROM stars WHERE grp=? AND path=?', (int(grp), rel))

    def _restar(self, grp, old, new):
        self.db.execute('UPDATE stars SET path = ? || substr(path, ?) WHERE grp=? AND (path=? OR path LIKE ?)',
                        (new, len(old) + 1, int(grp), old, old + '/%'))

    def mkdir(self, grp, rel, name):
        (self.drive_path(grp, rel) / safe_name(name)).mkdir()  # já existe -> erro, não mistura pastas

    def rename(self, grp, rel, name):
        p = self.drive_path(grp, rel)
        if p == self.drive_dir(grp):
            raise PermissionError('Não dá para renomear o Drive')
        dest = p.with_name(safe_name(name))
        with self.lock:
            os.rename(p, dest)  # no Windows falha se o nome já existe
            self._restar(grp, rel, dest.relative_to(self.drive_dir(grp)).as_posix())

    def move(self, grp, rels, dest_rel):
        dest = self.drive_path(grp, dest_rel)
        if not dest.is_dir():
            raise FileNotFoundError(dest_rel)
        with self.lock:
            for rel in rels:
                src = self.drive_path(grp, rel)
                if src == dest or src in dest.parents:
                    raise PermissionError('Uma pasta não pode ir para dentro dela mesma')
                if src.parent == dest:
                    continue
                new = place(src, dest / src.name)  # nunca sobrescreve: vira "nome (1)"
                self._restar(grp, rel, new.relative_to(self.drive_dir(grp)).as_posix())

    def receive(self, stream, length, name):
        """Grava um upload em .relicario/tmp; quem chama decide para onde mover."""
        tmp = self.staging().with_suffix(os.path.splitext(name)[1].lower())
        with open(tmp, 'xb') as f:
            left = length
            while left > 0:
                b = stream.read(min(BUF, left))
                if not b:
                    raise ConnectionError('Envio interrompido')
                f.write(b)
                left -= len(b)
        return tmp

    def upload_drive(self, grp, stream, length, rel, name):
        tmp = self.receive(stream, length, name)
        return place(tmp, self.drive_path(grp, rel) / safe_name(name)).name
