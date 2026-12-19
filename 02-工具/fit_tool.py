#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Minimal FDT reader/writer-ish helper for FIT images: parse node tree with absolute offsets."""
import struct

class Node:
    def __init__(self, name, path, parent=None):
        self.name = name; self.path = path; self.parent = parent
        self.props = {}   # name -> dict(off=abs value off, len=len, val=bytes, nameoff_pos=abs pos of nameoff field)
        self.children = []
    def child(self, name):
        for c in self.children:
            if c.name == name: return c
        return None

def parse(blob):
    magic, totalsize, off_struct, off_str, off_rsv, ver, last_comp, cpuid, sz_str, sz_struct = struct.unpack('>10I', blob[:40])
    assert magic == 0xd00dfeed
    strings = blob[off_str:off_str+sz_str]
    def gs(o):
        e = strings.find(b'\0', o); return strings[o:e].decode('latin-1')
    root = Node('', '/', None)
    stack = [root]
    pos = off_struct
    while pos < off_struct + sz_struct:
        tag, = struct.unpack('>I', blob[pos:pos+4]); pos += 4
        if tag == 1:  # BEGIN_NODE
            e = blob.find(b'\0', pos); name = blob[pos:e].decode('latin-1'); pos = (e + 4) & ~3
            parent = stack[-1]
            path = (parent.path.rstrip('/') + '/' + name) if parent.path != '/' else '/' + name
            n = Node(name, path, parent); parent.children.append(n); stack.append(n)
        elif tag == 2:  # END_NODE
            stack.pop()
        elif tag == 3:  # PROP
            ln, nameoff = struct.unpack('>II', blob[pos:pos+8])
            vpos = pos + 8
            name = gs(nameoff)
            stack[-1].props[name] = dict(off=vpos, len=ln, val=blob[vpos:vpos+ln], nameoff=nameoff, nameoff_pos=pos+4)
            pos = vpos + ((ln + 3) & ~3)
        elif tag == 4:
            continue
        elif tag == 9:
            break
        else:
            raise ValueError('bad tag %x at %x' % (tag, pos))
    return root, dict(off_struct=off_struct, off_str=off_str, sz_str=sz_str, sz_struct=sz_struct)

def walk(n):
    yield n
    for c in n.children:
        yield from walk(c)

def show(root, blob, substr=None):
    for n in walk(root):
        if substr and not any(s in n.path for s in substr): continue
        items = {}
        for k, p in n.props.items():
            v = p['val']
            if k in ('data',):
                items[k] = '<%d bytes @0x%x>' % (p['len'], p['off'])
            elif k == 'value':
                items[k] = v.hex()
            elif len(v) <= 48:
                items[k] = v.replace(b'\0', b' ').decode('latin-1')
            else:
                items[k] = '<%d bytes @0x%x>' % (p['len'], p['off'])
        print(n.path or '/', items)

if __name__ == '__main__':
    import sys
    blob = open(sys.argv[1], 'rb').read()
    root, info = parse(blob)
    show(root, blob, sys.argv[2:] or None)