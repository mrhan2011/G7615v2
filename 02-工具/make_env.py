#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
Build U-Boot env blocks from the OEM env block backup:
  env_A_tftp_initramfs.bin  -> one-shot TFTP boot of the (patched) ZWRT initramfs
  env_B_flash_boot.bin      -> final boot from flash (mtd6 kernel + mtd7 ubi)
Format: 4-byte LE crc32 over block[4:0x20000] + NUL-separated key=value + zero pad.

Usage:
  python make_env.py [--src ..\03-备份\env_cur_from_device.bin]
                     [--out ..\01-固件\env] [--serverip 192.168.1.169]
"""
import argparse, hashlib, os, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)   # 工具包根目录（02-工具 的上一级）

DEFAULT_SRC = os.path.join(BASE, '03-备份', 'env_cur_from_device.bin')
DEFAULT_OUT = os.path.join(BASE, '01-固件', 'env')

FINAL_MTDPARTS = ('mtdparts=spi-nand0:256m@0x0(whole flash),3m@0x0(u-boot),2m@0x300000(others),'
                  '2m@0x500000(parameter tags),2m@0x700000(wlan),8m@0x900000(usercfg),6m@0x1100000(preplugin),'
                  '16m@0x1700000(kernel),216m@0x2700000(ubi),1m@0xff00000(bbt_reserved)')


def build(entries, order):
    data = b''.join(('%s=%s' % (k, entries[k])).encode('latin-1') + b'\x00' for k in order) + b'\x00'
    blk = bytearray(0x20000)
    blk[4:4 + len(data)] = data
    crc = zlib.crc32(bytes(blk[4:])) & 0xffffffff
    struct.pack_into('<I', blk, 0, crc)
    return bytes(blk), crc, len(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', default=DEFAULT_SRC)
    ap.add_argument('--out', default=DEFAULT_OUT)
    ap.add_argument('--serverip', default='192.168.1.169', help='PC static IP used for TFTP (must match your PC)')
    a = ap.parse_args()

    raw = open(a.src, 'rb').read()
    assert len(raw) == 0x20000, 'env block must be 131072 bytes, got %d' % len(raw)
    crc_stored, = struct.unpack('<I', raw[:4])
    print('stored crc  = 0x%08x' % crc_stored)
    print('calc crc    = 0x%08x' % (zlib.crc32(raw[4:]) & 0xffffffff))
    assert crc_stored == (zlib.crc32(raw[4:]) & 0xffffffff), 'CRC mismatch: not an OEM U-Boot env block?'

    body = raw[4:]
    end = body.find(b'\x00\x00')
    env_area = body[:end + 1]
    print('env area len = %d, terminator at %d' % (len(env_area), end))

    entries, order = {}, []
    for part in env_area.split(b'\x00'):
        if not part:
            continue
        k, _, v = part.partition(b'=')
        ks, vs = k.decode('latin-1'), v.decode('latin-1')
        entries[ks] = vs
        order.append(ks)
    print('keys in order:', order)
    for k in order:
        print('  %s=%r' % (k, entries[k]))

    os.makedirs(a.out, exist_ok=True)

    # ---------------- env_A: one-shot TFTP boot of initramfs ----------------
    A = dict(entries)
    A['bootcmd'] = 'tftpboot 0x88000000 zwrt.itb; bootm 0x88000000#config-1'
    A['initrd_high'] = '0x8f800000'
    A['serverip'] = a.serverip
    A['ipaddr'] = '192.168.1.1'
    orderA = list(order)
    if 'initrd_high' not in orderA:
        orderA.append('initrd_high')
    blkA, crcA, lenA = build(A, orderA)

    # ---------------- env_B: final, boot from flash ----------------
    B = dict(entries)
    B['bootcmd'] = 'mtd read kernel 0x88000000; bootm 0x88000000#config-1'
    B['initrd_high'] = '0x8f800000'
    B['mtdparts'] = FINAL_MTDPARTS
    B['serverip'] = a.serverip
    orderB = list(order)
    if 'initrd_high' not in orderB:
        orderB.append('initrd_high')
    blkB, crcB, lenB = build(B, orderB)

    for name, blk in (('env_A_tftp_initramfs.bin', blkA), ('env_B_flash_boot.bin', blkB)):
        p = os.path.join(a.out, name)
        open(p, 'wb').write(blk)
        print('\n== %s size %d crc 0x%08x data len %d' % (name, len(blk), struct.unpack('<I', blk[:4])[0], len(blk[4:].split(b'\x00\x00')[0])))
        print('   md5    %s' % hashlib.md5(blk).hexdigest())
        print('   sha256 %s' % hashlib.sha256(blk).hexdigest())
        c, = struct.unpack('<I', blk[:4])
        assert c == zlib.crc32(blk[4:]) & 0xffffffff
        body2 = blk[4:]
        e = body2.find(b'\x00\x00')
        assert set(body2[e + 1:]) <= {0}

    print('\n--- diff env_A vs original ---')
    for k in orderA:
        if entries.get(k) != A[k]:
            print('  %s: %r -> %r' % (k, entries.get(k), A[k]))
    print('--- diff env_B vs original ---')
    for k in orderB:
        if entries.get(k) != B[k]:
            print('  %s: %r -> %r' % (k, entries.get(k), B[k]))


if __name__ == '__main__':
    main()