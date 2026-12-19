#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Patch ZWRT initramfs FIT so that the DTB's single 'read-only' string is neutralised
('read-onlX'), which lifts the read-only attribute of the u-boot partition inside the
RAM-only ZWRT initramfs (needed to write env_B into mtd0 from there).
crc32 + sha1 hash nodes of fdt-1 are recomputed in-place (same lengths).

Usage: python fit_patch_fdt.py [src.itb] [dst.itb]
Default: ..\01-固件\<orig initramfs>.itb -> ..\01-固件\<name>-mod.itb
"""
import hashlib, os, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from fit_tool import parse, walk

FW = os.path.join(BASE, '01-固件')
DEFAULT_SRC = os.path.join(FW, 'zwrt-zte-zx279133-zte_g7615v2-mt76-initramfs.itb')
DEFAULT_DST = os.path.join(FW, 'zwrt-zte-zx279133-zte_g7615v2-mt76-initramfs-mod.itb')


def hval(algo, data):
    return (zlib.crc32(data) & 0xffffffff).to_bytes(4, 'big') if algo == 'crc32' else hashlib.sha1(data).digest()


def check(blob, node, tag):
    ok = True
    for hn in ('hash-1', 'hash-2'):
        h = node.child(hn)
        algo = h.props['algo']['val'].rstrip(b'\0').decode()
        val = h.props['value']['val']
        calc = hval(algo, blob[node.props['data']['off']:node.props['data']['off'] + node.props['data']['len']])
        print('  %s %s %s %s' % (tag, hn, algo, 'OK' if calc == val else 'MISMATCH'))
        ok &= (calc == val)
    return ok


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_SRC
    dst = sys.argv[2] if len(sys.argv) > 2 else DEFAULT_DST
    blob = bytearray(open(src, 'rb').read())
    root, info = parse(bytes(blob))
    fdt = next(n for n in walk(root) if n.path == '/images/fdt-1')
    doff, dlen = fdt.props['data']['off'], fdt.props['data']['len']
    dt = bytes(blob[doff:doff + dlen])
    print('fdt-1: off=0x%x len=%d' % (doff, dlen))
    print('before patch:')
    assert check(blob, fdt, 'fdt-1')

    cnt = dt.count(b'read-only\x00')
    print('occurrences of read-only\\0 in dtb:', cnt)
    assert cnt == 1, 'expected exactly 1 read-only string, got %d (different firmware?)' % cnt
    dt2 = dt.replace(b'read-only\x00', b'read-onlX\x00')
    assert len(dt2) == len(dt)
    blob[doff:doff + dlen] = dt2

    for hn in ('hash-1', 'hash-2'):
        h = fdt.child(hn)
        algo = h.props['algo']['val'].rstrip(b'\0').decode()
        voff, vlen = h.props['value']['off'], h.props['value']['len']
        calc = hval(algo, dt2)
        assert len(calc) == vlen
        blob[voff:voff + vlen] = calc
        print('  updated', hn, algo, '->', calc.hex())

    root2, _ = parse(bytes(blob))
    fdt2 = next(n for n in walk(root2) if n.path == '/images/fdt-1')
    print('after patch:')
    assert check(blob, fdt2, 'fdt-1')
    for nm in ('kernel-1', 'initrd-1'):
        n = next(x for x in walk(root2) if x.path == '/images/' + nm)
        assert check(blob, n, nm)

    open(dst, 'wb').write(bytes(blob))
    print('written:', dst, os.path.getsize(dst))
    print('md5   :', hashlib.md5(bytes(blob)).hexdigest())
    print('sha256:', hashlib.sha256(bytes(blob)).hexdigest())
    open(os.path.splitext(dst)[0] + '.dtb', 'wb').write(dt2)


if __name__ == '__main__':
    main()