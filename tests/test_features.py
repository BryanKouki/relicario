"""Verificação das funções no estilo Google Fotos e Google Drive que ainda não tinham teste próprio.
O mapa completo (o que existe e o que falta) está em FEATURES.md."""
import time
import unittest

import numpy as np

from relicario import server
from tests.test_api import ServerCase, jpeg_bytes
from tests.test_core import mp4


class Features(ServerCase):
    def face(self, mid, vec, box=(0.3, 0.2, 0.6, 0.6)):
        e = np.asarray(vec, np.float32)
        return server.App.vault.add_face(mid, 1, self.person_for(e), box, 0.9, e / np.linalg.norm(e))

    def person_for(self, e):  # o mesmo critério da IA: rosto parecido (cosseno >= 0,5) é a mesma pessoa
        m, people = server.App.vault.face_matrix(1)
        if len(m):
            sims = m @ (e / np.linalg.norm(e))
            if sims.max() >= 0.5:
                return people[int(sims.argmax())]
        return None

    # ---------- Google Fotos ----------
    def test_people(self):
        ids = [self.upload(jpeg_bytes((40 * i, 90, 200 - 30 * i)), f'p{i}.jpg') for i in range(5)]
        ana, beto = [1, 0, 0, 0], [0, 1, 0, 0]
        for i in ids[:3]:
            self.face(i, ana)
        for i in ids[3:]:
            self.face(i, beto)
        people = self.c.get('/api/people')[1]
        self.assertEqual([p['itens'] for p in people], [3], 'só aparece quem está em 3 fotos ou mais')
        pa = people[0]['id']
        self.assertEqual(self.c.get(f'/face/{people[0]["cover"]}')[0], 200, 'recorte do rosto')
        self.c.post('/api/people/rename', {'id': pa, 'name': 'Ana'})
        self.assertEqual(sorted(r[0] for r in self.c.get('/api/media?q=ana')[1]['items']), sorted(ids[:3]), 'busca pelo nome')
        self.assertEqual(sorted(r[0] for r in self.c.get(f'/api/media?view=search&person={pa}')[1]['items']), sorted(ids[:3]))
        self.assertEqual([p['name'] for p in self.c.get(f'/api/media/{ids[0]}')[1]['people']], ['Ana'], 'pessoas nos detalhes')
        pb = server.App.vault.media_people(ids[3])[0]['id']
        self.c.post('/api/people/merge', {'id': pb, 'into': pa})
        self.assertEqual(self.c.get('/api/people')[1][0]['itens'], 5, '"é a mesma pessoa" junta as fotos')
        self.c.post('/api/locked/pin', {'pin': '2580'})
        self.c.post('/api/media/flag', {'ids': ids[:3], 'flag': 'locked', 'on': 1})
        p = self.c.get('/api/people')[1][0]
        self.assertEqual(p['itens'], 2, 'foto trancada não conta em Pessoas (quem tem nome continua aparecendo)')
        self.assertEqual(self.c.get(f'/face/{people[0]["cover"]}')[0], 403, 'o rosto de uma foto trancada não abre')
        self.assertEqual(self.c.get(f'/face/{p["cover"]}')[0], 200, 'a capa passa a ser um rosto visível')
        self.c.post('/api/locked/unlock', {'pin': '2580'})
        self.c.post('/api/media/flag', {'ids': ids[:3], 'flag': 'locked', 'on': 0})
        self.c.post('/api/people/hide', {'id': pa, 'on': True})
        self.assertEqual(self.c.get('/api/people')[1], [], 'ocultar')

    def test_collections(self):
        old = self.upload(jpeg_bytes((10, 10, 10), date='2020:01:01 10:00:00'), 'antiga.jpg')
        time.sleep(1.1)
        shot = self.upload(jpeg_bytes((240, 240, 240)), 'Screenshot_20240101.png')
        rec = self.upload(jpeg_bytes((90, 20, 20)), 'Screen_Recording_20240101.jpg')
        mp4(self.base / 'VID.mp4', 1700000000)
        vid = self.upload((self.base / 'VID.mp4').read_bytes(), 'VID.mp4')
        view = lambda v: [r[0] for r in self.c.get(f'/api/media?view={v}')[1]['items']]
        self.assertEqual(view('videos'), [vid])
        self.assertEqual(sorted(view('shots')), sorted([shot, rec]), 'capturas e gravações de tela')
        self.assertEqual(view('recent')[-1], old, 'Mais recentes: pela data em que chegou, não pela data da foto')
        self.assertEqual(view('all')[-1], old, 'Fotos: pela data em que foi tirada')
        self.assertEqual(len(self.c.get('/api/media?limit=2')[1]['items']), 2, 'o início pede só algumas miniaturas')
        self.c.post('/api/media/edit', {'id': old, 'fields': {'lat': -23.5, 'lon': -46.6}})
        self.c.post('/api/locked/pin', {'pin': '2580'})
        self.c.post('/api/media/flag', {'ids': [old], 'flag': 'locked', 'on': 1})
        self.assertEqual(self.c.get('/api/map')[1], [], 'foto trancada some do mapa')

    def test_trash_split_between_apps(self):
        a = self.upload()
        self.c.put('/api/drive/upload?dir=&name=contrato.pdf', b'%PDF')
        self.c.post('/api/media/trash', {'ids': [a]})
        self.c.post('/api/drive/trash', {'paths': ['contrato.pdf']})
        fotos, drive = self.c.get('/api/trash?kind=fotos')[1], self.c.get('/api/trash?kind=drive')[1]
        self.assertEqual(([t['media'] for t in fotos], [t['name'] for t in drive]), ([a], ['contrato.pdf']))
        self.assertEqual(len(self.c.get('/api/trash')[1]), 2)

    # ---------- Google Drive ----------
    def test_drive_basics(self):
        c = self.c
        c.post('/api/drive/mkdir', {'dir': '', 'name': 'Trabalho'})
        c.put('/api/drive/upload?dir=Trabalho&name=relatorio.txt', 'conteúdo com acento'.encode())
        r, body = c.req('GET', '/drive/Trabalho/relatorio.txt', raw=True)
        self.assertEqual(body.decode(), 'conteúdo com acento', 'prévia e download devolvem o arquivo igual')
        r, _ = c.req('GET', '/drive/Trabalho/relatorio.txt?baixar=1', raw=True)
        self.assertIn('attachment', r.headers['Content-Disposition'])
        c.post('/api/drive/rename', {'path': 'Trabalho', 'name': 'Trabalho 2026'})
        self.assertEqual([e['path'] for e in c.get('/api/drive/search?q=relat')[1]], ['Trabalho 2026/relatorio.txt'], 'renomear pasta leva o conteúdo')
        c.post('/api/drive/star', {'paths': ['Trabalho 2026'], 'on': True})
        self.assertEqual([e['name'] for e in c.get('/api/drive/starred')[1]], ['Trabalho 2026'], 'estrela em pasta')
        c.post('/api/drive/star', {'paths': ['Trabalho 2026'], 'on': False})
        self.assertEqual(c.get('/api/drive/starred')[1], [])
        self.assertEqual([e['name'] for e in c.get('/api/drive/recent')[1]], ['relatorio.txt'], 'recentes lista arquivos, não pastas')


if __name__ == '__main__':
    unittest.main()
