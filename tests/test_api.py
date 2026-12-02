"""Bateria de ponta a ponta: o servidor de verdade, falando HTTP como a tela e o app do celular falam."""
import http.client
import io
import json
import socket
import ssl
import tempfile
import time
import unittest
from pathlib import Path
from urllib.parse import quote, urlencode

from PIL import Image

from relicario import jobs, server
from relicario.vault import Vault
from tests.test_core import jpg


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class Client:
    def __init__(self, port, https=False, ca=None, host=None):
        self.port, self.https, self.ca, self.cookies = port, https, ca, {}
        self.host = host or f'127.0.0.1:{port}'

    def req(self, method, path, body=None, token=True, headers=None, raw=False):
        if self.https:
            ctx = ssl.create_default_context(cafile=str(self.ca))
            ctx.check_hostname = False  # o certificado traz os IPs da rede; aqui falamos com 127.0.0.1
            c = http.client.HTTPSConnection('127.0.0.1', self.port, context=ctx, timeout=30)
        else:
            c = http.client.HTTPConnection('127.0.0.1', self.port, timeout=30)
        h = {'Host': self.host, **(headers or {})}
        if token:
            h['X-Token'] = server.TOKEN
        if self.cookies:
            h['Cookie'] = '; '.join(f'{k}={v}' for k, v in self.cookies.items())
        if isinstance(body, (dict, list)):
            body, h['Content-Type'] = json.dumps(body).encode(), 'application/json'
        c.request(method, path, body=body, headers=h)
        r = c.getresponse()
        data = r.read()
        for v in r.headers.get_all('Set-Cookie') or []:
            k, _, rest = v.partition('=')
            self.cookies[k] = rest.split(';')[0]
        c.close()
        if raw:
            return r, data
        try:
            return r.status, json.loads(data or b'null')
        except ValueError:
            return r.status, data

    def get(self, path, **kw):
        return self.req('GET', path, **kw)

    def post(self, path, body=None, **kw):
        return self.req('POST', path, body if body is not None else {}, **kw)

    def put(self, path, data, **kw):
        return self.req('PUT', path, data, **kw)

    def wait_job(self, limit=60):
        t = time.time()
        while time.time() - t < limit:
            _, j = self.get('/api/job')
            if j and not j['running']:
                return j
            time.sleep(0.1)
        raise TimeoutError('a cópia não terminou')


def jpeg_bytes(color=(200, 40, 40), date='2024:05:12 10:30:00', gps=None):
    b = io.BytesIO()
    im = Image.new('RGB', (400, 300), color)
    for x in range(0, 400, 20):
        im.paste((255 - color[0], color[1], 255 - color[2]), (x, 0, x + 10, 300))
    ex = Image.Exif()
    ex[0x010F], ex[0x0110] = 'samsung', 'Galaxy Teste'
    ex.get_ifd(0x8769)[0x9003] = date
    im.save(b, 'JPEG', exif=ex)
    return b.getvalue()


class ServerCase(unittest.TestCase):
    """Sobe o servidor de verdade com cofre e configuração temporários."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        base = Path(self.t.name)
        server.HOME = base / 'home'
        server.HOME.mkdir()
        server.CONFIG = server.HOME / 'config.json'
        server.REMOTE_PORT = free_port()
        server.App.cfg = {'segredo': 'teste' * 8}
        server.App.vault = Vault(base / 'cofre')
        server.App.job, server.App.remote, server.App.devs, server.App.unlocked = None, None, {}, {}
        self.srv = server.serve_local(0)
        self.c = Client(self.srv.server_address[1])
        self.base = base

    def tearDown(self):
        server.stop_remote()
        self.srv.shutdown()
        self.srv.server_close()
        if server.App.job:
            server.App.job.cancel.set()
            time.sleep(0.2)
        server.App.vault.db.close()
        self.t.cleanup()

    def upload(self, data=None, name='IMG_1.jpg', mtime=1700000000):
        st, r = self.c.put(f'/api/media/upload?name={quote(name)}&mtime={mtime}', data or jpeg_bytes())
        self.assertEqual(st, 200, r)
        return r['id']


class Api(ServerCase):
    # ---------- segurança ----------
    def test_local_window_protections(self):
        self.assertEqual(self.c.get('/api/state')[0], 200)
        bad_host = Client(self.c.port, host='evil.example:80')
        self.assertEqual(bad_host.get('/api/state')[0], 403, 'DNS rebinding: só 127.0.0.1/localhost')
        self.assertEqual(self.c.post('/api/media/trash', {'ids': [1]}, token=False)[0], 403, 'sem token nada muda')
        for p in ('/../server.py', '/..%2fserver.py', '/vendor/../../server.py'):
            self.assertNotEqual(self.c.get(p)[0], 200, p)
        for p in ('/drive/../../.relicario/relicario.db', '/drive/..%2f..%2f.relicario%2frelicario.db'):
            self.assertIn(self.c.get(p)[0], (403, 404), p)
        self.assertIn(self.c.post('/api/drive/mkdir', {'dir': '../..', 'name': 'x'})[0], (403,))
        st, body = self.c.get('/')
        self.assertIn(server.TOKEN.encode(), body, 'a janela local recebe o token')

    def test_head_and_range(self):
        mid = self.upload()
        r, data = self.c.req('GET', f'/f/{mid}', raw=True)
        self.assertEqual(r.status, 200)
        self.assertIn('attachment', r.headers['Content-Disposition'])
        r2, part = self.c.req('GET', f'/f/{mid}', headers={'Range': 'bytes=10-19'}, raw=True)
        self.assertEqual((r2.status, part), (206, data[10:20]))
        r3, tail = self.c.req('GET', f'/f/{mid}', headers={'Range': 'bytes=-5'}, raw=True)
        self.assertEqual(tail, data[-5:])
        r4, _ = self.c.req('GET', f'/f/{mid}', headers={'Range': f'bytes={len(data) + 5}-'}, raw=True)
        self.assertEqual(r4.status, 416)
        r5, empty = self.c.req('HEAD', f'/f/{mid}', raw=True)
        self.assertEqual((r5.status, empty, int(r5.headers['Content-Length'])), (200, b'', len(data)))

    # ---------- fotos ----------
    def test_photo_flow(self):
        a = self.upload(jpeg_bytes((200, 40, 40)), 'IMG_1.jpg')
        b = self.upload(jpeg_bytes((40, 200, 40), date='2023:01:02 08:00:00'), 'IMG_2.jpg')
        st, dup = self.c.put('/api/media/upload?name=copia.jpg', jpeg_bytes((200, 40, 40)))
        self.assertEqual((dup['id'], dup['novo']), (a, False), 'o mesmo conteúdo não entra duas vezes')
        items = self.c.get('/api/media')[1]['items']
        self.assertEqual([r[0] for r in items], [a, b], 'mais nova primeiro')
        r, thumb = self.c.req('GET', f'/t/{a}', raw=True)
        self.assertEqual((r.status, r.headers['Content-Type'], thumb[:4]), (200, 'image/webp', b'RIFF'))
        info = self.c.get(f'/api/media/{a}')[1]
        self.assertEqual((info['make'], info['model'], info['w'], info['h']), ('samsung', 'Galaxy Teste', 400, 300))
        # edição, busca, favorito, arquivo
        self.c.post('/api/media/edit', {'id': a, 'fields': {'place': 'Casa', 'lat': 10.5, 'lon': 20.25, 'caption': 'aniversário'}})
        self.assertEqual([r[0] for r in self.c.get('/api/media?q=casa')[1]['items']], [a])
        self.assertEqual([r[0] for r in self.c.get('/api/media?q=anivers')[1]['items']], [a])
        self.assertEqual([r[0] for r in self.c.get('/api/media?q=2023')[1]['items']], [b])
        self.assertEqual([r[0] for r in self.c.get('/api/media?q=maio')[1]['items']], [a])
        self.assertEqual(self.c.get('/api/map')[1], [[a, 10.5, 20.25]])
        self.c.post('/api/media/flag', {'ids': [a], 'flag': 'fav', 'on': 1})
        self.assertEqual([r[0] for r in self.c.get('/api/media?view=fav')[1]['items']], [a])
        self.c.post('/api/media/flag', {'ids': [b], 'flag': 'archived', 'on': 1})
        self.assertEqual([r[0] for r in self.c.get('/api/media')[1]['items']], [a])
        self.assertEqual([r[0] for r in self.c.get('/api/media?view=archive')[1]['items']], [b])
        self.assertEqual(self.c.post('/api/media/flag', {'ids': [a], 'flag': 'hash', 'on': 1})[0], 400)
        # álbum
        aid = self.c.post('/api/albums', {'name': 'Viagem', 'ids': [a, b]})[1]['id']
        self.assertEqual(self.c.get('/api/albums')[1][0]['itens'], 2)
        self.assertEqual(len(self.c.get(f'/api/media?view=album&album={aid}')[1]['items']), 2)
        self.c.post('/api/albums/remove', {'id': aid, 'ids': [b]})
        self.c.post('/api/albums/rename', {'id': aid, 'name': 'Praia'})
        al = self.c.get('/api/albums')[1][0]
        self.assertEqual((al['name'], al['itens']), ('Praia', 1))
        self.c.post('/api/albums/delete', {'id': aid})
        self.assertEqual(self.c.get('/api/albums')[1], [])
        self.assertEqual(self.c.get(f'/api/media/{a}')[1]['id'], a, 'excluir álbum não mexe nas fotos')
        # lixeira
        path = server.App.vault.file(a)
        self.c.post('/api/media/trash', {'ids': [a]})
        self.assertFalse(path.exists())
        trash = self.c.get('/api/trash')[1]
        self.assertTrue((server.App.vault.root / trash[0]['here']).exists(), 'foi para a Lixeira, não sumiu')
        self.c.post('/api/trash/restore', {'ids': [trash[0]['id']]})
        self.assertTrue(server.App.vault.file(a).exists())
        self.assertEqual(self.c.get(f'/api/media/{a}')[1]['place'], 'Casa', 'volta com tudo que tinha')

    # ---------- pasta trancada ----------
    def test_locked_folder(self):
        a = self.upload()
        st, r = self.c.post('/api/media/flag', {'ids': [a], 'flag': 'locked', 'on': 1})
        self.assertEqual(st, 403, 'sem PIN não tranca')
        self.assertEqual(self.c.post('/api/locked/pin', {'pin': '12'})[0], 400)
        self.assertEqual(self.c.post('/api/locked/pin', {'pin': '2580'})[0], 200)
        self.assertEqual(self.c.post('/api/locked/pin', {'pin': '1111', 'atual': '0000'})[0], 403, 'trocar exige o PIN atual')
        self.c.post('/api/media/flag', {'ids': [a], 'flag': 'locked', 'on': 1})
        self.assertEqual(self.c.get('/api/media')[1]['items'], [])
        for p in ('/api/media?view=locked', f'/t/{a}', f'/p/{a}', f'/f/{a}', f'/api/media/{a}'):
            self.assertEqual(self.c.get(p)[0], 403, p)
        self.assertEqual(self.c.post('/api/media/flag', {'ids': [a], 'flag': 'locked', 'on': 0})[0], 403)
        self.assertEqual(self.c.post('/api/locked/unlock', {'pin': '0000'})[0], 403)
        self.assertEqual(self.c.post('/api/locked/unlock', {'pin': '2580'})[0], 200)
        self.assertEqual([r[0] for r in self.c.get('/api/media?view=locked')[1]['items']], [a])
        self.assertEqual(self.c.get(f'/t/{a}')[0], 200)
        self.c.post('/api/locked/lock')
        self.assertEqual(self.c.get('/api/media?view=locked')[0], 403)

    # ---------- drive ----------
    def test_drive(self):
        c = self.c
        self.assertEqual(c.post('/api/drive/mkdir', {'dir': '', 'name': 'Docs'})[0], 200)
        self.assertEqual(c.post('/api/drive/mkdir', {'dir': '', 'name': 'Docs'})[0], 409)
        n1 = c.put('/api/drive/upload?dir=Docs&name=rg.pdf', b'%PDF-1')[1]['name']
        n2 = c.put('/api/drive/upload?dir=Docs&name=rg.pdf', b'%PDF-2')[1]['name']
        self.assertEqual((n1, n2), ('rg.pdf', 'rg (1).pdf'))
        c.put('/api/drive/upload?dir=&name=pagina.html', b'<script>alert(1)</script>')
        self.assertEqual(c.post('/api/drive/rename', {'path': 'Docs/rg (1).pdf', 'name': 'rg.pdf'})[0], 409, 'renomear nunca sobrescreve')
        r, _ = c.req('GET', '/drive/pagina.html', raw=True)
        self.assertEqual(r.headers.get('Content-Security-Policy'), 'sandbox', 'HTML do Drive não roda script no programa')
        r, pdf = c.req('GET', '/drive/Docs/rg.pdf', raw=True)
        self.assertEqual((pdf, r.headers.get('Content-Security-Policy')), (b'%PDF-1', None))
        c.post('/api/drive/star', {'paths': ['Docs/rg.pdf'], 'on': True})
        c.post('/api/drive/mkdir', {'dir': '', 'name': 'Arquivo morto'})
        c.post('/api/drive/move', {'paths': ['Docs/rg.pdf'], 'dest': 'Arquivo morto'})
        self.assertEqual([e['path'] for e in c.get('/api/drive/starred')[1]], ['Arquivo morto/rg.pdf'], 'a estrela acompanha')
        self.assertEqual(c.post('/api/drive/move', {'paths': ['Docs'], 'dest': 'Docs'})[0], 403)
        self.assertEqual(sorted(e['name'] for e in c.get('/api/drive/search?q=RG')[1]), ['rg (1).pdf', 'rg.pdf'])
        self.assertEqual(len(c.get('/api/drive/recent')[1]), 3)
        c.post('/api/drive/trash', {'paths': ['Docs']})
        self.assertEqual([e['name'] for e in c.get('/api/drive')[1]], ['Arquivo morto', 'pagina.html'])
        t = c.get('/api/trash')[1]
        c.post('/api/trash/restore', {'ids': [t[0]['id']]})
        self.assertEqual([e['name'] for e in c.get('/api/drive?path=Docs')[1]], ['rg (1).pdf'])

    # ---------- backup e envio pela API ----------
    def test_backup_and_send_with_conflicts(self):
        cam = self.base / 'cartao'
        jpg(cam / 'DCIM/IMG_0001.JPG', (200, 30, 30))
        jpg(cam / 'DCIM/IMG_0002.JPG', (30, 200, 30), date='2023:01:02 08:00:00')
        dev = 'dir:' + str(cam)
        self.assertEqual(self.c.post('/api/backup', {'id': dev})[0], 200)
        self.assertEqual(self.c.post('/api/backup', {'id': dev})[0], 409, 'uma cópia por vez')
        j = self.c.wait_job()
        self.assertEqual((j['state'], j['new'], j['failed']), ('concluído', 2, 0), j['errors'])
        self.c.post('/api/backup', {'id': dev})
        self.assertEqual(self.c.wait_job()['skipped'], 2, 'segundo backup só pula')
        ids = [r[0] for r in self.c.get('/api/media')[1]['items']]
        phone = self.base / 'celular'
        (phone / 'DCIM').mkdir(parents=True)
        (phone / 'DCIM/IMG_0001.JPG').write_bytes(b'antigo')
        target = 'dir:' + str(phone)
        conf = self.c.post('/api/send/check', {'id': target, 'dest': 'DCIM', 'items': [{'m': i} for i in ids]})[1]
        self.assertEqual([x['key'] for x in conf], ['DCIM/IMG_0001.JPG'])
        self.c.post('/api/send', {'id': target, 'dest': 'DCIM', 'items': [{'m': i} for i in ids], 'decisions': {'DCIM/IMG_0001.JPG': 'keep'}})
        j = self.c.wait_job()
        self.assertEqual((j['new'], j['failed']), (2, 0), j['errors'])
        self.assertEqual(sorted(p.name for p in (phone / 'DCIM').iterdir()), ['IMG_0001 (1).JPG', 'IMG_0001.JPG', 'IMG_0002.JPG'])
        self.assertEqual((phone / 'DCIM/IMG_0001.JPG').read_bytes(), b'antigo', '"manter os dois" não toca no original')

    # ---------- aparelhos ----------
    def test_combine_devices(self):
        v = server.App.vault
        v.library_for('k:A32', 'A32')
        v.library_for('k:A52s', 'A52s')
        libs = self.c.get('/api/state')[1]['libs']
        self.assertEqual([l['name'] for l in libs], ['A32', 'A52s'])
        self.assertEqual(self.c.post('/api/devices/combine', {'key': 'k:A52s', 'with': 'k:A32'})[0], 200)
        self.assertEqual([l['name'] for l in self.c.get('/api/state')[1]['libs']], ['A32 + A52s'])
        self.c.post('/api/devices/separate', {'key': 'k:A52s'})
        self.assertEqual(sorted(l['name'] for l in self.c.get('/api/state')[1]['libs']), ['A32', 'A52s'])
        self.assertEqual(self.c.get('/api/media?g=999')[0], 404, 'biblioteca inexistente')

    # ---------- IA ----------
    def test_ai_without_model(self):
        self.upload()
        models = {m['key']: m for m in self.c.get('/api/ai/models')[1]}
        self.assertFalse(models['pessoas']['instalado'])
        self.assertEqual(models['busca']['total'], 1487037116)  # soma dos 8 arquivos do modelo
        self.assertEqual(self.c.get('/api/people')[1], [])
        self.assertEqual(self.c.post('/api/ai/faces')[0], 403)
        s = self.c.get('/api/ai')[1]
        self.assertEqual(set(s), {'parecidas', 'borradas', 'capturas'})

    # ---------- acesso pela rede ----------
    def test_remote_access(self):
        self.assertEqual(self.c.post('/api/remote', {'ligado': True})[0], 400, 'sem senha não liga')
        self.assertEqual(self.c.post('/api/remote', {'senha': '123'})[0], 400)
        self.assertEqual(self.c.post('/api/remote', {'senha': 'senha-forte', 'ligado': True})[0], 200)
        self.upload()
        r = Client(server.REMOTE_PORT, https=True, ca=server.HOME / 'relicario-ca.crt')
        self.assertEqual(r.get('/api/media', token=False)[0], 401)
        for p in ('/manifest.webmanifest', '/sw.js', '/icon-192.png', '/relicario-ca.crt', '/login'):
            self.assertEqual(r.get(p, token=False)[0], 200, p)
        st, _ = r.req('POST', '/login', urlencode({'senha': 'errada'}).encode(), token=False,
                      headers={'Content-Type': 'application/x-www-form-urlencoded'})
        self.assertEqual((st, 'rs' in r.cookies), (303, False))
        r.req('POST', '/login', urlencode({'senha': 'senha-forte'}).encode(), token=False,
              headers={'Content-Type': 'application/x-www-form-urlencoded'})
        self.assertIn('rs', r.cookies)
        self.assertEqual(len(r.get('/api/media', token=False)[1]['items']), 1)
        st, body = r.get('/', token=False)
        self.assertNotIn(server.TOKEN.encode(), body, 'o token da janela local não vai para a rede')
        self.assertEqual(r.post('/api/vault', {'path': 'C:/'}, token=False)[0], 403, 'pela rede não troca a pasta')
        self.assertEqual(r.post('/api/remote', {'ligado': False}, token=False)[0], 403)
        self.c.post('/api/remote', {'senha': 'outra-senha'})
        self.assertEqual(r.get('/api/media', token=False)[0], 401, 'trocar a senha desconecta todo mundo')


if __name__ == '__main__':
    unittest.main()
