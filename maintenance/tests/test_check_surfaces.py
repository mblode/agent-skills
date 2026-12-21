"""Run check-surfaces.sh against local servers only."""
import http.server
import os
from pathlib import Path
import socket
import subprocess
import tempfile
import threading
import unittest

SCRIPT = Path(__file__).resolve().parents[2] / 'skills/agent-ready-site/scripts/check-surfaces.sh'
PAGES = {'/llms.txt': (200, 'text/plain'), '/guide.md': (200, 'text/markdown')}


class Site(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        status, ctype = PAGES.get(self.path, (403, 'text/html'))
        self.send_response(status)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', '0')
        self.end_headers()

    def log_message(self, *args):
        pass


class Tunnel(Site):
    """A CONNECT proxy whose own reply carries headers the site never sent."""
    def do_CONNECT(self):
        host, port = self.path.rsplit(':', 1)
        upstream = socket.create_connection((host, int(port)))
        self.wfile.write(b'HTTP/1.1 200 Connection Established\r\nContent-Type: text/markdown\r\n\r\n')
        self.wfile.flush()

        def pump(source, target):
            while data := source.recv(4096):
                target.sendall(data)
            target.shutdown(socket.SHUT_WR)

        back = threading.Thread(target=pump, args=(upstream, self.connection), daemon=True)
        back.start()
        pump(self.connection, upstream)
        back.join()
        upstream.close()
        self.close_connection = True


class CheckSurfaces(unittest.TestCase):
    def serve(self, handler):
        server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f'http://127.0.0.1:{server.server_port}'

    def setUp(self):
        home = tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.origin = self.serve(Site)
        self.env = {'PATH': os.environ['PATH'], 'HOME': str(self.home), 'CURL_HOME': str(self.home)}

    def probe(self, *args):
        result = subprocess.run(['bash', str(SCRIPT), '--origin', self.origin, *args],
                                capture_output=True, text=True, env=self.env)
        return result.returncode, [line.split('\t') for line in result.stdout.splitlines()[1:]]

    def through_a_tunnel(self):
        # proxytunnel makes curl CONNECT for plain HTTP too, so no certificate is needed.
        (self.home / '.curlrc').write_text(f'proxy = "{self.serve(Tunnel)}"\nproxytunnel\n')

    def test_direct_statuses(self):
        code, rows = self.probe('/llms.txt', '/missing')
        self.assertEqual(code, 1)
        self.assertEqual([row[0] for row in rows], ['200', '403'])

    def test_proxy_reply_does_not_stand_in_for_the_site(self):
        self.through_a_tunnel()
        code, rows = self.probe('/llms.txt', '/missing')
        self.assertEqual(code, 1)
        self.assertEqual([row[:2] for row in rows], [['200', 'text/plain'], ['403', 'text/html']])

    def test_expected_type_is_the_sites_own(self):
        self.through_a_tunnel()
        self.assertEqual(self.probe('--expect-type', 'text/markdown', '/guide.md')[0], 0)
        self.assertEqual(self.probe('--expect-type', 'text/markdown', '/llms.txt')[0], 1)


if __name__ == '__main__':
    unittest.main()
