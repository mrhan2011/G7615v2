#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""Parse the OEM U-Boot env block @0x280000 (from the whole-flash backup) and show its keys/CRC.
Usage: python analyze_env.py [whole_flash.bin]   (default: ..\03-备份\mtd0_whole_flash.bin)"""
import os, struct, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.dirname(HERE), '03-备份')
src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(D, 'mtd0_whole_flash.bin')
whole = open(src, 'rb').read()
env_off = 0x280000
blk = whole[env_off:env_off + 0x20000]
crc_le = struct.unpack('<I', blk[:4])[0]
calc = zlib.crc32(blk[4:]) & 0xffffffff
print("== env block @0x280000 (%s) ==" % src)
print("stored crc=0x%08x calc crc(data[4:])=0x%08x match=%s" % (crc_le, calc, crc_le == calc))
for kv in blk[4:].split(b'\x00'):
    if kv:
        print("   ", kv.decode('latin-1'))
        if kv == b'':
            break