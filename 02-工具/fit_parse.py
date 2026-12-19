#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Parse FIT (flattened uImage tree, FDT) enough to list /data-position & /data-size of images. Also try locate cpio/gzip."""
import struct, sys

def parse_fdt(blob):
    magic, totalsize, off_struct, off_strings, off_mem_rsv, ver, last_comp, boot_cpuid, size_strings, size_struct = struct.unpack('>10I', blob[:40])
    assert magic == 0xd00dfeed, hex(magic)
    strings = blob[off_strings:off_strings+size_strings]
    def getstr(off):
        end = strings.find(b'\0', off)
        return strings[off:end].decode('latin-1')
    def read_props(pos, end):
        props = {}
        while pos < end:
            tag, = struct.unpack('>I', blob[pos:pos+4]); pos += 4
            if tag == 1:
                pos -= 4
                break  # BEGIN_NODE
            if tag == 3:  # PROP
                ln, nameoff = struct.unpack('>II', blob[pos:pos+8]); pos += 8
                props[getstr(nameoff)] = blob[pos:pos+ln]
                pos += (ln + 3) & ~3
            elif tag == 4:  # NOP
                continue
            elif tag == 9:  # END_NODE
                break
        return props, pos
    nodes = {}
    def walk(pos, end, path):
        while pos < end:
            tag, = struct.unpack('>I', blob[pos:pos+4])
            if tag == 1:
                name_end = blob.find(b'\0', pos+4)
                name = blob[pos+4:name_end].decode('latin-1')
                p = path + '/' + name if path != '/' else '/' + name
                pos = (name_end + 4) & ~3
                props, pos = read_props(pos, end)
                nodes[p] = props
                pos = walk(pos, end, p)
            elif tag == 9:
                return pos + 4
            elif tag == 4:
                pos += 4
            elif tag == 3:
                ln, nameoff = struct.unpack('>II', blob[pos:pos+4]); pos += 8 + ((ln+3)&~3)
            else:
                break
        return pos
    walk(off_struct, off_struct + size_struct, '')
    return nodes

if __name__ == '__main__':
    p = sys.argv[1]
    blob = open(p,'rb').read()
    nodes = parse_fdt(blob)
    for path, props in nodes.items():
        if path.count('/') <= 3 and ('images' in path or 'configurations' in path or path.count('/')<=1):
            out = {k: (v if len(v)<=60 else v[:60]) for k,v in props.items() if k in ('description','data','data-size','data-position','type','arch','compression','kernel','fdt','ramdisk','load','entry','timestamp')}
            if out: print(path, out)