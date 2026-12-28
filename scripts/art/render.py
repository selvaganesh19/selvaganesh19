"""Render the 3D scenes in scene.html with headless Chrome into animated WebP files in assets/.

Setup:  cd scripts/art && npm install && pip install pillow
Usage:  python scripts/art/render.py [hero] [phone] [skills] [prs]     (no names: all four)
Chrome is looked up in the usual Windows folder; set CHROME to use another one.
"""
import http.server, os, shutil, subprocess, sys, threading
from functools import partial
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ASSETS, OUT = HERE.parent.parent / 'assets', HERE / 'out'
CHROME = os.environ.get('CHROME', r'C:\Program Files\Google\Chrome\Application\chrome.exe')
FRAME_MS = {'hero': 110, 'phone': 110, 'skills': 90, 'prs': 90}


class Handler(http.server.SimpleHTTPRequestHandler):
    """Serves the scene and receives its frames, then a final /done message."""
    done, message = threading.Event(), ''

    def log_message(self, *args):
        pass

    def do_POST(self):
        body = self.rfile.read(int(self.headers['Content-Length']))
        if self.path == '/done':
            Handler.message = body.decode()
            Handler.done.set()
        else:
            (OUT / Path(self.path).name).write_bytes(body)  # before replying, or the last frame can be lost
        self.send_response(200)
        self.send_header('Content-Length', '0')
        self.end_headers()


def render(scene, port):
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir()
    Handler.done.clear()
    chrome = subprocess.Popen([CHROME, '--headless=new', f'--user-data-dir={HERE / "prof"}', '--no-first-run', '--remote-debugging-port=0',
                               f'http://127.0.0.1:{port}/scene.html?s={scene}'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    finished = Handler.done.wait(150)
    chrome.terminate()
    chrome.wait()
    if not finished or Handler.message != 'ok':
        raise SystemExit(f'{scene}: {Handler.message if finished else "Chrome did not finish"}')
    frames = [Image.open(p).convert('RGBA') for p in sorted(OUT.glob('*.png'))]
    name = 'hero-phone' if scene == 'phone' else scene
    frames[0].save(ASSETS / f'{name}.webp', save_all=True, append_images=frames[1:], duration=FRAME_MS[scene], loop=0, quality=72, method=4, allow_mixed=True)
    frames[0].save(ASSETS / f'{name}-still.webp', quality=85, method=6)  # for visitors who turn off motion
    print(name, len(frames), 'frames', (ASSETS / f'{name}.webp').stat().st_size // 1024, 'KB')


if __name__ == '__main__':
    scenes = sys.argv[1:] or list(FRAME_MS)
    if unknown := set(scenes) - set(FRAME_MS):
        raise SystemExit(f'Unknown scene {unknown}; pick from {list(FRAME_MS)}')
    if not (HERE / 'node_modules/three').exists():
        raise SystemExit('Run "npm install" in scripts/art first')
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), partial(Handler, directory=HERE))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    for scene in scenes:
        render(scene, server.server_port)
