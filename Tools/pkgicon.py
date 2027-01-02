#!/usr/bin/env python3
"""Show the Extras icon of a Newton package's first form part as text.

Usage: pkgicon.py file.newtonpkg

Prints the 'bits' bitmap ('#' = black) and the 'mask' bitmap ('#' = opaque),
with the header fields, so an icon built by NTX can be checked against one
built by Apple's NTK.
"""
import os, sys, struct
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pkgcheck import Pkg, u32


def frame_slots(p, r):
    """Return {tag: ref} for the frame ref r."""
    a = r - 1
    size, flags = p.objs[a]
    tags = p.map_tags(u32(p.d, a + 8) - 1) or []
    vals = [u32(p.d, a + 12 + 4*k) for k in range((size - 12)//4)]
    return dict(zip(tags, vals))


def binary(p, r):
    a = r - 1
    size, _ = p.objs[a]
    return p.d[a+12:a+size]


def show_bitmap(name, data):
    base, rowbytes, _ = struct.unpack_from('>IhH', data, 0)
    top, left, bottom, right = struct.unpack_from('>4h', data, 8)
    print('%s: %d bytes, baseAddr=%d rowBytes=%d bounds top=%d left=%d bottom=%d right=%d'
          % (name, len(data), base, rowbytes, top, left, bottom, right))
    for row in range(bottom - top):
        bits = data[16 + row*rowbytes: 16 + (row+1)*rowbytes]
        line = ''.join('#' if bits[x // 8] & (0x80 >> (x % 8)) else '.' for x in range(right - left))
        print('  ' + line)


if __name__ == '__main__':
    p = Pkg(open(sys.argv[1], 'rb').read())
    for i, part in enumerate(p.parts):
        if part['flags'] & 0x3 != 1:
            continue
        p.walk_part(i)
        slots = frame_slots(p, u32(p.d, p.start + 12))
        if 'icon' not in slots:
            print('part %d: no icon slot' % i)
            continue
        icon = frame_slots(p, slots['icon'])
        print('part %d icon slots: %s' % (i, ', '.join(icon)))
        for name in ('bits', 'mask'):
            if name in icon:
                show_bitmap(name, binary(p, icon[name]))
        break
