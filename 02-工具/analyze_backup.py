#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Verify backup files against the whole-flash image (read-only analysis).
Usage: python analyze_backup.py   (expects files in ..\03-备份)"""
import os, hashlib, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(os.path.dirname(HERE), '03-备份')
os.chdir(D)

files = sorted([f for f in os.listdir('.') if f.startswith('mtd') and f.endswith('.bin')],
               key=lambda x: int(x.split('_')[0][3:]))
print("== file sizes / sha256 ==")
for f in files:
    h = hashlib.sha256(open(f, 'rb').read()).hexdigest()
    print("%-32s %12d %s" % (f, os.path.getsize(f), h))

if 'mtd0_whole_flash.bin' not in files:
    print("\n[!] mtd0_whole_flash.bin not found - only hashes printed.")
    sys.exit(0)

whole = open('mtd0_whole_flash.bin', 'rb').read()
print("\nwhole flash size:", len(whole))
print("\n== locate partitions inside whole flash (by 64KiB head match) ==")
for f in files:
    if f.startswith('mtd0_'):
        continue
    data = open(f, 'rb').read()
    pos = whole.find(data[:65536])
    print("%-32s offset=0x%08x (%dMiB) end=0x%08x match=%s" % (f, pos, pos // 1024 // 1024, pos + len(data), pos >= 0))

for kw in [b'bootcmd=', b'mtdparts=', b'baudrate=']:
    offs = [m.start() for m in re.finditer(re.escape(kw), whole[:0x300000])]
    print("\nkw %r in first 3MiB: %d hits -> %s" % (kw, len(offs), [hex(o) for o in offs[:12]]))