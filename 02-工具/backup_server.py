#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""HTTP upload receiver for G7615V2 backup (device side: cat /dev/mtdX | curl -T - http://PC:9000/name).
   PUT/POST http://<pc>:9000/<filename>  (Content-Length or chunked) saved into OUT_DIR.
   Usage: python backup_server.py [out_dir] [port]
"""
import os, sys, http.server, socketserver, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
OUT_DIR = os.path.join(BASE, '03-备份')
PORT = 9000

class H(http.server.BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))
        sys.stderr.flush()

    def _receive(self):
        parsed = urllib.parse.urlparse(self.path)
        name = os.path.basename(urllib.parse.unquote(parsed.path)).replace('\\', '_').replace('/', '_')
        if not name:
            self.send_error(400); return
        qs = urllib.parse.parse_qs(parsed.query)
        append = qs.get('append', ['0'])[0] == '1'
        os.makedirs(OUT_DIR, exist_ok=True)
        path = os.path.join(OUT_DIR, name)
        mode = 'ab' if append else 'wb'
        total = 0
        with open(path, mode) as f:
            te = (self.headers.get('Transfer-Encoding') or '').lower()
            if 'chunked' in te:
                while True:
                    line = self.rfile.readline().strip()
                    if not line:
                        continue
                    size = int(line.split(b';')[0], 16)
                    if size == 0:
                        while True:
                            l = self.rfile.readline()
                            if l in (b'\r\n', b'\n', b''): break
                        break
                    left = size
                    while left > 0:
                        d = self.rfile.read(min(65536, left))
                        if not d: break
                        f.write(d); left -= len(d); total += len(d)
                    self.rfile.read(2)
            else:
                cl = int(self.headers.get('Content-Length') or 0)
                left = cl
                while left > 0:
                    d = self.rfile.read(min(262144, left))
                    if not d: break
                    f.write(d); left -= len(d); total += len(d)
        self.send_response(200)
        body = ("OK %s %d\n" % (name, total)).encode()
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_PUT = _receive
    do_POST = _receive

    def do_GET(self):
        body = b'upload server ready\n'
        self.send_response(200)
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

class S(socketserver.ThreadingTCPServer):
    allow_reuse_address = True

if __name__ == '__main__':
    args = sys.argv[1:]
    if len(args) > 0: OUT_DIR = args[0]
    if len(args) > 1: PORT = int(args[1])
    os.makedirs(OUT_DIR, exist_ok=True)
    with S(('0.0.0.0', PORT), H) as srv:
        print('backup server listening on 0.0.0.0:%d -> %s' % (PORT, OUT_DIR), flush=True)
        srv.serve_forever()