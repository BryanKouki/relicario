import tempfile
import time
import unittest
from pathlib import Path

from relicario import jobs
from relicario.vault import Vault


class FakePhone:
    """Celular de mentira: só uma pasta final 'Interno/DCIM/Camera' e uma foto."""
    kind, key, name = 'mtp', 'mtp:teste', 'Teste'

    def __init__(self, src, fail=False):
        self.src, self.fail, self.calls = src, fail, []

    def scan(self, cancel, skip=None, since=0, leaves=()):
        self.calls.append((since, tuple(leaves)))
        yield {'p': 'Interno/DCIM/Camera/a.txt', 's': 2, 'm': 100, 'k': 'f'}
        yield {'d': 'Interno/DCIM/Camera', 'leaf': 1}
        yield {'d': 'Interno/DCIM', 'leaf': 0}

    def pull(self, items, tmp, cancel):
        for it in items:
            if self.fail:
                yield it, None, None, 'cabo solto'
                continue
            dst = tmp / f'{time.time_ns()}.txt'
            dst.write_bytes(self.src)
            yield it, dst, None, None


class Incremental(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory()
        self.v = Vault(Path(self.t.name) / 'cofre')
        self.v.library_for('mtp:teste', 'Teste')

    def tearDown(self):
        self.v.db.close()
        self.t.cleanup()

    def run_backup(self, phone, full=False):
        job = jobs.Job('backup', 't')
        jobs.backup(self.v, phone, 1, job, full=full)
        return job

    def test_second_read_uses_cutoff_and_leaves(self):
        p = FakePhone(b'oi')
        self.assertEqual(self.run_backup(p).mode, 'completa')
        info = self.v.scan_info('mtp:teste')
        self.assertEqual(info['leaves'], ['Interno/DCIM/Camera'])
        self.assertEqual(self.run_backup(p).mode, 'novidades')
        since, leaves = p.calls[-1]
        self.assertAlmostEqual(since, info['scan_at'] - jobs.MARGIN, delta=1)
        self.assertEqual(leaves, ('Interno/DCIM/Camera',))
        self.assertEqual(self.run_backup(p, full=True).mode, 'completa')
        self.assertEqual(p.calls[-1], (0, ()))

    def test_failed_backup_does_not_advance(self):
        self.run_backup(FakePhone(b'oi'))
        before = self.v.scan_info('mtp:teste')['scan_at']
        self.v.db.execute("UPDATE devices SET scan_at=scan_at-5000 WHERE key='mtp:teste'")
        self.v.db.execute("DELETE FROM seen")
        job = self.run_backup(FakePhone(b'oi', fail=True))
        self.assertEqual(job.failed, 1)
        self.assertEqual(self.v.scan_info('mtp:teste')['scan_at'], before - 5000, 'com erro, o corte não anda')

    def test_disconnect_mid_copy_is_not_kept(self):
        class CutPhone(FakePhone):  # o celular "cai" no meio: o arquivo chega com metade do tamanho
            def scan(self, cancel, skip=None, since=0, leaves=()):
                yield {'p': 'Interno/DCIM/Camera/IMG.jpg', 's': 1000, 'm': 100, 'k': 'm'}
                yield {'d': 'Interno/DCIM/Camera', 'leaf': 1}

            def pull(self, items, tmp, cancel):
                for it in items:
                    dst = tmp / 'IMG.jpg'
                    dst.write_bytes(b'x' * 500)
                    yield it, dst, None, None
        job = self.run_backup(CutPhone(b''))
        self.assertEqual(job.failed, 1)
        self.assertIn('incompleta', job.errors[0])
        self.assertEqual(self.v.list_media(1), [], 'a foto cortada não foi guardada')
        self.assertEqual(self.v.seen_set('1|mtp:teste'), set(), 'nem marcada como copiada: tenta de novo')
        self.assertIsNone(self.v.scan_info('mtp:teste')['scan_at'], 'e a próxima leitura não pula nada')
        self.assertEqual(list(self.v.tmp.iterdir()), [], 'sem resto na pasta temporária')

    def test_old_usb_port_key_is_migrated(self):
        old = 'mtp:::{20D04FE0}\\\\?\\usb#vid_1234&pid_5678#7&1a2b3c4d&0&0000#{6ac2}'
        g = self.v.library_for(old, 'Celular Teste')
        self.v.db.execute('INSERT INTO seen VALUES(?,?,?,?,?)', (f'{g}|{old}', 'DCIM/a.jpg', 1, 1, 'h'))
        self.v.save_scan(old, 1000, True, ['DCIM/Camera'])
        new = 'mtp:usb:1234:5678:abc123xyz'
        self.assertEqual(self.v.library_for(new, 'Celular Teste'), g, 'mesma biblioteca, sem duplicar')
        self.assertEqual(self.v.seen_set(f'{g}|{new}'), {('DCIM/a.jpg', 1, 1)})
        self.assertEqual(self.v.scan_info(new)['leaves'], ['DCIM/Camera'])
        self.assertEqual(self.v.scan_info(new)['scan_at'], 1000)

    def test_full_read_every_30_days(self):
        p = FakePhone(b'oi')
        self.run_backup(p)
        self.v.db.execute("UPDATE devices SET full_at=full_at-? WHERE key='mtp:teste'", (jobs.FULL_EVERY + 10,))
        self.assertEqual(self.run_backup(p).mode, 'completa')


if __name__ == '__main__':
    unittest.main()
