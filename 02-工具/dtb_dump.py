#!/usr/bin/env python3
# -*- coding: utf-8 -*-
import struct, sys

def dump(dtb, want=None):
    magic, totalsize, off_struct, off_str, off_rsv, ver, last_comp, cpuid, sz_str, sz_struct = struct.unpack('>10I', dtb[:40])
    strs = dtb[off_str:off_str+sz_str]
    def gs(o):
        e = strs.find(b'\0', o); return strs[o:e].decode('latin-1')
    pos = off_struct
    depth = 0
    path = []
    def read_props(pos, depth, path):
        props = {}
        while True:
            tag, = struct.unpack('>I', dtb[pos:pos+4]); pos += 4
            if tag == 3:
                ln, nameoff = struct.unpack('>II', dtb[pos:pos+8]); pos += 8
                props[gs(nameoff)] = dtb[pos:pos+ln]; pos += (ln+3)&~3
            elif tag == 4: continue
            elif tag == 1: pos -= 4; break
            elif tag == 2: break
            else: break
        return props, pos
    nodes = []
    # iterative stack-less recursion
    def walk(pos, path, depth):
        while True:
            tag, = struct.unpack('>I', dtb[pos:pos+4]); pos += 4
            if tag == 1:
                e = dtb.find(b'\0', pos); name = dtb[pos:e].decode('latin-1'); pos = (e+4)&~3
                np = path + '/' + name if path else '/' + name
                props, pos = read_props(pos, depth+1, np)
                nodes.append((np, props))
                pos = walk(pos, np, depth+1)
            elif tag == 2:
                return pos
            elif tag == 4: continue
            elif tag == 9: return pos
            else: return pos
    walk(pos, '', 0)
    for p, pr in nodes:
        if want and not any(w in p for w in want): continue
        if not pr: 
            if want: print(p)
            continue
        out = {}
        for k,v in pr.items():
            if k in ('compatible','status','label','reg','read-only','device_type','bootargs'):
                if k=='reg': out[k]=[hex(x) for x in struct.unpack('>%dI'%(len(v)//4), v)] if len(v)%4==0 else v.hex()
                elif k=='compatible' or k=='status' or k=='label' or k=='bootargs': out[k]=v.replace(b'\0',b' ').decode('latin-1')
                else: out[k]=str(v)
        if out: print(p, out)

if __name__ == '__main__':
    dump(open(sys.argv[1],'rb').read(), sys.argv[2:] or None)