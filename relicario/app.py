"""Abre o Relicário: servidor local + janela própria (WebView2). `--sem-janela` só liga o servidor."""
import sys
import threading
import webbrowser
from pathlib import Path

from . import server


class Api:
    """Exposto ao JavaScript da janela (window.pywebview.api)."""

    def pick_folder(self):
        import webview
        r = webview.windows[0].create_file_dialog(webview.FileDialog.FOLDER)
        return r[0] if r else None


def main():
    cfg = server.load_config()
    if cfg.get('cofre') and Path(cfg['cofre']).exists():
        server.open_vault(cfg['cofre'])
    if cfg.get('remoto') and cfg.get('senha'):
        try:
            server.start_remote()
        except OSError:  # porta ocupada: o programa abre do mesmo jeito
            pass
    srv = server.serve_local()
    url = f'http://127.0.0.1:{srv.server_address[1]}/'
    if '--sem-janela' in sys.argv:
        if sys.stdout:  # o .exe sem console não tem stdout
            print(url, flush=True)
        threading.Event().wait()
    try:
        import webview
        webview.settings['ALLOW_DOWNLOADS'] = True
        webview.create_window('Relicário', url, width=1360, height=880, min_size=(900, 600), js_api=Api(),
                              background_color='#101114')
        webview.start()
    except Exception:  # sem WebView2: usa o navegador
        webbrowser.open(url)
        threading.Event().wait()
