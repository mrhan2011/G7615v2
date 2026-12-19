#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Tiny HTTP file server for device <-> PC transfers.
  GET  /<name>            -> serve from --www dir
  PUT  /<name>            -> store into --updir (default: www dir)
  GET  /ctl/tftp?set=kernel|initramfs|status  -> control/read TFTP state file
  GET  /list              -> JSON listing of www
Runs threaded; logs to --log.
"""
import argparse, os, json, datetime, urllib.parse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

CFG = argparse.Namespace()

def logmsg(msg):
    line = '%s %s' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), msg)
    try:
        with open(CFG.log, 'a', encoding='utf-8') as f: f.write(line + '\n')
    except Exception: pass
    print(line, flush=True)

class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def _send(self, code, body=b'', ctype='text/plain; charset=utf-8', extra=None):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Connection', 'close')
        if extra:
            for k, v in extra.items(): self.send_header(k, v)
        self.end_headers()
        if body: self.wfile.write(body)
    def log_message(self, fmt, *args):
        logmsg('%s %s' % (self.address_string(), fmt % args))
    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        if u.path == '/ctl/tftp':
            q = urllib.parse.parse_qs(u.query)
            if 'set' in q and q['set'][0] in ('kernel', 'initramfs'):
                tmp = CFG.state + '.tmp'
                open(tmp, 'w').write(q['set'][0] + '\n'); os.replace(tmp, CFG.state)
                logmsg('CTL tftp state -> %s' % q['set'][0])
                return self._send(200, ('state=' + q['set'][0] + '\n').encode())
            try: st = open(CFG.state).read().strip()
            except Exception: st = '?'
            return self._send(200, ('state=' + st + '\n').encode())
        if u.path == '/list':
            items = {}
            for d in (CFG.www, CFG.updir):
                for fn in os.listdir(d):
                    p = os.path.join(d, fn)
                    if os.path.isfile(p): items[fn] = os.path.getsize(p)
            return self._send(200, json.dumps(items, indent=1).encode(), 'application/json')
        name = os.path.basename(urllib.parse.unquote(u.path))
        if not name: return self._send(404, b'not found\n')
        for d in (CFG.www, CFG.updir):
            p = os.path.join(d, name)
            if os.path.isfile(p):
                size = os.path.getsize(p)
                self.send_response(200)
                self.send_header('Content-Type', 'application/octet-stream')
                self.send_header('Content-Length', str(size))
                self.send_header('Connection', 'close')
                self.end_headers()
                with open(p, 'rb') as f:
                    while True:
                        b = f.read(1 << 20)
                        if not b: break
                        self.wfile.write(b)
                logmsg('SENT %s (%d bytes)' % (name, size))
                return
        self._send(404, b'not found\n')
    def do_PUT(self):
        name = os.path.basename(urllib.parse.urlparse(self.path).path)
        if not name: return self._send(400, b'bad name\n')
        dst = os.path.join(CFG.updir, name); tmpp = dst + '.part'
        n = 0
        if self.headers.get('Transfer-Encoding', '').lower() == 'chunked':
            with open(tmpp, 'wb') as f:
                while True:
                    line = self.rfile.readline().strip()
                    if not line: continue
                    sz = int(line.split(b';')[0], 16)
                    if sz == 0:
                        self.rfile.readline(); break
                    left = sz
                    while left > 0:
                        b = self.rfile.read(min(left, 1 << 20)); f.write(b); n += len(b); left -= len(b)
                    self.rfile.read(2)
        else:
            left = int(self.headers.get('Content-Length', '0'))
            with open(tmpp, 'wb') as f:
                while left > 0:
                    b = self.rfile.read(min(left, 1 << 20))
                    if not b: break
                    f.write(b); n += len(b); left -= len(b)
        os.replace(tmpp, dst)
        logmsg('RECV %s (%d bytes)' % (name, n))
        self._send(200, ('stored %s %d\n' % (name, n)).encode())

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--port', type=int, default=9001)
    ap.add_argument('--www', required=True); ap.add_argument('--updir', default=None)
    ap.add_argument('--log', default=None); ap.add_argument('--state', default=None)
    a = ap.parse_args()
    CFG.www = os.path.abspath(a.www); CFG.updir = os.path.abspath(a.updir or a.www)
    CFG.log = a.log or os.path.join(CFG.updir, 'filesrv.log'); CFG.state = a.state or os.path.join(CFG.www, 'tftp_state.txt')
    logmsg('HTTP file server on 0.0.0.0:%d www=%s updir=%s' % (a.port, CFG.www, CFG.updir))
    ThreadingHTTPServer(('0.0.0.0', a.port), H).serve_forever()