"""Single-machine Baba Sultan G7 test server. Runtime data stays outside served files."""
import argparse
import json
import sqlite3
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from engineering.g7.local_core import Core, Problem, restore_backup


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=('test', 'clean'), default='test')
    parser.add_argument('--no-browser', action='store_true')
    parser.add_argument('--port', type=int, help='override the local loopback port for isolated tests')
    parser.add_argument('--restore-backup', type=Path, help='restore a PRIVATE backup into an empty runtime directory before startup')
    parser.add_argument('--data-dir', type=Path, default=Path(__file__).resolve().parent / 'runtime')
    args = parser.parse_args()
    root = Path(__file__).resolve().parent / args.mode
    runtime = args.data_dir.resolve() / args.mode
    if args.restore_backup:
        restore_backup(args.restore_backup, runtime / 'g7.sqlite', args.mode)
    core = Core(runtime / 'g7.sqlite', args.mode)
    port = args.port or {'test': 8766, 'clean': 8767}[args.mode]
    if not 1024 <= port <= 65535:
        parser.error('--port must be between 1024 and 65535')
    origin = f'http://127.0.0.1:{port}'
    pages = {'/', '/BabaSultan_Home.html', '/POS.html', '/Kitchen_Mode.html', '/TimeClock.html', '/SyncCenter.html'}

    class Handler(BaseHTTPRequestHandler):
        def _guard(self):
            if self.headers.get('Host') != f'127.0.0.1:{port}':
                raise Problem(403, 'Invalid host')
            if self.command == 'POST':
                if self.headers.get('Origin') != origin or self.headers.get('X-BS-Request') != '1':
                    raise Problem(403, 'Origin/request guard')
                if self.headers.get('Sec-Fetch-Site', 'same-origin') not in ('same-origin', 'none'):
                    raise Problem(403, 'Cross-site request')

        def _send(self, status, content, mime='application/json; charset=utf-8', cookie=None):
            self.send_response(status)
            self.send_header('Content-Type', mime)
            self.send_header('Content-Length', str(len(content)))
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Content-Security-Policy', "default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; img-src data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
            if cookie:
                self.send_header('Set-Cookie', cookie)
            self.end_headers()
            self.wfile.write(content)

        def _run(self):
            try:
                self._guard()
                path = urlsplit(self.path).path
                if self.command == 'GET' and path in pages:
                    name = 'BabaSultan_Home.html' if path == '/' else path[1:]
                    self._send(200, (root / name).read_bytes(), 'text/html; charset=utf-8')
                    return
                if not path.startswith('/api/'):
                    raise Problem(404, 'Not found')
                payload = None
                if self.command == 'POST':
                    length = int(self.headers.get('Content-Length', '-1'))
                    if length < 0 or length > 12_000_000:
                        raise Problem(413, 'Request too large')
                    body = self.rfile.read(length)
                    if path == '/api/catalog/import':
                        payload = body
                    else:
                        try:
                            payload = json.loads(body)
                        except (ValueError, UnicodeError):
                            raise Problem(400, 'Invalid JSON')
                result, token = core.handle(self.command, path, payload, self.headers.get('Cookie', ''))
                if self.command == 'POST' and path not in ('/api/orders/history', '/api/login', '/api/logout'):
                    try:
                        core.auto_backup()
                    except (OSError, sqlite3.Error):
                        self.log_error('Private daily backup failed')
                        if isinstance(result, dict):
                            result['backup_warning'] = 'Private daily backup failed; create and verify a manual backup'
                if isinstance(result, bytes):
                    self._send(200, result, 'application/zip')
                else:
                    cookie = (f'bs_session={token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=28800' if token else None)
                    if path == '/api/logout':
                        cookie = 'bs_session=; HttpOnly; SameSite=Strict; Path=/; Max-Age=0'
                    self._send(200, json.dumps(result, ensure_ascii=False).encode(), cookie=cookie)
            except Problem as error:
                self._send(error.status, json.dumps({'error': error.message}, ensure_ascii=False).encode())
            except (FileNotFoundError, PermissionError):
                self._send(404, b'{"error":"Not found"}')
            except Exception:
                self.log_error('Unexpected server error on %s', self.path)
                self._send(500, b'{"error":"Server error; no success recorded"}')

        def do_GET(self):
            self._run()

        def do_POST(self):
            self._run()

    server = ThreadingHTTPServer(('127.0.0.1', port), Handler)
    url = origin + '/BabaSultan_Home.html'
    print(f'TEST ONLY — {args.mode} — {url}', flush=True)
    if not args.no_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
