#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import sys, os

path = sys.argv[1]
outdir = sys.argv[2] if len(sys.argv) > 2 else None
data = open(path, 'rb').read()
pos = 0
entries = []
while True:
    if data[pos:pos+6] != b'070701':
        print('bad magic at', pos); break
    hdr = data[pos:pos+110]
    fields = [int(hdr[6+i*8:6+(i+1)*8], 16) for i in range(13)]
    ino, mode, uid, gid, nlink, mtime, filesize, dmaj, dmin, rdevmaj, rdevmin, namesize, chk = fields
    name = data[pos+110:pos+110+namesize-1].decode('utf-8', 'replace')
    p = (pos + 110 + namesize + 3) & ~3
    filedata = data[p:p+filesize]
    pos = (p + filesize + 3) & ~3
    entries.append((name, mode, filesize, filedata, rdevmaj, rdevmin))
    if name == 'TRAILER!!!':
        break

print('total entries', len(entries))
key = [e for e in entries if any(k in e[0] for k in ('flash', 'nand', 'mtd', 'ubi', '/dd', 'sysupgrade', 'fw_', 'platform', 'busybox', 'upgrade'))]
for name, mode, size, fd, rmaj, rmin in key:
    typ = 'LINK' if (mode & 0o170000) == 0o120000 else ('DIR' if (mode & 0o170000) == 0o040000 else ('FILE' if (mode & 0o170000) == 0o100000 else oct(mode & 0o170000)))
    extra = (' -> ' + fd.decode('utf-8','replace')) if typ == 'LINK' else ''
    print(f"{typ:5s} {oct(mode & 0o7777):>5s} {size:9d} {name}{extra}")

if outdir:
    for name, mode, size, fd, rmaj, rmin in entries:
        if (mode & 0o170000) == 0o100000 and name in ('lib/upgrade/platform.sh', 'etc/init.d/boot', 'lib/functions.sh', 'sbin/sysupgrade', 'sbin/mtd', 'etc/rc.local'):
            dst = os.path.join(outdir, name.replace('/', '_'))
            open(dst, 'wb').write(fd)
            print('extracted', dst, size)
    # also dump busybox strings for applet list
    for name, mode, size, fd, rmaj, rmin in entries:
        if name.endswith('/busybox') or name == 'bin/busybox':
            open(os.path.join(outdir, 'busybox.bin'), 'wb').write(fd)
            print('saved busybox', name, size)
            break