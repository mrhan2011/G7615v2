#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Minimal TFTP server for U-Boot tftpboot (RRQ only, OACK blksize/tsize).
State machine: state file contains "initramfs" -> serve config.initramfs_file as "zwrt.itb";
after the initramfs file was completely transferred, state file becomes "kernel",
so the next request ("zwrt.itb") serves config.kernel_file (installed kernel FIT).
Log: append to log file with timestamp.
"""
import socket, struct, sys, os, threading, time, argparse, datetime

def logmsg(path, msg):
    line = '%s %s' % (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), msg)
    try:
        with open(path, 'a', encoding='utf-8') as f:
            f.write(line + '\n')
    except Exception:
        pass
    print(line, flush=True)

class Cfg: pass

def read_state(path, default='initramfs'):
    try:
        s = open(path, 'r', encoding='utf-8').read().strip()
        return s if s in ('initramfs', 'kernel') else default
    except Exception:
        return default

def set_state(path, s):
    tmp = path + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as f:
        f.write(s + '\n')
    os.replace(tmp, path)

def pack_err(sock, peer, code, msg):
    sock.sendto(struct.pack('!HH', 5, code) + msg.encode() + b'\0', peer)

def negotiate(opts_b, allow_blksize=True):
    """parse option list -> dict; return ordered list of accepted (key, val)"""
    accepted = []
    i = 0
    while i < len(opts_b):
        try:
            e = opts_b.index(b'\0', i); k = opts_b[i:e].decode('ascii', 'ignore').lower(); i = e + 1
            e = opts_b.index(b'\0', i); v = opts_b[i:e].decode('ascii', 'ignore'); i = e + 1
        except ValueError:
            break
        if k == 'blksize' and allow_blksize:
            try:
                n = int(v)
            except ValueError:
                continue
            n = max(8, min(n, 65464))
            accepted.append(('blksize', str(n)))
        elif k == 'tsize':
            accepted.append(('tsize', 'SIZE'))  # placeholder
        elif k == 'timeout':
            try: n = int(v); n = max(1, min(n, 255))
            except ValueError: continue
            accepted.append(('timeout', str(n)))
        # windowsize etc.: ignore (not acknowledged)
    return accepted

def transfer(sock, peer, data, opts_req, logpath):
    # decide block size
    blksize = 512
    oack = []
    for k, v in opts_req:
        if k == 'blksize':
            blksize = int(v); oack.append(('blksize', v))
        elif k == 'tsize':
            oack.append(('tsize', str(len(data))))
        elif k == 'timeout':
            oack.append(('timeout', v))
    peer_cur = [peer]
    if oack:
        pkt = struct.pack('!H', 6) + b''.join(('%s\0%s\0' % (k, v)).encode() for k, v in oack)
        # wait ACK block 0
        ok = False
        for attempt in range(6):
            sock.sendto(pkt, peer_cur[0])
            sock.settimeout(2.0)
            try:
                while True:
                    buf, addr = sock.recvfrom(4096)
                    op, = struct.unpack('!H', buf[:2])
                    if op == 4 and struct.unpack('!H', buf[2:4])[0] == 0:
                        ok = True; break
                    if op == 5:
                        logmsg(logpath, 'client ERROR during OACK: %r' % (buf[4:],)); return False
            except socket.timeout:
                continue
            if ok:
                break
        if not ok:
            logmsg(logpath, 'no ACK for OACK, abort'); return False
    total = len(data)
    nblocks = total // blksize + 1
    base = 0; blk = 1
    while True:
        chunk = data[base:base+blksize]
        last = (base + len(chunk) >= total)
        pkt = struct.pack('!HH', 3, blk & 0xFFFF) + chunk
        acked = False
        for attempt in range(8):
            sock.sendto(pkt, peer_cur[0])
            sock.settimeout(1.5)
            try:
                while True:
                    buf, addr = sock.recvfrom(4096)
                    op, = struct.unpack('!H', buf[:2])
                    if op == 4 and struct.unpack('!H', buf[2:4])[0] == (blk & 0xFFFF):
                        peer_cur[0] = addr; acked = True; break
                    if op == 5:
                        logmsg(logpath, 'client ERROR at block %d: %r' % (blk, buf[4:])); return False
                    if op == 4:
                        continue  # dup ack of older block
            except socket.timeout:
                continue
            if acked:
                break
        if not acked:
            logmsg(logpath, 'TIMEOUT waiting ACK block %d (sent %d/%d bytes)' % (blk, base, total)); return False
        base += len(chunk)
        if last:
            return True
        blk += 1

def handle_rrq(cfg, addr, payload):
    # payload = rest after opcode
    parts = payload.split(b'\0')
    fname = parts[0].decode('latin-1')
    mode = parts[1].decode('latin-1') if len(parts) > 1 else 'octet'
    opts_b = payload[len(parts[0]) + 1 + len(parts[1]) + 1:]
    st = read_state(cfg.state, 'initramfs')
    if fname == 'zwrt.itb':
        path = cfg.initramfs_file if st == 'initramfs' else cfg.kernel_file
    else:
        path = os.path.join(cfg.root, os.path.basename(fname))
    logmsg(cfg.log, 'RRQ from %s:%d file=%s mode=%s state=%s -> %s' % (addr[0], addr[1], fname, mode, st, os.path.basename(path)))
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.bind(('0.0.0.0', 0))
    try:
        try:
            data = open(path, 'rb').read()
        except OSError as e:
            pack_err(s, addr, 1, 'File not found'); logmsg(cfg.log, '  -> ERROR file not found'); return
        opts = negotiate(opts_b)
        logmsg(cfg.log, '  size=%d opts=%r local_tid=%d' % (len(data), opts, s.getsockname()[1]))
        t0 = time.time()
        ok = transfer(s, addr, data, opts, cfg.log)
        dt = time.time() - t0
        logmsg(cfg.log, '  transfer %s in %.1fs (%s)' % ('OK' if ok else 'FAILED', dt, (('%.0f KB/s' % (len(data)/1024/dt)) if dt > 0 else '')))
        if ok and fname == 'zwrt.itb' and st == 'initramfs' and cfg.autoswitch:
            set_state(cfg.state, 'kernel')
            logmsg(cfg.log, '  state switched -> kernel (next zwrt.itb request serves installed kernel FIT)')
    finally:
        try: s.close()
        except Exception: pass

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--root', required=True)
    ap.add_argument('--port', type=int, default=69)
    ap.add_argument('--log', default=None)
    ap.add_argument('--state', default=None)
    ap.add_argument('--initramfs-file', default=None)
    ap.add_argument('--kernel-file', default=None)
    ap.add_argument('--no-autoswitch', action='store_true')
    a = ap.parse_args()
    cfg = Cfg(); cfg.root = a.root
    cfg.log = a.log or os.path.join(a.root, 'tftp.log'); cfg.state = a.state or os.path.join(a.root, 'tftp_state.txt')
    cfg.initramfs_file = a.initramfs_file or os.path.join(a.root, 'zwrt.itb')
    cfg.kernel_file = a.kernel_file or os.path.join(a.root, 'kernel.itb')
    cfg.autoswitch = not a.no_autoswitch
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('0.0.0.0', a.port))
    logmsg(cfg.log, 'TFTP server listening on 0.0.0.0:%d root=%s state=%s' % (a.port, cfg.root, read_state(cfg.state)))
    while True:
        buf, addr = sock.recvfrom(4096)
        if len(buf) < 4: continue
        op, = struct.unpack('!H', buf[:2])
        if op == 1:
            threading.Thread(target=handle_rrq, args=(cfg, addr, buf[2:]), daemon=True).start()
        elif op == 2:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('0.0.0.0', 0))
            pack_err(s, addr, 2, 'Read only'); s.close()
            logmsg(cfg.log, 'WRQ from %s rejected' % (addr,))

if __name__ == '__main__':
    main()