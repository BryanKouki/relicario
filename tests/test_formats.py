"""Arquivos do mundo real: HEIC do iPhone, PNG de captura, vídeo, arquivo quebrado, nomes estranhos."""
import os
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from relicario.vault import Vault, safe_name
from tests.test_core import mp4


class Formats(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.src = Path(self.t.name) / 'origem'
        self.src.mkdir()
        self.v = Vault(Path(self.t.name) / 'cofre')

    def tearDown(self):
        self.v.db.close()
        self.t.cleanup()

    def add(self, name, mtime=1700000000):
        staged = self.v.staging().with_suffix(Path(name).suffix.lower())
        staged.write_bytes((self.src / name).read_bytes())
        mid, new = self.v.ingest(staged, name, mtime, 'teste')
        self.assertTrue(new)
        self.assertFalse(staged.exists(), 'a cópia temporária foi movida para o lugar final')
        return self.v.get(mid)

    def test_heic_from_iphone(self):
        import pillow_heif  # noqa: F401  (registrado pelo vault)
        ex = Image.Exif()
        ex[0x010F], ex[0x0110], ex[0x0112] = 'Apple', 'iPhone 15', 6  # orientação: girada 90°
        ex.get_ifd(0x8769)[0x9003] = '2025:12:24 21:00:00'
        Image.new('RGB', (4032, 3024), (200, 120, 40)).save(self.src / 'IMG_4001.HEIC', exif=ex.tobytes())
        r = self.add('IMG_4001.HEIC')
        self.assertEqual((r['model'], r['w'], r['h']), ('iPhone 15', 3024, 4032), 'em pé, como foi tirada')
        self.assertTrue(r['path'].startswith('Photos/2025/2025-12/'))
        self.assertTrue(self.v.thumb(r['id']).exists())
        self.assertTrue(self.v.preview(r['id']).name.endswith('_p.webp'), 'HEIC vira WEBP para o navegador')

    def test_png_screenshot(self):
        Image.new('RGB', (1080, 2340), (240, 240, 240)).save(self.src / 'Screenshot_20261103.png')
        r = self.add('Screenshot_20261103.png', mtime=1762000000)
        self.assertEqual(r['screenshot'], 1)
        self.assertEqual(r['taken'], 1762000000, 'sem EXIF, vale a data do arquivo')
        self.assertEqual(self.v.suggestions(1)['capturas'], [r['id']])

    def test_video(self):
        mp4(self.src / 'VID_1.mp4', 1700000000)
        r = self.add('VID_1.mp4')
        self.assertEqual((r['kind'], r['duration'], r['taken']), ('video', 12.5, 1700000000))
        self.assertEqual(self.v.preview(r['id']).suffix, '.mp4', 'vídeo é servido como está')

    def test_broken_files_are_still_kept(self):
        (self.src / 'quebrada.jpg').write_bytes(b'\xff\xd8\xff\xe0 isto nao e uma foto')
        (self.src / 'vazia.mp4').write_bytes(b'')
        (self.src / 'cortado.mov').write_bytes(b'\x00\x00\x00\x20moov' + b'\x00' * 10)
        for name in ('quebrada.jpg', 'vazia.mp4', 'cortado.mov'):
            r = self.add(name)
            self.assertTrue((self.v.root / r['path']).exists(), f'{name}: guardado mesmo sem conseguir ler')
        self.assertIn('erro_leitura', self.v.get(self.v.q("SELECT id FROM media WHERE name='quebrada.jpg'")[0][0])['meta'])

    def test_weird_names(self):
        self.assertEqual(safe_name('a:b?c*.jpg'), 'a_b_c_.jpg')
        self.assertEqual(safe_name('../../x.jpg'), '_.._x.jpg')
        with self.assertRaises(ValueError):
            safe_name('..')
        Image.new('RGB', (10, 10)).save(self.src / 'Ação e emoção 😀.jpg')
        r = self.add('Ação e emoção 😀.jpg')
        self.assertTrue((self.v.root / r['path']).exists())
        self.assertEqual(r['name'], 'Ação e emoção 😀.jpg')

    def test_same_name_different_photo_never_overwrites(self):
        Image.new('RGB', (10, 10), (255, 0, 0)).save(self.src / 'IMG.jpg')
        a = self.add('IMG.jpg')
        Image.new('RGB', (10, 10), (0, 0, 255)).save(self.src / 'IMG.jpg')
        b = self.add('IMG.jpg')
        self.assertEqual((os.path.basename(a['path']), os.path.basename(b['path'])), ('IMG.jpg', 'IMG (1).jpg'))


if __name__ == '__main__':
    unittest.main()
