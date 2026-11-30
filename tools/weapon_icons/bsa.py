"""Minimal reader for Fallout 3 / New Vegas BSA archives (version 104)."""
import struct, zlib, sys

class BSA:
    def __init__(self, path):
        self.path = path
        self.files = {}  # lower-case path -> (offset, size, compressed)
        with open(path, 'rb') as f:
            magic, ver, foff, aflags, nfold, nfile, tfold, tfile, fflags, _ = struct.unpack('<4sIIIIIIIHH', f.read(36))
            assert magic == b'BSA\0' and ver == 104, (magic, ver)
            self.aflags = aflags
            folders = [struct.unpack('<QII', f.read(16)) for _ in range(nfold)]
            recs = []
            for h, count, off in folders:
                name = ''
                if aflags & 1:
                    n = f.read(1)[0]
                    name = f.read(n)[:-1].decode('cp1252')
                for _ in range(count):
                    fh, size, off2 = struct.unpack('<QII', f.read(16))
                    recs.append((name, size, off2))
            names = f.read(tfile).split(b'\0')
            for (folder, size, off), n in zip(recs, names):
                comp = bool(aflags & 4) ^ bool(size & 0x40000000)
                p = (folder + '\\' + n.decode('cp1252')).lower()
                self.files[p] = (off, size & 0x3FFFFFFF, comp)

    def read(self, p):
        off, size, comp = self.files[p.lower().replace('/', '\\')]
        with open(self.path, 'rb') as f:
            f.seek(off)
            data = f.read(size)
        if self.aflags & 0x100:  # embedded file name
            n = data[0]
            data = data[1 + n:]
        if comp:
            data = zlib.decompress(data[4:])
        return data

if __name__ == '__main__':
    b = BSA(sys.argv[1])
    pat = sys.argv[2].lower() if len(sys.argv) > 2 else ''
    for p in sorted(b.files):
        if pat in p:
            print(p)
