#!/usr/bin/env python3
"""Strict, independent Newton package walker (per "Newton Formats 1.1").
Usage: pkgcheck.py file.newtonpkg [--dump] [--depth N]
Checks: header sanity, every pointer ref lands on an object start inside the part,
frame maps are arrays with matching slot counts, objects don't overlap."""
import struct, sys

def u32(d, o): return struct.unpack_from('>I', d, o)[0]
def u16(d, o): return struct.unpack_from('>H', d, o)[0]

class Pkg:
    def __init__(self, data):
        self.d = data; self.errors = []
        d = data
        if d[:7] != b'package': raise SystemExit('bad signature %r' % d[:8])
        self.sig = d[:8].decode('latin1'); self.id = d[8:12]
        (self.flags, self.version, co, cl, no, nl, self.size, self.ctime, self.mtime,
         _res, self.dirsize, self.nparts) = struct.unpack_from('>IIHHHHIIIIII', d, 12)
        self.parts = []
        base = 52 + 32 * self.nparts           # start of variable-length dir data
        self.vbase = base
        for i in range(self.nparts):
            o = 52 + 32 * i
            off, sz, sz2, typ, _r, fl, io, il, cpo, cpl = struct.unpack_from('>III4sIIHHHH', d, o)
            self.parts.append(dict(offset=off, size=sz, size2=sz2, type=typ, flags=fl,
                info=d[base+io:base+io+il], compressor=(cpo, cpl)))
        self.copyright = d[base+co:base+co+cl].decode('utf-16-be').rstrip('\0')
        self.name = d[base+no:base+no+nl].decode('utf-16-be').rstrip('\0')
        if self.size != len(d): self.err('dir.size %d != file length %d' % (self.size, len(d)))
        if self.dirsize > len(d): self.err('dirsize past EOF')

    def err(self, m): self.errors.append(m)

    def walk_part(self, i):
        p = self.parts[i]
        start = self.dirsize + p['offset']; end = start + p['size']
        if end > len(self.d): self.err('part %d extends past EOF' % i); return
        if p['size'] != p['size2']: self.err('part %d size != size2' % i)
        objs = {}; o = start
        first = True
        while o < end:
            if end - o < 12: self.err('trailing %d bytes at %#x' % (end - o, o)); break
            w = u32(self.d, o); size = w >> 8; flags = w & 0xff
            if size < 12 or o + size > end:
                self.err('bad object size %d at %#x' % (size, o)); break
            align = 4 if (first and (u32(self.d, o + 4) & 1)) else None
            if first: self.align = 4 if (u32(self.d, o + 4) & 1) else 8; first = False
            objs[o] = (size, flags)
            o += (size + self.align - 1) & ~(self.align - 1)
        self.objs = objs; self.start, self.end = start, end
        for a, (size, flags) in objs.items():
            refs = [u32(self.d, a + 8)]
            if flags & 0x01:  # slotted
                n = (size - 12) // 4
                refs += [u32(self.d, a + 12 + 4*k) for k in range(n)]
            for r in refs:
                if r & 3 == 1:
                    t = r - 1
                    if t not in objs: self.err('dangling pointer %#x in object at %#x' % (t, a))
        # frames: check map slot counts
        for a, (size, flags) in objs.items():
            if flags & 0x03 == 0x03:   # frame
                m = u32(self.d, a + 8)
                if m & 3 != 1: self.err('frame at %#x has non-pointer map' % a); continue
                tags = self.map_tags(m - 1)
                n = (size - 12) // 4
                if tags is not None and len(tags) != n:
                    self.err('frame at %#x: %d slots but map has %d tags %s' % (a, n, len(tags), tags))

    def map_tags(self, a, depth=0):
        if a not in self.objs or depth > 20: return None
        size, flags = self.objs[a]
        n = (size - 12) // 4
        sup = u32(self.d, a + 12)
        tags = []
        if sup & 3 == 1: tags = self.map_tags(sup - 1, depth + 1) or []
        for k in range(1, n):
            tags.append(self.sym(u32(self.d, a + 12 + 4*k)))
        return tags

    def sym(self, r):
        if r & 3 != 1: return '<%#x>' % r
        a = r - 1
        if a not in self.objs: return '<bad %#x>' % r
        size, _ = self.objs[a]
        return self.d[a+16:a+size].split(b'\0')[0].decode('latin1')

    def fmt(self, r, depth, seen=()):
        tag = r & 3
        if tag == 0: v = r >> 2; return str(v - (1 << 30) if v & (1 << 29) else v)
        if tag == 2:
            if r == 2: return 'nil'
            if r == 0x1a: return 'true'
            if r == 0x55552: return '<kSymbolClass>'
            if r == 0x32: return '<CodeBlock>'
            if r & 0xf == 6 and (r >> 4) <= 0xffff: return repr(chr(r >> 4))
            self.err('suspicious immediate %#x' % r)
            return '<imm %#x>' % r
        if tag == 3: return '@%d' % (r >> 2)
        a = r - 1
        if a not in self.objs: return '<BAD %#x>' % r
        if depth <= 0 or a in seen: return '…'
        size, flags = self.objs[a]
        cls = u32(self.d, a + 8)
        seen = seen + (a,)
        if flags & 0x03 == 0x03:
            tags = self.map_tags(cls - 1) or []
            vals = [u32(self.d, a + 12 + 4*k) for k in range((size-12)//4)]
            return '{' + ', '.join('%s: %s' % (t, self.fmt(v, depth-1, seen)) for t, v in zip(tags, vals)) + '}'
        if flags & 0x01:
            vals = [u32(self.d, a + 12 + 4*k) for k in range((size-12)//4)]
            c = '' if cls == 2 else self.fmt(cls, 1) + ': '
            return '[' + c + ', '.join(self.fmt(v, depth-1, seen) for v in vals) + ']'
        body = self.d[a+12:a+size]
        if cls == 0x55552: return "'" + body[4:].split(b'\0')[0].decode('latin1')
        cname = self.fmt(cls, 1)
        if cname.startswith("'string"):
            try: return '"' + body.decode('utf-16-be').rstrip('\0') + '"'
            except Exception: return '<bad string>'
        return '<binary %s, %d bytes>' % (cname, len(body))

if __name__ == '__main__':
    path = sys.argv[1]; depth = 6
    if '--depth' in sys.argv: depth = int(sys.argv[sys.argv.index('--depth') + 1])
    p = Pkg(open(path, 'rb').read())
    print('%s id=%s flags=%#x version=%d size=%d dirsize=%d parts=%d' % (p.sig, p.id, p.flags, p.version, p.size, p.dirsize, p.nparts))
    print('name=%r copyright=%r' % (p.name, p.copyright))
    for i, part in enumerate(p.parts):
        print('part %d: type=%s flags=%#x offset=%d size=%d info=%r' % (i, part['type'], part['flags'], part['offset'], part['size'], part['info']))
        if part['flags'] & 0x3 == 1:
            p.walk_part(i)
            print('  %d objects, %d-byte alignment' % (len(p.objs), p.align))
            if '--dump' in sys.argv:
                root = p.start
                print('  ' + p.fmt(u32(p.d, root + 12), depth))
    print('ERRORS:' if p.errors else 'OK: no structural errors')
    for e in p.errors[:40]: print('  ' + e)
    sys.exit(1 if p.errors else 0)
