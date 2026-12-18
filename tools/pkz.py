"""PlatinumGames PKZ archive (Bayonetta 3): read, extract, rebuild.

Layout (little endian):
  0x00 'pkzl', u32 version 0x20000, u64 file size, u32 count, u32 entry offset (0x20), u32 string table size,
  u32 alignment (0x1000)
  entries @0x20, 32 bytes each: u32 name off, u32 compression-name off (both into the string table),
                                u64 size, u64 data offset, u64 stored size
  string table right after the entries: compression names first ("None", "OodleKraken"), then paths.
  Data: each entry at a 0x40-aligned offset (Text) / 0x40 aligned; first data aligned after the string table.

  uv run tools/pkz.py list work/rom/Text_000.pkz
  uv run tools/pkz.py extract work/rom/Text_000.pkz work/x [REGEX]
  uv run tools/pkz.py test work/rom/Text_000.pkz      # parse -> rebuild -> byte-identical
"""
import re
import struct
import sys
from pathlib import Path


class Entry:
    __slots__ = ('name', 'comp', 'size', 'offset', 'csize', 'raw')

    def __init__(self, name, comp, size, offset, csize, raw=None):
        self.name, self.comp, self.size, self.offset, self.csize, self.raw = name, comp, size, offset, csize, raw


def _cstr(b, o):
    return b[o:b.index(b'\0', o)].decode()


class Pkz:
    def __init__(self, path):
        self.path = Path(path)
        self.f = open(path, 'rb')
        hdr = self.f.read(0x20)
        magic, self.version, self.fsize, n, eoff, ssize, self.align = struct.unpack_from('<4sIQIIII', hdr)
        assert magic == b'pkzl', magic
        self.f.seek(eoff)
        ent = self.f.read(n * 32)
        self.strtab = self.f.read(ssize)
        self.entries = []
        for i in range(n):
            no, co, size, off, cs = struct.unpack_from('<IIQQQ', ent, i * 32)
            self.entries.append(Entry(_cstr(self.strtab, no), _cstr(self.strtab, co), size, off, cs))
        self.by_name = {e.name: e for e in self.entries}

    def stored(self, e):
        self.f.seek(e.offset)
        return self.f.read(e.csize)

    def read(self, name):
        e = self.by_name[name] if isinstance(name, str) else name
        raw = self.stored(e)
        if e.comp == 'None':
            return raw
        if e.comp == 'OodleKraken':
            import ooz
            out = ooz.decompress(raw, e.size)
            assert len(out) == e.size, (e.name, len(out), e.size)
            return bytes(out)
        raise NotImplementedError(e.comp)


def build(pkz, replace, out_path):
    """Write `pkz` to out_path with `replace` = {name: new bytes} stored uncompressed ('None').
    Unchanged entries are copied in their stored (compressed) form, keeping the original order and alignment
    rules. With replace={} the output is byte-identical to the input."""
    ents = pkz.entries
    comps = []
    for e in ents:  # compression names in first-use order, like the originals
        c = 'None' if e.name in replace else e.comp
        if c not in comps:
            comps.append(c)
    # keep the original compression-name order when it is still valid
    orig = []
    o = 0
    while o < len(pkz.strtab) and pkz.strtab[o]:
        s = _cstr(pkz.strtab, o)
        if s in ('None', 'OodleKraken', 'ZStandard'):
            orig.append((o, s))
            o += (len(s) + 1 + 7) & ~7
        else:
            break
    names = [c for _, c in orig]
    for c in comps:
        if c not in names:
            names.append(c)
    strtab = bytearray()
    off = {}
    for s in names:
        off[s] = len(strtab)
        strtab += s.encode() + b'\0'
        strtab += bytes(-len(strtab) % 8)
    name_off = {}
    for e in ents:
        name_off[e.name] = len(strtab)
        strtab += e.name.encode() + b'\0'
        strtab += bytes(-len(strtab) % 8)
    if not replace:
        assert bytes(strtab) == pkz.strtab[:len(strtab)], 'string table layout differs'
        strtab = bytearray(pkz.strtab)
    # data placement: same gaps/alignment scheme as the original (first entry offset is kept, then 0x40)
    first = min(e.offset for e in ents)
    pos = max(first, (0x20 + len(ents) * 32 + len(strtab) + 0x3f) & ~0x3f)
    table = bytearray()
    blobs = []
    for e in sorted(ents, key=lambda e: e.offset):
        if e.name in replace:
            data, size, comp = replace[e.name], len(replace[e.name]), 'None'
        else:
            data, size, comp = pkz.stored(e), e.size, e.comp
        pos = (pos + 0x3f) & ~0x3f
        blobs.append((e.name, pos, data, size, comp))
        pos += len(data)
    place = {b[0]: b for b in blobs}
    for e in ents:
        _, p, data, size, comp = place[e.name]
        table += struct.pack('<IIQQQ', name_off[e.name], off[comp], size, p, len(data))
    end = (pos + 0x3f) & ~0x3f
    out = bytearray(end)
    struct.pack_into('<4sIQIIII', out, 0, b'pkzl', pkz.version, end, len(ents), 0x20, len(strtab), pkz.align)
    out[0x20:0x20 + len(table)] = table
    out[0x20 + len(table):0x20 + len(table) + len(strtab)] = strtab
    for _, p, data, _, _ in blobs:
        out[p:p + len(data)] = data
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(out)
    return out


def write_new(files, out_path):
    """New archive holding only `files` = {name: bytes}, all stored uncompressed ('None').
    The game opens every .pkz in the RomFS root; an entry here overrides the same name in the game's archives."""
    names = sorted(files)
    strtab = bytearray(b'None\0')
    strtab += bytes(-len(strtab) % 8)
    noff = {}
    for n in names:
        noff[n] = len(strtab)
        strtab += n.encode() + b'\0'
        strtab += bytes(-len(strtab) % 8)
    pos = (0x20 + 32 * len(names) + len(strtab) + 0xfff) & ~0xfff
    table = bytearray()
    place = []
    for n in names:
        pos = (pos + 0x3f) & ~0x3f
        table += struct.pack('<IIQQQ', noff[n], 0, len(files[n]), pos, len(files[n]))
        place.append((pos, files[n]))
        pos += len(files[n])
    end = (pos + 0x3f) & ~0x3f
    out = bytearray(end)
    struct.pack_into('<4sIQIIII', out, 0, b'pkzl', 0x20000, end, len(names), 0x20, len(strtab), 0x1000)
    out[0x20:0x20 + len(table)] = table
    out[0x20 + len(table):0x20 + len(table) + len(strtab)] = strtab
    for p, data in place:
        out[p:p + len(data)] = data
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    Path(out_path).write_bytes(out)


def main():
    cmd, path = sys.argv[1], sys.argv[2]
    p = Pkz(path)
    if cmd == 'list':
        for e in p.entries:
            print(f'{e.size:10d} {e.csize:10d} {e.comp:12s} {e.name}')
    elif cmd == 'extract':
        dst = Path(sys.argv[3])
        rx = re.compile(sys.argv[4]) if len(sys.argv) > 4 else None
        n = 0
        for e in p.entries:
            if rx and not rx.search(e.name):
                continue
            t = dst / e.name
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(p.read(e))
            n += 1
        print(f'extracted {n} files to {dst}')
    elif cmd == 'test':
        import tempfile, os
        tmp = Path(tempfile.gettempdir()) / 'pkz_test.bin'
        out = build(p, {}, tmp)
        orig = Path(path).read_bytes()
        same = bytes(out) == orig
        if not same:
            diff = next(i for i in range(min(len(out), len(orig))) if out[i] != orig[i]) if len(out) == len(orig) else None
            print('DIFFERENT', len(out), len(orig), 'first diff', diff)
        else:
            print('identical', len(out))
        os.remove(tmp)


if __name__ == '__main__':
    main()
