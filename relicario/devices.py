"""Aparelhos: unidades com letra (cartão de câmera, pendrive, pasta do PC) e celulares/câmeras por USB (MTP).

Nenhuma função aqui apaga arquivo no aparelho. "Substituir" só acontece quando o usuário escolhe.
"""
import ctypes
import json
import os
import shutil
import subprocess
import tempfile
import threading
import uuid
from pathlib import Path

from PIL import Image

from .vault import MEDIA, NO_WINDOW, PHOTO, copy_hash, safe_name

PS = Path(__file__).with_name('mtp.ps1')
k32 = ctypes.windll.kernel32 if os.name == 'nt' else None
SKIP_DIRS = {'System Volume Information', '$RECYCLE.BIN', 'Trash', 'Lixeira', '.relicario', 'WhatsApp Stickers'}
_WA = 'Android/media/com.whatsapp/WhatsApp/Media/'
# Pastas do celular que vão para o Drive do grupo (fotos e vídeos de qualquer pasta já vão para Fotos)
PHONE_FOLDERS = ['Documents', 'Download', 'Music', 'Recordings', 'Audiobooks', 'Podcasts', 'Telegram',
                 _WA + 'WhatsApp Documents', _WA + 'WhatsApp Audio', _WA + 'WhatsApp Voice Notes',
                 'WhatsApp/Media/WhatsApp Documents', 'WhatsApp/Media/WhatsApp Audio',
                 'WhatsApp/Media/WhatsApp Voice Notes', 'Android/media/org.telegram.messenger/Telegram']


def drive_dest(p):
    """'Armazenamento interno/Android/media/.../WhatsApp Documents/a.pdf' -> 'Phone/WhatsApp Documents/a.pdf'.
    Sem o nome do armazenamento, o mesmo arquivo em dois celulares do grupo cai no mesmo lugar (fica o mais novo)."""
    sub = p.split('/', 1)[1]
    for inc in sorted(PHONE_FOLDERS, key=len, reverse=True):
        if sub.lower().startswith(inc.lower() + '/'):
            sub = inc.rsplit('/', 1)[-1] + sub[len(inc):]
            break
    return 'Phone/' + '/'.join(safe_name(part) for part in sub.split('/'))


def _ps(cmd, dev='', a='', b='', cancel=None):
    """Roda o mtp.ps1 e devolve as linhas JSON conforme chegam."""
    p = subprocess.Popen(['powershell', '-NoProfile', '-NonInteractive', '-ExecutionPolicy', 'Bypass',
                          '-File', str(PS), cmd, dev, str(a), str(b)],
                         stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding='utf-8',
                         errors='replace', creationflags=NO_WINDOW)
    try:
        for line in p.stdout:
            if cancel is not None and cancel.is_set():
                return
            line = line.strip().lstrip('﻿')
            if not line.startswith('{'):
                continue
            r = json.loads(line, strict=False)  # nome de arquivo com caractere de controle não quebra a leitura
            if 'fatal' in r:
                msg = r['fatal']
                if 'BLOQUEADO' in msg:
                    msg = ('O aparelho não liberou os arquivos. Desbloqueie a tela e, na notificação "USB", '
                           'escolha "Transferência de arquivos" (no iPhone, toque em "Confiar").')
                raise RuntimeError('O aparelho foi desconectado.' if 'DESCONECTADO' in msg else msg)
            yield r
        if p.wait() and cancel is None:
            raise RuntimeError(p.stderr.read()[-500:] or 'Falha ao falar com o aparelho')
    finally:
        if p.poll() is None:
            p.kill()


class Drive:
    """Cartão SD, pendrive, câmera como disco ou uma pasta do próprio PC."""
    kind = 'drive'

    def __init__(self, root, name, key, label):
        self.root, self.name, self.key, self.label = Path(root), name, key, label
        self.id = ('dir:' if key.startswith('dir:') else 'drive:') + str(root)

    def public(self):
        return {'id': self.id, 'key': self.key, 'name': self.name, 'label': self.label, 'kind': self.kind, 'writable': True}

    def scan(self, cancel, skip=None, since=0, leaves=()):  # disco com letra: ler tudo é rápido
        for dirpath, dirs, files in os.walk(self.root):
            if cancel.is_set():
                return
            dirs[:] = [d for d in dirs if not d.startswith(('.', '$')) and d not in SKIP_DIRS
                       and (skip is None or Path(dirpath, d) != skip)]
            for f in files:
                if os.path.splitext(f)[1].lower() in MEDIA:
                    p = os.path.join(dirpath, f)
                    try:
                        st = os.stat(p)
                    except OSError:
                        continue
                    yield {'p': os.path.relpath(p, self.root).replace('\\', '/'), 's': st.st_size, 'm': int(st.st_mtime)}

    def pull(self, items, tmp, cancel):
        """Gera (item, arquivo_temporário, hash, erro). Copia e calcula o hash numa leitura só."""
        for it in items:
            if cancel.is_set():
                return
            dst = tmp / (uuid.uuid4().hex + os.path.splitext(it['p'])[1].lower())
            try:
                h = copy_hash(self.root / it['p'], dst)
            except OSError as e:
                dst.unlink(missing_ok=True)  # cópia pela metade (cartão removido): só a nossa cópia temporária
                yield it, None, None, str(e)
                continue
            yield it, dst, h, None

    def listdir(self, rel):
        out = []
        with os.scandir(self.root / rel) as entries:
            for e in entries:
                if e.name.startswith(('.', '$')) or e.name in SKIP_DIRS:
                    continue
                st = e.stat()
                out.append({'name': e.name, 'dir': e.is_dir(), 'size': st.st_size, 'mtime': int(st.st_mtime)})
        return out

    def send(self, plan, dest, tmp, cancel):
        """plan: [(origem, nome, substituir)]. Gera (nome, erro)."""
        d = self.root / dest
        d.mkdir(parents=True, exist_ok=True)
        for src, name, replace in plan:
            if cancel.is_set():
                return
            part = d / f'.{name}.relicario-parte'
            try:  # grava ao lado e só dá o nome final quando a cópia terminou inteira
                part.unlink(missing_ok=True)
                copy_hash(src, part)
                (os.replace if replace else os.rename)(part, d / name)  # sem "substituir", rename falha se já existir
                yield name, None
            except OSError as e:
                part.unlink(missing_ok=True)
                yield name, str(e)


_busy = {}  # um celular por vez: duas leituras simultâneas devolveram listas incompletas sem dar erro


class Mtp:
    """Android, iPhone e câmeras PTP pelo USB."""
    kind = 'mtp'

    def __init__(self, name, key):
        self.name, self.key, self.id = name, 'mtp:' + key, 'mtp:' + name
        self.iphone = any(w in name.lower() for w in ('iphone', 'ipad', 'apple'))
        self.label = 'iPhone ou iPad pelo USB' if self.iphone else 'Celular ou câmera pelo USB'
        self.lock = _busy.setdefault(name, threading.Lock())

    def public(self):
        # A Apple só libera leitura do DCIM pelo USB; voltar fotos para o iPhone exige o app Fotos/iTunes.
        return {'id': self.id, 'key': self.key, 'name': self.name, 'label': self.label, 'kind': self.kind, 'writable': not self.iphone}

    def scan(self, cancel, skip=None, since=0, leaves=()):
        """Gera arquivos ({p, s, m, k}) e pastas ({d, leaf}). Com `since`, pastas finais sem mudança não são lidas."""
        with tempfile.NamedTemporaryFile('w', encoding='utf-8', suffix='.txt', delete=False) as f:
            f.write('\n'.join([str(int(since))] + list(leaves)))
        try:
            with self.lock:
                yield from _ps('scan', self.name, '|'.join(PHONE_FOLDERS), f.name, cancel=cancel)
        finally:
            os.unlink(f.name)

    def pull(self, items, tmp, cancel):
        lst, stage = tmp / f'{uuid.uuid4().hex}.txt', tmp / uuid.uuid4().hex
        lst.write_text('\n'.join(i['p'] for i in items), encoding='utf-8')
        with self.lock:
            for r in _ps('pull', self.name, lst, stage, cancel=cancel):
                yield items[r['i']], (Path(r['f']) if 'f' in r else None), None, r.get('e')

    def listdir(self, rel):
        if not self.lock.acquire(timeout=5):
            raise RuntimeError('O aparelho está ocupado com uma cópia. Tente de novo quando ela terminar.')
        try:
            return list(_ps('list', self.name, rel))
        finally:
            self.lock.release()

    def send(self, plan, dest, tmp, cancel):
        lst = tmp / f'{uuid.uuid4().hex}.txt'
        lst.write_text('\n'.join(f'{s}\t{n}\t{int(r)}' for s, n, r in plan), encoding='utf-8')
        with self.lock:
            for r in _ps('send', self.name, lst, dest, cancel=cancel):
                yield r['name'], r.get('e')


def _volume(root):
    name, serial = ctypes.create_unicode_buffer(261), ctypes.c_uint32()
    if not k32.GetVolumeInformationW(root, name, 261, ctypes.byref(serial), None, None, None, 0):
        return None
    return name.value, f'{serial.value:08X}'


def list_devices(vault_root=None):
    out = []
    mask = k32.GetLogicalDrives()
    for i in range(26):
        root = f'{chr(65 + i)}:\\'
        if not mask >> i & 1 or root[0] == 'C' or (vault_root and str(vault_root).upper().startswith(root)):
            continue
        t = k32.GetDriveTypeW(root)
        if t == 2 or (t == 3 and os.path.isdir(root + 'DCIM')):  # removível, ou disco com fotos de câmera
            vol = _volume(root)
            if vol:
                label = 'Cartão de memória ou pendrive' if t == 2 else 'Câmera ou disco com DCIM'
                out.append(Drive(root, f'{vol[0] or "Disco"} ({root[:2]})', f'vol:{vol[1]}', label))
    try:
        out += [Mtp(r['name'], r['key']) for r in _ps('devices')]
    except RuntimeError:
        pass
    return out


def folder_source(path):
    p = Path(path).resolve()
    return Drive(p, p.name or str(p), f'dir:{p}', 'Pasta do computador')


def complete(it, staged: Path):
    """A cópia do celular chegou inteira? Se ele desconectar no meio, o Windows pode deixar o arquivo cortado."""
    with open(staged, 'rb+') as f:  # garante que está no disco antes de virar o arquivo definitivo
        os.fsync(f.fileno())
    if it.get('s') and staged.stat().st_size < it['s']:
        return False
    if staged.suffix.lower() != os.path.splitext(it['p'])[1].lower() and staged.suffix.lower() in PHOTO:
        try:  # o iPhone converteu (HEIC -> JPG): o tamanho muda, então confere se a imagem abre inteira
            with Image.open(staged) as im:
                im.load()
        except Exception:
            return False
    return True


def unique_dir(tmp):
    d = tmp / uuid.uuid4().hex
    d.mkdir()
    return d


def stage_named(src: Path, d: Path, name):
    """Cópia (ou hard link instantâneo, no NTFS) com outro nome, para "manter os dois" no aparelho."""
    dst = d / name
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)
    return dst
