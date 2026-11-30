import struct, sys, zlib, os
src, out, filt = sys.argv[1], sys.argv[2], sys.argv[3].lower()
d = open(src, 'rb').read()
magic, ver, off, aflags, nfold, nfile, lfold, lfile, fflags = struct.unpack_from('<4sIIIIIIII', d, 0)
print('ver', ver, 'flags', hex(aflags), 'folders', nfold, 'files', nfile)
p = off
folders = []
for i in range(nfold):
    h, cnt, o = struct.unpack_from('<QII', d, p); p += 16
    folders.append(cnt)
recs = []
for cnt in folders:
    n = d[p]; name = d[p+1:p+1+n-1].decode('cp1252'); p += 1 + n
    for j in range(cnt):
        h, size, o = struct.unpack_from('<QII', d, p); p += 16
        recs.append([name, size, o])
names = d[p:p+lfile].split(b'\0')
for r, nm in zip(recs, names):
    r.append(nm.decode('cp1252'))
defcomp = bool(aflags & 4)
for folder, size, o, nm in recs:
    full = (folder + '\\' + nm).lower()
    if filt == 'list':
        print(full, size & 0x3fffffff); continue
    if filt not in full: continue
    comp = defcomp ^ bool(size & 0x40000000)
    size &= 0x3fffffff
    q = o
    if aflags & 0x100:
        n = d[q]; q += 1 + n; size -= 1 + n
    raw = d[q:q+size]
    if comp:
        osz = struct.unpack_from('<I', raw, 0)[0]
        try:
            raw = zlib.decompress(raw[4:])
        except Exception as e:
            print('skip', full, e); continue
    dst = os.path.join(out, full.replace('\\', '/'))
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    open(dst, 'wb').write(raw)
    print('wrote', dst, len(raw))
