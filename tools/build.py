"""Gera o programa para Windows (pasta com Relicario.exe) e o .zip da release.

    python -m pip install -r requirements.txt pyinstaller
    python tools/build.py
"""
import hashlib
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from relicario import __version__  # noqa: E402

OUT = ROOT / 'release'
APP = OUT / 'dist' / 'Relicario'
ZIP = OUT / f'Relicario-{__version__}-windows-x64.zip'


def main():
    subprocess.run([
        sys.executable, '-m', 'PyInstaller', '--noconfirm', '--clean', '--windowed', '--name', 'Relicario',
        '--icon', str(ROOT / 'tools' / 'relicario.ico'),
        '--distpath', str(OUT / 'dist'), '--workpath', str(OUT / 'build'), '--specpath', str(OUT / 'build'),
        '--add-data', f'{ROOT / "relicario" / "web"};relicario/web',
        '--add-data', f'{ROOT / "relicario" / "mtp.ps1"};relicario',
        '--hidden-import', 'pillow_heif', '--hidden-import', 'onnxruntime',
        '--exclude-module', 'tkinter', '--exclude-module', 'matplotlib', '--exclude-module', 'pytest',
        str(ROOT / 'Relicario.pyw'),
    ], check=True, cwd=ROOT)
    for f in ('README.md', 'LICENSE', 'CHANGELOG.md'):
        shutil.copy(ROOT / f, APP / f)
    ZIP.unlink(missing_ok=True)
    with zipfile.ZipFile(ZIP, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in sorted(APP.rglob('*')):
            z.write(p, Path('Relicario') / p.relative_to(APP))
    sha = hashlib.sha256(ZIP.read_bytes()).hexdigest()
    (OUT / f'{ZIP.name}.sha256').write_text(f'{sha}  {ZIP.name}\n')
    print(f'{ZIP}  {ZIP.stat().st_size / 1e6:.1f} MB  sha256 {sha}')


if __name__ == '__main__':
    main()
