"""Backup (aparelho -> cofre) e envio (cofre -> aparelho), um de cada vez, com progresso."""
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor

from . import devices, faces
from .vault import free_name, hash_file

WORKERS = max(2, min(6, (os.cpu_count() or 4) // 2))
FULL_EVERY = 30 * 86400  # leitura completa automática a cada 30 dias, por garantia
MARGIN = 86400  # o corte volta 1 dia: cobre diferença de relógio entre celular e PC


class Job:
    def __init__(self, kind, title):
        self.kind, self.title, self.state = kind, title, 'lendo'
        self.total = self.done = self.new = self.skipped = self.failed = self.rostos = 0
        self.current, self.errors, self.started = '', [], time.time()
        self.cancel, self._lock = threading.Event(), threading.Lock()

    def bump(self, **kw):
        with self._lock:
            for k, v in kw.items():
                setattr(self, k, getattr(self, k) + v)

    def error(self, msg):
        with self._lock:
            self.failed += 1
            self.errors.append(msg)

    def public(self):
        d = {k: v for k, v in vars(self).items() if not k.startswith('_') and k != 'cancel'}
        d['errors'] = self.errors[-50:]
        d['running'] = self.state in ('lendo', 'copiando', 'rostos')
        return d


def backup(vault, dev, grp, job: Job, full=False):
    skip = vault.root if dev.kind == 'drive' else None
    info = vault.scan_info(dev.key)
    full = full or dev.kind != 'mtp' or not info['scan_at'] or time.time() - (info['full_at'] or 0) > FULL_EVERY
    since = 0 if full else info['scan_at'] - MARGIN
    job.mode = 'completa' if full else 'novidades'
    started, items, leaves = time.time(), [], []
    for it in dev.scan(job.cancel, skip, since, () if full else info['leaves']):
        if 'd' in it:
            if it['leaf']:
                leaves.append(it['d'])
            continue
        items.append(it)
        job.current = f'{len(items)} arquivos encontrados'
    key = f'{grp}|{dev.key}'  # "já copiado" vale por grupo: o mesmo cartão pode ir para dois grupos
    seen = vault.seen_set(key)
    todo = [i for i in items if (i['p'], i['s'], i['m']) not in seen]
    job.total, job.skipped, job.state = len(todo), len(items) - len(todo), 'copiando'

    def store(it, staged, h):
        try:
            if dev.kind == 'mtp' and not devices.complete(it, staged):
                staged.unlink(missing_ok=True)
                raise IOError('a cópia chegou incompleta (o aparelho desconectou?); vai ser copiado de novo no próximo backup')
            if it.get('k') == 'f':  # arquivo comum do celular -> Drive do grupo, fica a versão mais nova
                r = vault.put_phone_file(grp, devices.drive_dest(it['p']), staged, it['m'], h, key, it)
                job.bump(done=1, new=int(r in ('novo', 'atualizado')), skipped=int(r in ('igual', 'antigo')))
                return
            # o iPhone pode converter HEIC em JPG na cópia: vale o nome do que chegou
            name = staged.name if dev.kind == 'mtp' else os.path.basename(it['p'])
            _, new = vault.ingest(staged, name, it['m'], dev.name, grp, h, key, it)
            job.bump(done=1, new=int(new), skipped=int(not new))
        except Exception as e:
            job.error(f'{it["p"]}: {e}')

    with ThreadPoolExecutor(WORKERS) as pool:  # o aparelho copia enquanto o PC gera miniaturas
        for it, staged, h, err in dev.pull(todo, vault.tmp, job.cancel):
            job.current = it['p']
            if err or staged is None:
                job.error(f'{it["p"]}: {err}')
                job.bump(done=1)
            else:
                pool.submit(store, it, staged, h)
    vault.mark_backup(dev.key)
    if dev.kind == 'mtp' and not job.cancel.is_set() and not job.failed:
        vault.save_scan(dev.key, started, full, leaves)


def resolve_items(vault, grp, items, dev=None, dest='', original=False):
    """[{m: id} | {d: caminho no Drive}] -> [(arquivo, pasta no aparelho, nome)].
    Com `original`, cada arquivo volta para a pasta e o nome que tinha neste aparelho quando foi feito o backup
    (se estava em duas pastas, volta para as duas). O que não veio deste aparelho vai para `dest`."""
    key = f'{grp}|{dev.key}' if dev is not None and original else None
    out = []
    for it in items:
        p = vault.file(int(it['m'])) if 'm' in it else vault.drive_path(grp, it['d'])
        if not p.is_file():
            continue
        places = []
        if key:
            h = vault.get(int(it['m']))['hash'] if 'm' in it else hash_file(p)
            places = [r[0].rpartition('/')[::2] for r in
                      vault.q('SELECT DISTINCT path FROM seen WHERE dev=? AND hash=?', (key, h))]
        out += [(p, folder, name) for folder, name in places] or [(p, dest, p.name)]
    return out


def _listing(dev, folder):
    """Arquivos que já existem na pasta do aparelho. Só uma pasta que não existe conta como vazia:
    qualquer outro erro (aparelho ocupado, desconectado) interrompe, para nunca sobrescrever às cegas."""
    try:
        return {e['name'].lower(): e for e in dev.listdir(folder) if not e['dir']}
    except FileNotFoundError:
        return {}
    except RuntimeError as e:
        if 'nao encontrada' in str(e):
            return {}
        raise


def conflicts(vault, grp, dev, dest, items, original=False):
    plan, out = resolve_items(vault, grp, items, dev, dest, original), []
    for folder in dict.fromkeys(f for _, f, _ in plan):
        there = _listing(dev, folder)
        for p, f, name in plan:
            if f == folder and (e := there.get(name.lower())):
                st = p.stat()
                out.append({'key': f'{f}/{name}', 'name': name, 'folder': f,
                            'local': {'size': st.st_size, 'mtime': int(st.st_mtime)},
                            'device': {'size': e.get('size'), 'mtime': e.get('mtime')}})
    return out


def send(vault, grp, dev, dest, items, decisions, job: Job, original=False):
    """decisions: {'pasta/nome': 'replace' | 'keep' | 'skip'} para cada conflito."""
    plan = resolve_items(vault, grp, items, dev, dest, original)
    folders = {}
    for src, folder, name in plan:
        folders.setdefault(folder, []).append((src, name))
    job.total, job.state = len(plan), 'copiando'
    for folder, files in folders.items():
        there = _listing(dev, folder)
        taken, batch, stage = set(there), [], None
        for src, name in files:
            choice = decisions.get(f'{folder}/{name}', 'keep') if name.lower() in there else 'new'
            if choice == 'skip':
                job.bump(skipped=1, done=1)
                continue
            if choice != 'replace':
                name = free_name(name, taken)  # "manter os dois" ou dois arquivos de mesmo nome na seleção
            taken.add(name.lower())
            if dev.kind == 'mtp' and name != src.name:
                stage = stage or devices.unique_dir(vault.tmp)
                src = devices.stage_named(src, stage, name)
            batch.append((src, name, choice == 'replace'))
        for name, err in dev.send(batch, folder, vault.tmp, job.cancel):
            job.current = f'{folder}/{name}'
            if err:
                job.error(f'{name}: {err}')
            else:
                job.bump(new=1)
            job.bump(done=1)


def run(job: Job, fn, *args):
    def go():
        try:
            fn(*args, job)
            if job.kind == 'backup' and not job.cancel.is_set():
                faces.analyze(args[0], job)  # depois do backup, as fotos novas passam pela IA de rostos
            job.state = 'cancelado' if job.cancel.is_set() else 'concluído'
        except Exception as e:
            job.errors.append(str(e))
            job.state = 'erro'
        job.current = ''
    threading.Thread(target=go, daemon=True).start()
    return job
