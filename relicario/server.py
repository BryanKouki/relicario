"""Servidor HTTP (só biblioteca padrão). Um para a janela do programa (127.0.0.1) e, se ligado,
outro HTTPS com senha para outros aparelhos da rede (ou do Tailscale)."""
import functools
import hashlib
import hmac
import json
import mimetypes
import os
import re
import secrets
import ssl
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, quote, unquote, urlsplit

from . import __version__, devices, faces, jobs, models
from .vault import BUF, HEIF, Vault

WEB = Path(__file__).with_name('web')
HOME = Path(os.environ.get('APPDATA', Path.home())) / 'Relicario'
CONFIG = HOME / 'config.json'
REMOTE_PORT = 8443
TOKEN = secrets.token_urlsafe(24)  # protege a janela local contra sites abertos no navegador
mimetypes.add_type('image/heic', '.heic')
mimetypes.add_type('image/webp', '.webp')
mimetypes.add_type('application/manifest+json', '.webmanifest')
mimetypes.add_type('text/javascript', '.js')


class App:
    vault: Vault | None = None
    job: jobs.Job | None = None
    devs: dict = {}
    remote = None  # servidor HTTPS ligado
    cfg: dict = {}
    login_lock = threading.Lock()
    unlocked: dict = {}  # cookie da Pasta trancada -> validade


def load_config():
    HOME.mkdir(parents=True, exist_ok=True)
    try:
        App.cfg = json.loads(CONFIG.read_text('utf-8'))
    except (OSError, ValueError):
        App.cfg = {}
    App.cfg.setdefault('segredo', secrets.token_hex(32))
    save_config()
    return App.cfg


def save_config():
    tmp = CONFIG.with_suffix('.tmp')
    tmp.write_text(json.dumps(App.cfg, ensure_ascii=False, indent=1), 'utf-8')
    os.replace(tmp, CONFIG)


def open_vault(path):
    p = Path(path)
    if p.exists() and not (p / '.relicario').exists() and any(p.iterdir()):
        p = p / 'Relicario'  # pasta com outras coisas (ex.: raiz do HD): cria uma subpasta
    App.vault = Vault(p)
    App.cfg['cofre'] = str(App.vault.root)
    save_config()


# ---------- senha e sessão do acesso remoto ----------

def hash_pw(pw, salt=None):
    salt = salt or secrets.token_hex(16)
    return f'{salt}${hashlib.pbkdf2_hmac("sha256", pw.encode(), bytes.fromhex(salt), 300_000).hex()}'


def check_pw(pw, key='senha'):
    stored = App.cfg.get(key)
    return bool(stored) and hmac.compare_digest(hash_pw(pw, stored.split('$')[0]), stored)


def make_cookie():
    exp = str(int(time.time()) + 30 * 86400)
    return exp + '.' + hmac.new(App.cfg['segredo'].encode(), exp.encode(), 'sha256').hexdigest()


def cookie_ok(c):
    exp, _, sig = (c or '').partition('.')
    good = hmac.new(App.cfg['segredo'].encode(), exp.encode(), 'sha256').hexdigest()
    return exp.isdigit() and int(exp) > time.time() and hmac.compare_digest(sig, good)


def remote_info():
    from .tls import local_ips
    on = App.remote is not None
    return {'ligado': on, 'porta': REMOTE_PORT, 'tem_senha': bool(App.cfg.get('senha')),
            'enderecos': [f'https://{ip}:{REMOTE_PORT}' for ip in local_ips() if not ip.startswith('127.')] if on else []}


def start_remote():
    from . import tls
    crt, key, _ = tls.ensure(HOME)
    srv = ThreadingHTTPServer(('0.0.0.0', REMOTE_PORT), Handler)
    srv.daemon_threads, srv.remote = True, True
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(crt, key)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    App.remote = srv


def stop_remote():
    if App.remote:
        App.remote.shutdown()
        App.remote.server_close()
        App.remote = None


# ---------- HTTP ----------

class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'Relicario'

    def log_message(self, *a):
        pass

    def do_GET(self):
        self.go('GET')

    def do_POST(self):
        self.go('POST')

    def do_PUT(self):
        self.go('PUT')

    def do_HEAD(self):
        self.go('GET')  # send() e file() não escrevem corpo quando o comando é HEAD

    @property
    def is_remote(self):
        return getattr(self.server, 'remote', False)

    def go(self, method):
        url = urlsplit(self.path)
        path, self.qs = unquote(url.path), {k: v[0] for k, v in parse_qs(url.query).items()}
        try:
            if self.is_remote:
                if path in ('/login', '/logo.svg', '/app.css', '/relicario-ca.crt', '/manifest.webmanifest', '/sw.js',
                            '/i18n.js', '/i18n-en.js', '/i18n-es.js',
                            '/icon-192.png', '/icon-512.png', '/icon-maskable-512.png', '/apple-touch-icon.png'):
                    return self.public(method, path)
                if not cookie_ok(self.cookies().get('rs')):
                    return self.redirect('/login') if path == '/' else self.json({'erro': 'Entre com a senha'}, 401)
            else:
                port = self.server.server_address[1]
                if self.headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
                    return self.json({'erro': 'host'}, 403)
                if method != 'GET' and self.headers.get('X-Token') != TOKEN:
                    return self.json({'erro': 'token'}, 403)
            self.route(method, path)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except PermissionError as e:
            self.json({'erro': str(e) or 'Sem permissão'}, 403)
        except (FileNotFoundError, KeyError) as e:
            self.json({'erro': f'Não encontrado: {e}'}, 404)
        except FileExistsError:
            self.json({'erro': 'Já existe um item com esse nome'}, 409)
        except ValueError as e:
            self.json({'erro': str(e)}, 400)
        except Exception as e:
            self.json({'erro': str(e)}, 500)

    # --- respostas ---
    def send(self, code, body: bytes, ctype, extra=()):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        for k, v in extra:
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def json(self, obj, code=200):
        self.send(code, json.dumps(obj, ensure_ascii=False).encode(), 'application/json; charset=utf-8',
                  [('Cache-Control', 'no-store')])

    def redirect(self, to, extra=()):
        self.send(303, b'', 'text/plain', [('Location', to), *extra])

    def body(self):
        n = int(self.headers.get('Content-Length') or 0)
        return json.loads(self.rfile.read(n) or b'{}')

    def file(self, p: Path, download=False, cache=False, ctype=None, sandbox=False):
        size = p.stat().st_size
        start, end, code = 0, size - 1, 200
        m = re.match(r'bytes=(\d*)-(\d*)$', self.headers.get('Range') or '')
        if m and size and (m[1] or m[2]):
            if m[1]:
                start, end = int(m[1]), int(m[2]) if m[2] else size - 1
            else:
                start = max(0, size - int(m[2]))
            end, code = min(end, size - 1), 206
            if start > end:
                return self.send(416, b'', 'text/plain', [('Content-Range', f'bytes */{size}')])
        self.send_response(code)
        self.send_header('Content-Type', ctype or mimetypes.guess_type(p.name)[0] or 'application/octet-stream')
        self.send_header('Content-Length', str(end - start + 1))
        self.send_header('Accept-Ranges', 'bytes')
        self.send_header('Cache-Control', 'max-age=31536000, immutable' if cache else 'no-cache')
        if code == 206:
            self.send_header('Content-Range', f'bytes {start}-{end}/{size}')
        if sandbox and p.suffix.lower() != '.pdf':  # HTML/SVG do Drive não rodam script na origem do programa
            self.send_header('Content-Security-Policy', 'sandbox')
        if download:
            self.send_header('Content-Disposition', f"attachment; filename*=UTF-8''{quote(p.name)}")
        self.end_headers()
        if self.command == 'HEAD':
            return
        with open(p, 'rb') as f:
            f.seek(start)
            left = end - start + 1
            while left > 0 and (b := f.read(min(BUF, left))):
                self.wfile.write(b)
                left -= len(b)

    def static(self, name):
        p = (WEB / name).resolve()
        if WEB.resolve() not in p.parents or not p.is_file():
            raise FileNotFoundError(name)
        if name == 'index.html':
            html = p.read_text('utf-8').replace('__TOKEN__', TOKEN if not self.is_remote else '')
            return self.send(200, html.encode(), 'text/html; charset=utf-8', [('Cache-Control', 'no-store')])
        self.file(p)

    def public(self, method, path):
        if path == '/relicario-ca.crt':
            return self.file(HOME / 'relicario-ca.crt', download=True, ctype='application/x-x509-ca-cert')
        if path != '/login':
            return self.static(path[1:])
        if method == 'POST':
            n = int(self.headers.get('Content-Length') or 0)
            pw = parse_qs(self.rfile.read(min(n, 4096)).decode()).get('senha', [''])[0]
            with App.login_lock:  # uma tentativa por vez, com atraso: atrapalha quem tenta adivinhar
                ok = check_pw(pw)
                if not ok:
                    time.sleep(1.5)
            if ok:
                return self.redirect('/', [('Set-Cookie', f'rs={make_cookie()}; Path=/; Max-Age=2592000; '
                                                          'HttpOnly; Secure; SameSite=Strict')])
            return self.redirect('/login?erro=1')
        self.static('login.html')

    def need_vault(self):
        if not App.vault:
            raise PermissionError('Escolha primeiro onde guardar (o HD ou SSD externo)')
        return App.vault

    def local_only(self):
        if self.is_remote:
            raise PermissionError('Só pode ser feito no computador onde o Relicário está aberto')

    def cookies(self):
        return dict(c.strip().split('=', 1) for c in (self.headers.get('Cookie') or '').split(';') if '=' in c)

    def unlocked(self):
        exp = App.unlocked.get(self.cookies().get('tr', ''), 0)
        return exp > time.time()

    def need_unlocked(self):
        if not self.unlocked():
            raise PermissionError('Pasta trancada: digite o PIN')

    def media_ok(self, v, mid):
        if v.get(mid)['locked']:
            self.need_unlocked()
        return mid

    def device(self, did):
        if did.startswith('dir:'):
            return devices.folder_source(did[4:])
        if did not in App.devs:
            App.devs = {d.id: d for d in devices.list_devices(App.vault and App.vault.root)}
        if did not in App.devs:
            raise FileNotFoundError('O aparelho não está mais conectado')
        return App.devs[did]

    def send_dest(self, d, b):
        """Pasta para o que não tem lugar de origem. Sem escolha: Relicario no primeiro armazenamento do celular."""
        if b.get('dest') or d.kind != 'mtp':
            return b.get('dest', '')
        storages = [e['name'] for e in d.listdir('') if e['dir']]
        if not storages:
            raise RuntimeError('O aparelho não mostrou nenhum armazenamento')
        return f'{storages[0]}/Relicario'

    def start(self, kind, title, fn, *args):
        if App.job and App.job.public()['running']:
            return self.json({'erro': 'Já tem uma cópia em andamento. Espere terminar.'}, 409)
        App.job = jobs.run(jobs.Job(kind, title), fn, *args)
        self.json(App.job.public())

    # --- rotas ---
    def route(self, method, path):
        if method == 'GET' and (path == '/' or '.' in path.rsplit('/', 1)[-1]) and not path.startswith(('/t/', '/p/', '/f/', '/drive/')):
            return self.static('index.html' if path == '/' else path[1:])
        V, Q = App.vault, self.qs
        G = int(Q.get('g') or 1)
        if V:
            V.group_dir(G)  # grupo inexistente -> 404
        if method == 'GET':
            if path == '/api/state':
                missing = App.cfg.get('cofre') if not V else None
                return self.json({'cofre': str(V.root) if V else None, 'faltando': missing, 'local': not self.is_remote,
                                  'stats': V.stats() if V else None, 'heif': HEIF, 'versao': __version__, 'libs': V.libraries() if V else [],
                                  'job': App.job.public() if App.job else None, 'tem_pin': bool(App.cfg.get('pin')),
                                  'destrancado': self.unlocked(), 'ia': {'pessoas': bool(V) and models.installed(V, 'pessoas')},
                                  'remoto': remote_info() if not self.is_remote else None})
            if path == '/api/job':
                return self.json(App.job.public() if App.job else None)
            v = self.need_vault()
            if path == '/api/media':
                view = Q.get('view', 'all')
                if view == 'locked':
                    self.need_unlocked()
                return self.json({'items': v.list_media(G, Q.get('q', ''), view, Q.get('album'), Q.get('person'), Q.get('limit'))})
            if m := re.fullmatch(r'/api/media/(\d+)', path):
                return self.json(v.get(self.media_ok(v, int(m[1]))))
            if m := re.fullmatch(r'/([tpf])/(\d+)', path):
                i = self.media_ok(v, int(m[2]))
                if m[1] == 't':
                    t = v.thumb(i)
                    return self.file(t, cache=True) if t else self.json({'erro': 'sem miniatura'}, 404)
                return self.file(v.preview(i), cache=True) if m[1] == 'p' else self.file(v.file(i), download=True)
            if path == '/api/people':
                return self.json(v.people(G))
            if m := re.fullmatch(r'/api/people/(\d+)', path):
                return self.json(v.person(int(m[1])))
            if m := re.fullmatch(r'/face/(\d+)', path):
                mid = v.q('SELECT media FROM faces WHERE id=?', (int(m[1]),))
                self.media_ok(v, mid[0][0] if mid else 0)
                return self.file(v.face_crop(int(m[1])), cache=True)
            if path == '/api/ai/models':
                return self.json(models.status(v))
            if path == '/api/map':
                return self.json(v.map_points(G))
            if path == '/api/albums':
                return self.json(v.albums(G))
            if path == '/api/trash':
                return self.json(v.list_trash(G, Q.get('kind')))
            if path == '/api/ai':
                return self.json(v.suggestions(G))
            if path == '/api/drive':
                return self.json(v.list_drive(G, Q.get('path', '')))
            if path == '/api/drive/search':
                return self.json(v.search_drive(G, Q.get('q', '')))
            if path == '/api/drive/recent':
                return self.json(v.recent_drive(G))
            if path == '/api/drive/starred':
                return self.json(v.starred(G))
            if path.startswith('/drive/'):
                return self.file(v.drive_path(G, path[7:]), download=Q.get('baixar') == '1', sandbox=True)
            if path == '/api/devices':
                App.devs = {d.id: d for d in devices.list_devices(v.root)}
                conn = {d.key: d.public() | {'lib': v.library_for(d.key, d.name)} for d in App.devs.values()}
                return self.json({'libs': v.libraries(), 'connected': conn})
            if path == '/api/devices/dir':
                return self.json(sorted(self.device(Q['id']).listdir(Q.get('path', '')),
                                        key=lambda e: (not e['dir'], e['name'].lower())))
        if method == 'PUT':
            v, n = self.need_vault(), int(self.headers.get('Content-Length') or 0)
            if path == '/api/drive/upload':
                return self.json({'name': v.upload_drive(G, self.rfile, n, Q.get('dir', ''), Q['name'])})
            if path == '/api/media/upload':  # foto enviada pelo navegador do celular, pela rede
                tmp = v.receive(self.rfile, n, Q['name'])
                mid, new = v.ingest(tmp, Q['name'], int(Q.get('mtime') or 0) or None, 'Envio pela rede', G)
                return self.json({'id': mid, 'novo': new})
        if method == 'POST':
            b = self.body()
            if path == '/api/vault':
                self.local_only()
                if App.job and App.job.public()['running']:
                    raise PermissionError('Espere a cópia terminar')
                open_vault(b['path'])
                return self.json({'cofre': str(App.vault.root)})
            if path == '/api/remote':
                self.local_only()
                if b.get('senha'):
                    if len(b['senha']) < 6:
                        raise ValueError('Use uma senha com pelo menos 6 caracteres')
                    App.cfg['senha'] = hash_pw(b['senha'])
                    App.cfg['segredo'] = secrets.token_hex(32)  # trocar a senha desconecta todo mundo
                if 'ligado' in b:
                    if b['ligado'] and not App.cfg.get('senha'):
                        raise ValueError('Defina uma senha antes de liberar o acesso')
                    stop_remote()
                    if b['ligado']:
                        start_remote()
                    App.cfg['remoto'] = bool(b['ligado'])
                save_config()
                return self.json(remote_info())
            if path == '/api/locked/pin':
                if App.cfg.get('pin') and not check_pw(b.get('atual', ''), 'pin'):
                    raise PermissionError('PIN atual incorreto')
                if not re.fullmatch(r'\d{4,12}', b.get('pin', '')):
                    raise ValueError('O PIN deve ter de 4 a 12 números')
                App.cfg['pin'] = hash_pw(b['pin'])
                save_config()
                return self.json({})
            if path == '/api/locked/unlock':
                with App.login_lock:
                    ok = check_pw(b.get('pin', ''), 'pin')
                    if not ok:
                        time.sleep(1.5)
                if not ok:
                    raise PermissionError('PIN incorreto')
                tok = secrets.token_urlsafe(24)
                App.unlocked = {k: e for k, e in App.unlocked.items() if e > time.time()} | {tok: time.time() + 600}
                return self.send(200, b'{}', 'application/json', [('Set-Cookie', f'tr={tok}; Path=/; HttpOnly; SameSite=Strict')])
            if path == '/api/locked/lock':
                App.unlocked.pop(self.cookies().get('tr', ''), None)
                return self.json({})
            if path == '/api/open':
                self.local_only()
                v = self.need_vault()
                target = {'lixeira': v.trash, 'cofre': v.root, 'ca': HOME}.get(b['what']) or v.drive_path(G, b.get('path', ''))
                os.startfile(target)
                return self.json({})
            v = self.need_vault()
            if path == '/api/media/flag':
                if b['flag'] == 'locked' or any(v.get(i)['locked'] for i in b['ids']):
                    if b['flag'] != 'locked' or not b['on']:
                        self.need_unlocked()  # tirar da Pasta trancada exige o PIN
                    if not App.cfg.get('pin'):
                        raise PermissionError('Crie um PIN para a Pasta trancada primeiro')
                v.set_flag(b['ids'], b['flag'], b['on'])
                return self.json({})
            if path == '/api/media/edit':
                v.edit(self.media_ok(v, int(b['id'])), b['fields'])
                return self.json({})
            if path == '/api/media/trash':
                for i in b['ids']:
                    self.media_ok(v, int(i))
                v.trash_media(b['ids'])
                return self.json({})
            if path == '/api/people/rename':
                v.rename_person(b['id'], b['name'])
                return self.json({})
            if path == '/api/people/merge':
                v.merge_people(b['id'], b['into'])
                return self.json({})
            if path == '/api/people/hide':
                v.hide_person(b['id'], b.get('on', True))
                return self.json({})
            if path == '/api/ai/download':
                self.local_only()
                models.download(v, b['key'])
                return self.json({})
            if path == '/api/ai/cancel':
                models.cancel(b['key'])
                return self.json({})
            if path == '/api/ai/faces':
                if not models.installed(v, 'pessoas'):
                    raise PermissionError('Baixe primeiro a IA de Pessoas em Preferências')
                return self.start('faces', 'Procurando pessoas nas fotos', faces.analyze, v)
            if path == '/api/albums':
                return self.json({'id': v.album_create(G, b['name'], b.get('ids', []))})
            if path == '/api/albums/add':
                v.album_add(b['id'], b['ids'])
                return self.json({})
            if path == '/api/albums/remove':
                v.album_remove(b['id'], b['ids'])
                return self.json({})
            if path == '/api/albums/rename':
                v.album_rename(b['id'], b['name'])
                return self.json({})
            if path == '/api/albums/delete':
                v.album_delete(b['id'])
                return self.json({})
            if path == '/api/trash/restore':
                v.restore(b['ids'])
                return self.json({})
            if path == '/api/drive/mkdir':
                v.mkdir(G, b.get('dir', ''), b['name'])
                return self.json({})
            if path == '/api/drive/rename':
                v.rename(G, b['path'], b['name'])
                return self.json({})
            if path == '/api/drive/move':
                v.move(G, b['paths'], b.get('dest', ''))
                return self.json({})
            if path == '/api/drive/star':
                v.star(G, b['paths'], b['on'])
                return self.json({})
            if path == '/api/drive/trash':
                v.trash_drive(G, b['paths'])
                return self.json({})
            if path == '/api/devices/combine':
                return self.json({'lib': v.combine(b['key'], b['with'])})
            if path == '/api/devices/separate':
                return self.json({'lib': v.separate(b['key'])})
            if path == '/api/backup':
                d = self.device(b['id'])
                grp = G if d.id.startswith('dir:') else v.library_for(d.key, d.name)
                full = bool(b.get('full'))
                title = f'Backup de {d.name}' + (' (leitura completa)' if full else '')
                return self.start('backup', title, functools.partial(jobs.backup, full=full), v, d, grp)
            if path == '/api/send/check':
                d = self.device(b['id'])
                return self.json(jobs.conflicts(v, G, d, self.send_dest(d, b), b['items'], bool(b.get('original'))))
            if path == '/api/send':
                d = self.device(b['id'])
                return self.start('send', f'Enviando para {d.name}', functools.partial(jobs.send, original=bool(b.get('original'))),
                                  v, G, d, self.send_dest(d, b), b['items'], b.get('decisions', {}))
            if path == '/api/job/cancel':
                if App.job:
                    App.job.cancel.set()
                return self.json({})
        self.json({'erro': 'rota desconhecida'}, 404)


def serve_local(port=47110):
    for p in (port, 0):
        try:
            srv = ThreadingHTTPServer(('127.0.0.1', p), Handler)
            break
        except OSError:
            continue
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv
