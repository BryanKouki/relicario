"""python -m unittest -v   (na pasta do projeto)"""
import hashlib
import os
import struct
import tempfile
import unittest
from pathlib import Path

from PIL import Image, ImageFilter

from relicario import ai, devices, jobs
from relicario.vault import Vault


def jpg(path, color, date='2024:05:12 10:30:00', blur=False, size=(640, 480)):
    im = Image.new('RGB', size, color)
    for x in range(0, size[0], 16):  # listras: dá nitidez e um dHash próprio
        im.paste((255 - color[0], 255 - color[1], color[2]), (x, 0, x + 8 + color[0] % 7, size[1]))
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(12))
    ex = Image.Exif()
    ex[0x010F], ex[0x0110] = 'Canon', 'EOS Teste'
    ex.get_ifd(0x8769)[0x9003] = date
    path.parent.mkdir(parents=True, exist_ok=True)
    im.save(path, exif=ex)


def mp4(path, created_utc):
    mvhd = struct.pack('>B3xIIII', 0, created_utc + 2082844800, 0, 1000, 12500) + bytes(80)
    box = lambda t, d: struct.pack('>I4s', 8 + len(d), t) + d
    path.write_bytes(box(b'ftyp', b'isom\0\0\0\0') + box(b'moov', box(b'mvhd', mvhd)))


def digest(folder):
    return {p: hashlib.sha1(p.read_bytes()).hexdigest() for p in Path(folder).rglob('*') if p.is_file()}


class Core(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        base = Path(self.t.name)
        self.cam, self.dest = base / 'cartao', base / 'celular'
        jpg(self.cam / 'DCIM/100CANON/IMG_0001.JPG', (200, 30, 30))
        jpg(self.cam / 'DCIM/100CANON/IMG_0002.JPG', (30, 200, 30), date='2023:01:02 08:00:00')
        (self.cam / 'DCIM/101CANON').mkdir()
        (self.cam / 'DCIM/101CANON/IMG_0001.JPG').write_bytes((self.cam / 'DCIM/100CANON/IMG_0001.JPG').read_bytes())
        jpg(self.cam / 'DCIM/100CANON/BORRADA.JPG', (30, 30, 200), blur=True)
        mp4(self.cam / 'DCIM/100CANON/MVI_0003.MP4', 1700000000)
        (self.cam / 'notas.txt').write_text('não é mídia')
        self.dest.mkdir()
        self.v = Vault(base / 'hd' / 'Relicario')

    def tearDown(self):
        self.v.db.close()
        self.t.cleanup()

    def backup(self):
        job = jobs.Job('backup', 't')
        jobs.backup(self.v, devices.folder_source(self.cam), 1, job)
        return job

    def test_backup_dedup_and_rerun(self):
        before = digest(self.cam)
        j = self.backup()
        self.assertEqual((j.new, j.failed, j.done), (4, 0, 5), j.errors)  # a cópia idêntica não entra de novo
        self.assertEqual(digest(self.cam), before, 'a origem nunca pode mudar')
        fotos = self.v.root / 'Photos'
        self.assertTrue((fotos / '2024/2024-05/IMG_0001.JPG').exists())
        self.assertTrue((fotos / '2023/2023-01/IMG_0002.JPG').exists())
        self.assertTrue((fotos / '2023/2023-11/MVI_0003.MP4').exists())  # data lida do mvhd
        vid = self.v.q("SELECT duration FROM media WHERE kind='video'")[0][0]
        self.assertEqual(vid, 12.5)
        r = self.v.get(self.v.q("SELECT id FROM media WHERE name='IMG_0001.JPG'")[0][0])
        self.assertEqual((r['make'], r['model'], r['w'], r['h']), ('Canon', 'EOS Teste', 640, 480))
        self.assertTrue(self.v.thumb(r['id']).exists())
        j2 = self.backup()
        self.assertEqual((j2.total, j2.new, j2.skipped), (0, 0, 5), 'segundo backup não relê nada')

    def test_trash_is_reversible(self):
        self.backup()
        ids = [r[0] for r in self.v.q('SELECT id FROM media')]
        self.v.trash_media(ids[:2])
        self.assertEqual(len(self.v.list_media(1)), 2)
        self.assertEqual(len(list(self.v.trash.rglob('*.*'))), 2)
        self.v.restore([t['id'] for t in self.v.list_trash(1)])
        self.assertEqual(len(self.v.list_media(1)), 4)
        self.assertTrue(all((self.v.root / self.v.get(i)['path']).exists() for i in ids))
        self.assertEqual(self.backup().new, 0, 'o que foi para a lixeira não volta sozinho')

    def test_send_conflicts(self):
        self.backup()
        mid = self.v.q("SELECT id FROM media WHERE name='IMG_0001.JPG'")[0][0]
        other = self.v.q("SELECT id FROM media WHERE name='IMG_0002.JPG'")[0][0]
        (self.dest / 'DCIM').mkdir()
        (self.dest / 'DCIM/IMG_0001.JPG').write_bytes(b'versao antiga')
        (self.dest / 'DCIM/IMG_0002.JPG').write_bytes(b'nao mexer')
        dev = devices.folder_source(self.dest)
        items = [{'m': mid}, {'m': other}]
        c = jobs.conflicts(self.v, 1, dev, 'DCIM', items)
        self.assertEqual(sorted(x['name'] for x in c), ['IMG_0001.JPG', 'IMG_0002.JPG'])
        for choice, expect in (('keep', 'IMG_0001 (1).JPG'), ('replace', 'IMG_0001.JPG')):
            j = jobs.Job('send', 't')
            jobs.send(self.v, 1, dev, 'DCIM', items, {'DCIM/IMG_0001.JPG': choice, 'DCIM/IMG_0002.JPG': 'skip'}, j)
            self.assertEqual((j.new, j.skipped, j.failed), (1, 1, 0), j.errors)
            self.assertEqual((self.dest / 'DCIM' / expect).read_bytes(), self.v.file(mid).read_bytes())
        self.assertEqual((self.dest / 'DCIM/IMG_0002.JPG').read_bytes(), b'nao mexer')
        self.assertFalse(list(self.dest.rglob('*relicario-parte')))

    def test_restore_exactly_where_it_was(self):
        """Backup, apagou do aparelho, "um ano depois" volta: mesma pasta, mesmo nome, mesmo conteúdo, mesma data."""
        before = {p.relative_to(self.cam): (p.read_bytes(), int(p.stat().st_mtime)) for p in self.cam.rglob('*')
                  if p.is_file() and p.suffix != '.txt'}
        self.backup()
        for p in list(self.cam.rglob('*')):  # o usuário apagou tudo do aparelho
            if p.is_file() and p.suffix != '.txt':
                p.unlink()
        dev = devices.folder_source(self.cam)
        items = [{'m': r[0]} for r in self.v.list_media(1)]
        self.v.edit(items[0]['m'], {'taken': 1, 'place': 'Casa'})  # edições do Relicário não mudam o arquivo
        self.assertEqual(jobs.conflicts(self.v, 1, dev, 'Restaurados', items, original=True), [])
        j = jobs.Job('send', 't')
        jobs.send(self.v, 1, dev, 'Restaurados', items, {}, j, original=True)
        self.assertEqual((j.failed, j.new), (0, 5), j.errors)
        after = {p.relative_to(self.cam): (p.read_bytes(), int(p.stat().st_mtime)) for p in self.cam.rglob('*')
                 if p.is_file() and p.suffix != '.txt'}
        self.assertEqual(after, before, 'mesmas pastas, nomes, bytes e datas; a cópia repetida volta para as duas pastas')
        self.assertFalse((self.cam / 'Restaurados').exists(), 'nada caiu na pasta reserva')
        # o que não veio deste aparelho vai para a pasta escolhida
        other = devices.folder_source(self.dest)
        j = jobs.Job('send', 't')
        jobs.send(self.v, 1, other, 'Restaurados', items[:1], {}, j, original=True)
        self.assertEqual([p.name for p in (self.dest / 'Restaurados').iterdir()], [self.v.get(items[0]['m'])['name']])

    def test_card_removed_during_backup_and_send(self):
        from unittest import mock
        real = devices.copy_hash
        calls = []

        def flaky(src, dst):  # a segunda cópia "perde o cartão" no meio
            calls.append(src)
            if len(calls) == 2:
                Path(dst).write_bytes(b'metade')
                raise OSError('O dispositivo não está pronto')
            return real(src, dst)
        with mock.patch.object(devices, 'copy_hash', flaky):
            j = self.backup()
        self.assertEqual(j.failed, 1)
        stored = [(self.v.root / self.v.get(r[0])['path']).read_bytes() for r in self.v.list_media(1)]
        self.assertNotIn(b'metade', stored, 'a cópia cortada não foi guardada')
        self.assertEqual(list(self.v.tmp.iterdir()), [], 'sem resto na pasta temporária')
        j2 = self.backup()
        self.assertEqual((j2.failed, len(self.v.list_media(1))), (0, 4), 'no backup seguinte fica tudo certo')
        # envio para o cartão: cai no meio de um arquivo novo
        mid = self.v.q("SELECT id FROM media WHERE name='IMG_0001.JPG'")[0][0]
        dev = devices.folder_source(self.dest)
        calls.clear()
        with mock.patch.object(devices, 'copy_hash', lambda s, d: (Path(d).write_bytes(b'meta'), (_ for _ in ()).throw(OSError('cartão removido')))[1]):
            j = jobs.Job('send', 't')
            jobs.send(self.v, 1, dev, 'DCIM', [{'m': mid}], {}, j)
        self.assertEqual(j.failed, 1)
        self.assertEqual(list((self.dest / 'DCIM').iterdir()), [], 'nenhum arquivo cortado com o nome final no cartão')

    def test_drive_never_overwrites(self):
        import io
        a = self.v.upload_drive(1, io.BytesIO(b'um'), 2, '', 'doc.txt')
        b = self.v.upload_drive(1, io.BytesIO(b'dois'), 4, '', 'doc.txt')
        self.assertEqual((a, b), ('doc.txt', 'doc (1).txt'))
        self.assertEqual((self.v.drive_dir(1) / 'doc.txt').read_bytes(), b'um')
        with self.assertRaises(FileExistsError):
            self.v.rename(1, 'doc (1).txt', 'doc.txt')
        with self.assertRaises(PermissionError):
            self.v.drive_path(1, '../Fotos')

    def test_ai(self):
        self.backup()
        s = self.v.suggestions(1)
        blurry = self.v.q("SELECT id FROM media WHERE name='BORRADA.JPG'")[0][0]
        self.assertEqual(s['borradas'], [blurry])
        # duas versões da mesma cena, segundos depois: grupo de parecidas
        jpg(self.cam / 'DCIM/100CANON/IMG_0001b.JPG', (205, 30, 30), date='2024:05:12 10:30:05')
        self.backup()
        self.assertEqual(len(self.v.suggestions(1)['parecidas']), 1)

    def test_devices_are_separate_then_combined(self):
        import io
        cam2 = Path(self.t.name) / 'cartao2'
        jpg(cam2 / 'DCIM/IMG_9000.JPG', (90, 90, 160), date='2025:01:01 09:00:00')
        (cam2 / 'DCIM/IMG_0001.JPG').write_bytes((self.cam / 'DCIM/100CANON/IMG_0001.JPG').read_bytes())  # repetida
        a = self.v.library_for('A37', 'A37')
        b = self.v.library_for('A52s', 'A52s')
        self.assertEqual((a, b != a), (1, True), 'o primeiro aparelho usa a raiz; o segundo ganha uma pasta')
        for lib, src, key in ((a, self.cam, 'A37'), (b, cam2, 'A52s')):
            job = jobs.Job('backup', 't')
            d = devices.folder_source(src)
            d.key = key
            jobs.backup(self.v, d, lib, job)
        self.assertEqual((len(self.v.list_media(a)), len(self.v.list_media(b))), (4, 2))
        self.assertTrue(self.v.get(self.v.list_media(b)[0][0])['path'].startswith('A52s/Photos/'))
        self.v.upload_drive(a, io.BytesIO(b'velho'), 5, '', 'rg.pdf')
        os.utime(self.v.drive_path(a, 'rg.pdf'), (1000, 1000))
        self.v.upload_drive(b, io.BytesIO(b'novo'), 4, '', 'rg.pdf')
        album = self.v.album_create(b, 'Viagem', [self.v.list_media(b)[0][0]])
        keep = self.v.combine('A52s', 'A37')
        self.assertEqual(keep, 1)
        libs = self.v.libraries()
        self.assertEqual([l['name'] for l in libs], ['A37 + A52s'])
        self.assertEqual(len(self.v.list_media(1)), 5, '4 + 2 menos a repetida')
        self.assertEqual(self.v.drive_path(1, 'rg.pdf').read_bytes(), b'novo')
        why = sorted(t['why'] for t in self.v.list_trash(1))
        self.assertEqual(why, ['repetida ao combinar', 'versão anterior'])
        self.assertTrue(all((self.v.root / t['here']).exists() for t in self.v.list_trash(1)), 'nada foi apagado')
        self.assertEqual(self.v.albums(1)[0]['id'], album)
        self.assertTrue(all((self.v.root / self.v.get(r[0])['path']).exists() for r in self.v.list_media(1)))
        self.assertFalse((self.v.root / 'A52s').exists(), 'a pasta vazia do A52s some')
        self.assertNotEqual(self.v.separate('A52s'), 1)
        self.assertEqual(len(self.v.list_media(1)), 5, 'separar não leva o que já foi guardado')

    def test_two_phones_keep_newest(self):
        g = self.v.library_for('A52s', 'A52s')

        def phone_file(data, mtime, dev):
            f = self.v.tmp / f'{dev}-{mtime}'
            f.write_bytes(data)
            return self.v.put_phone_file(g, 'Phone/Documents/rg.pdf', f, mtime, dev=dev,
                                         item={'p': 'x/Documents/rg.pdf', 's': len(data), 'm': mtime})
        self.assertEqual(phone_file(b'v1', 1000, 'A37'), 'novo')
        self.assertEqual(phone_file(b'v2', 2000, 'A52s'), 'atualizado')
        self.assertEqual(phone_file(b'v1', 1000, 'A37-de-novo'), 'antigo')
        self.assertEqual(phone_file(b'v2', 2000, 'outro'), 'igual')
        self.assertEqual(self.v.drive_path(g, 'Phone/Documents/rg.pdf').read_bytes(), b'v2')
        old = self.v.list_trash(g)
        self.assertEqual((len(old), old[0]['why']), (1, 'versão anterior'))
        self.assertEqual((self.v.root / old[0]['here']).read_bytes(), b'v1', 'a versão antiga continua guardada')

    def test_collections(self):
        self.backup()
        ids = [r[0] for r in self.v.list_media(1)]
        a = self.v.album_create(1, 'Viagem', ids[:2])
        self.assertEqual(self.v.albums(1)[0]['itens'], 2)
        self.assertEqual(len(self.v.list_media(1, view='album', album=a)), 2)
        self.v.set_flag([ids[0]], 'archived', 1)
        self.v.set_flag([ids[1]], 'locked', 1)
        self.assertEqual(len(self.v.list_media(1)), 2)
        self.assertEqual([r[0] for r in self.v.list_media(1, view='archive')], [ids[0]])
        self.assertEqual([r[0] for r in self.v.list_media(1, view='locked')], [ids[1]])
        self.assertEqual(self.v.albums(1)[0]['itens'], 1, 'trancada some até dos álbuns')
        self.v.edit(ids[2], {'place': 'Casa', 'lat': -22.9, 'lon': -46.9, 'hash': 'x'})
        r = self.v.get(ids[2])
        self.assertEqual((r['place'], r['lat']), ('Casa', -22.9))
        self.assertNotEqual(r['hash'], 'x', 'só data, local e descrição são editáveis')
        self.assertEqual([x[0] for x in self.v.list_media(1, q='casa')], [ids[2]])
        self.v.album_delete(a)
        self.assertEqual(len(self.v.list_media(1, view='archive')), 1, 'excluir álbum não mexe nas fotos')

    def test_drive_move_and_star(self):
        import io
        self.v.mkdir(1, '', 'Docs')
        self.v.upload_drive(1, io.BytesIO(b'x'), 1, '', 'a.txt')
        self.v.star(1, ['a.txt'], True)
        self.v.move(1, ['a.txt'], 'Docs')
        self.assertEqual([e['path'] for e in self.v.starred(1)], ['Docs/a.txt'])
        self.assertEqual([e['path'] for e in self.v.search_drive(1, 'A.TX')], ['Docs/a.txt'])
        with self.assertRaises(PermissionError):
            self.v.move(1, ['Docs'], 'Docs')


class Migration(unittest.TestCase):
    def test_v1_vault_opens(self):
        import sqlite3
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / 'cofre'
            (root / '.relicario').mkdir(parents=True)
            db = sqlite3.connect(root / '.relicario/relicario.db')
            db.executescript(
                "CREATE TABLE media(id INTEGER PRIMARY KEY, hash TEXT UNIQUE NOT NULL, path TEXT NOT NULL,"
                " name TEXT, size INTEGER, kind TEXT, taken INTEGER, w INTEGER, h INTEGER, duration REAL,"
                " make TEXT, model TEXT, lat REAL, lon REAL, dhash INTEGER, blur REAL, screenshot INTEGER DEFAULT 0,"
                " source TEXT, added INTEGER, fav INTEGER DEFAULT 0, trashed INTEGER DEFAULT 0, meta TEXT);"
                "CREATE TABLE trash(id INTEGER PRIMARY KEY, orig TEXT NOT NULL, here TEXT NOT NULL, media INTEGER, at INTEGER);"
                "INSERT INTO media(hash, path, name, kind, taken) VALUES('abc', 'Fotos/2024/2024-01/a.jpg', 'a.jpg', 'photo', 1);"
                "INSERT INTO media(hash, path, name, kind, taken, trashed) VALUES('def', 'Lixeira/Fotos/2024/2024-01/b.jpg', 'b.jpg', 'photo', 2, 1);"
                "INSERT INTO trash(orig, here, media, at) VALUES('Fotos/2024/2024-01/b.jpg', 'Lixeira/Fotos/2024/2024-01/b.jpg', 2, 1);")
            db.commit()
            db.close()
            # o layout antigo, com nomes em português
            for rel, data in (('Fotos/2024/2024-01/a.jpg', b'a'), ('Lixeira/Fotos/2024/2024-01/b.jpg', b'b'),
                              ('Drive/Celular/Documents/rg.pdf', b'rg'), ('Drive/Apresentações/festa.webm', b'video')):
                (root / rel).parent.mkdir(parents=True, exist_ok=True)
                (root / rel).write_bytes(data)
            v = Vault(root)
            v.mkdir(1, '', 'Celular')  # depois da troca, uma pasta do usuário com o nome antigo
            v.star(1, ['Celular'], True)
            v.db.close()
            v = Vault(root)  # reabrir não mexe nela nem na estrela dela
            self.assertEqual([e['path'] for e in v.starred(1)], ['Celular'])
            self.assertEqual(v.list_media(1)[0][0], 1)
            self.assertEqual(v.get(1)['path'], 'Photos/2024/2024-01/a.jpg')
            self.assertEqual(v.file(1).read_bytes(), b'a', 'a foto foi junto, sem cópia')
            self.assertFalse((root / 'Fotos').exists())
            self.assertFalse((root / 'Lixeira').exists())
            self.assertEqual(v.drive_path(1, 'Phone/Documents/rg.pdf').read_bytes(), b'rg')
            self.assertEqual(v.drive_path(1, 'Slideshows/festa.webm').read_bytes(), b'video')
            t = v.list_trash(1, 'fotos')
            self.assertEqual((t[0]['orig'], t[0]['here']), ('Photos/2024/2024-01/b.jpg', 'Trash/Photos/2024/2024-01/b.jpg'))
            v.restore([t[0]['id']])
            self.assertEqual((root / 'Photos/2024/2024-01/b.jpg').read_bytes(), b'b', 'a foto da Lixeira volta para Photos')
            self.assertEqual(v.libraries()[0]['name'], 'Principal')
            v.db.close()

    def test_old_star_is_renamed(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t) / 'cofre'
            v = Vault(root)
            (root / 'Drive/Phone').mkdir(parents=True, exist_ok=True)
            (root / 'Drive/Phone').rename(root / 'Drive/Celular')  # um HD de antes, já com a pasta antiga
            (root / 'Drive/Celular/a.txt').write_text('x')
            v.db.execute("INSERT INTO stars VALUES(1, 'Celular/a.txt')")
            v.db.close()
            v = Vault(root)
            self.assertEqual([e['path'] for e in v.starred(1)], ['Phone/a.txt'], 'a estrela acompanha a pasta renomeada')
            v.db.close()


class Names(unittest.TestCase):
    def test_free_name(self):
        from relicario.vault import free_name
        self.assertEqual(free_name('a.jpg', {'a.jpg', 'a (1).jpg'}), 'a (2).jpg')

    def test_similar_window(self):
        rows = [(1, 0, 0b1010, 10), (2, 5, 0b1011, 50), (3, 10_000, 0b1010, 10)]
        self.assertEqual(ai.similar_groups(rows), [[2, 1]])


if __name__ == '__main__':
    unittest.main()
