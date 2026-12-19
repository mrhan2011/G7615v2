#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal telnet runner for ZTE ONU (handles IAC negotiation). Usage:
   python tz.py [--host 192.168.1.1] [--user root] [--pass Zte521] [--timeout 30] "cmd1; cmd2"
   or pipe commands via stdin.
"""
import socket, sys, time, argparse, re

IAC, DONT, DO, WONT, WILL, SB, SE = 255, 254, 253, 252, 251, 250, 240

def negotiate(sock, data, state):
    out = bytearray()
    i = 0
    while i < len(data):
        b = data[i]
        if b != IAC:
            out.append(b); i += 1; continue
        if i + 1 >= len(data):
            break
        c = data[i+1]
        if c == IAC:
            out.append(IAC); i += 2; continue
        if c in (DO, DONT, WILL, WONT) and i + 2 < len(data):
            opt = data[i+2]
            if c == DO:
                sock.sendall(bytes([IAC, WONT, opt]))
            elif c == WILL:
                sock.sendall(bytes([IAC, DONT, opt]))
            i += 3; continue
        if c == SB:
            j = data.find(bytes([IAC, SE]), i+2)
            i = (j + 2) if j >= 0 else len(data); continue
        i += 2
    return bytes(out)

def recv_until(sock, pattern, timeout, buf, state):
    end = time.time() + timeout
    rx = re.compile(pattern)
    while time.time() < end:
        m = rx.search(buf)
        if m:
            return buf, m
        sock.settimeout(max(0.1, end - time.time()))
        try:
            chunk = sock.recv(65536)
        except socket.timeout:
            break
        if not chunk:
            break
        buf += negotiate(sock, chunk, state)
    return buf, rx.search(buf)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--host', default='192.168.1.1')
    ap.add_argument('--port', type=int, default=23)
    ap.add_argument('--user', default='root')
    ap.add_argument('--pass', dest='password', default='Zte521')
    ap.add_argument('--timeout', type=float, default=25)
    ap.add_argument('--raw', action='store_true', help='login then dump raw output for N seconds')
    ap.add_argument('cmd', nargs='?', default=None)
    a = ap.parse_args()
    cmd = a.cmd if a.cmd is not None else sys.stdin.read()

    s = socket.create_connection((a.host, a.port), timeout=10)
    buf = b''
    buf, m = recv_until(s, rb'(?i)login:\s*$|Username:\s*$|ogin:', a.timeout, buf, None)
    if not m:
        print('NO LOGIN PROMPT. buf=', buf[-500:]); sys.exit(2)
    s.sendall(a.user.encode() + b'\r\n')
    buf = b''
    buf, m = recv_until(s, rb'(?i)password:\s*$|assword:', a.timeout, buf, None)
    if not m:
        print('NO PASSWORD PROMPT. buf=', buf[-500:]); sys.exit(3)
    s.sendall(a.password.encode() + b'\r\n')
    buf = b''
    buf, m = recv_until(s, rb'[#>$]\s*$', a.timeout, buf, None)
    if not m:
        print('NO SHELL PROMPT. buf=', buf[-800:].decode('utf-8', 'replace')); sys.exit(4)
    if a.raw or not cmd.strip():
        end = time.time() + 3
        out = buf
        while time.time() < end:
            s.settimeout(0.3)
            try:
                ch = s.recv(65536)
                if not ch: break
                out += negotiate(s, ch, None)
            except socket.timeout:
                pass
        sys.stdout.buffer.write(out)
        return
    marker = b'__TZ_DONE_9f3a__'
    full = cmd.rstrip() + '\necho ' + marker.decode() + '\n'
    s.sendall(full.encode())
    buf = b''
    end = time.time() + a.timeout
    while time.time() < end and marker not in buf:
        s.settimeout(max(0.1, end - time.time()))
        try:
            chunk = s.recv(65536)
        except socket.timeout:
            break
        if not chunk:
            break
        buf += negotiate(s, chunk, None)
    idx = buf.find(b'echo ' + marker)
    if idx > 0:
        buf = buf[:idx]
    # strip CR
    sys.stdout.buffer.write(buf.replace(b'\r\n', b'\n'))
    s.close()

if __name__ == '__main__':
    main()