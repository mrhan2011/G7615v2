#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tiny TFTP client to exercise the server's OACK(blksize/tsize) path like U-Boot does."""
import socket, struct, sys, hashlib, time

def get(host, port, fname, out, blksize=1468, timeout=3.0):
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(timeout)
    req = struct.pack('!H', 1) + fname.encode() + b'\0octet\0' + b'blksize\0' + str(blksize).encode() + b'\0' + b'tsize\0' + b'0\0'
    s.sendto(req, (host, port))
    data = bytearray(); expect = 1; tsize = None; blk = blksize
    buf, addr = s.recvfrom(65536)
    op, = struct.unpack('!H', buf[:2])
    if op == 6:
        opts = buf[2:].split(b'\0')
        for i in range(0, len(opts) - 1, 2):
            if opts[i] == b'blksize': blk = int(opts[i+1])
            if opts[i] == b'tsize': tsize = int(opts[i+1])
        s.sendto(struct.pack('!HH', 4, 0), addr)
        buf, addr = s.recvfrom(65536); op, = struct.unpack('!H', buf[:2])
    while True:
        assert op == 3, ('unexpected op', op, buf[:40])
        bn, = struct.unpack('!H', buf[2:4]); payload = buf[4:]
        if bn == (expect & 0xFFFF):
            data += payload; expect += 1
            s.sendto(struct.pack('!HH', 4, bn), addr)
            if len(payload) < blk: break
        buf, addr = s.recvfrom(65536); op, = struct.unpack('!H', buf[:2])
    open(out, 'wb').write(bytes(data))
    return bytes(data), tsize, blk

if __name__ == '__main__':
    host = sys.argv[1]; fname = sys.argv[2]; out = sys.argv[3]
    bs = int(sys.argv[4]) if len(sys.argv) > 4 else 1468
    t0 = time.time(); d, ts, blk = get(host, 69, fname, out, bs)
    print('got %d bytes in %.2fs blksize=%s oack_tsize=%s md5=%s' % (len(d), time.time()-t0, blk, ts, hashlib.md5(d).hexdigest()))