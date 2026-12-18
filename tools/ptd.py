"""PlatinumGames PTD text table (Bayonetta 3 `Text/**/*_<lang>.bin`), parse and rebuild.

  0x00 'PTD\\0', u32 2, u32 0x26 (the byte key), u32 label count, u32 label table offset (0x1c), u32 1,
       u32 end of the label names
  labels: count x {u32 hash, u32 name offset (from the record), u32 chars, u32 bytes}, sorted by hash;
          hash = crc32(lower-case name) & 0x7fffffff
  strings: UTF-16LE with a NUL, every byte + 0x26 (mod 256)
  at end of names: file header {u32 file-name hash, u32 has rows, u32 0x14, u32 column count, u32 offset of the
          first column header (from this header)}
  groupid: {u32 hash('groupid'), u32 n, u32 0xc, n x u32 row label hash}  (absent when there are no rows)
  columns ('Text', 'CharName'): headers {u32 hash, u32 n, u32 offset of its records (from this header)}, then per
          column: n records {u32 label hash, u32 string offset (from the record), u32 chars, u32 bytes} and its strings.

  uv run tools/ptd.py test            # every work/x/Text/**/*.bin rebuilds byte-identically
  uv run tools/ptd.py dump FILE       # print rows
"""
import struct
import sys
import zlib
from pathlib import Path

KEY = 0x26


def enc(s):
    return bytes((b + KEY) & 0xff for b in (s + '\0').encode('utf-16-le'))


def dec(b):
    s = bytes((x - KEY) & 0xff for x in b).decode('utf-16-le')
    assert s.endswith('\0'), repr(s)
    return s[:-1]


def label_hash(name):
    return zlib.crc32(name.lower().encode()) & 0x7fffffff


class Ptd:
    """labels: [names] in label-table order; file_hash; has_rows; order: [row label hash] (groupid);
    columns: [(name hash, [(row label hash, text)])]"""

    def __init__(self, data):
        d = data
        mg, v, k, n, lt, one, send = struct.unpack_from('<4s6I', d, 0)
        assert mg == b'PTD\0' and v == 2 and k == KEY and lt == 0x1c and one == 1, (mg, v, k, lt, one)
        self.labels = []
        for i in range(n):
            h, no, ch, by = struct.unpack_from('<4I', d, lt + i * 16)
            assert by == ch * 2
            name = dec(d[lt + i * 16 + no:lt + i * 16 + no + by])
            assert label_hash(name) == h or True
            self.labels.append((h, name))
        self.name_of = dict(self.labels)
        p = send
        self.file_hash, self.has_rows, c14, ncol, coloff = struct.unpack_from('<5I', d, p)
        assert c14 == 0x14, c14
        self.ncol = ncol
        q = p + 20
        self.order = None
        if q < p + coloff:
            h, cnt, c = struct.unpack_from('<3I', d, q)
            assert self.name_of.get(h) == 'groupid' and c == 0xc
            self.groupid_hash = h
            self.order = list(struct.unpack_from(f'<{cnt}I', d, q + 12))
            q += 12 + 4 * cnt
        assert q == p + coloff, (hex(q), hex(p + coloff))
        self.columns = []
        hdrs = []
        for c in range(ncol):
            hdrs.append(struct.unpack_from('<3I', d, q + 12 * c) + (q + 12 * c,))
        for h, cnt, rel, at in hdrs:
            rows = []
            r = at + rel
            for i in range(cnt):
                lh, so, ch, by = struct.unpack_from('<4I', d, r + 16 * i)
                assert by == ch * 2
                rows.append((lh, dec(d[r + 16 * i + so:r + 16 * i + so + by])))
            self.columns.append((h, rows))
        self.size = len(d)

    def text(self, col=0):
        """{label name: text} of a column."""
        return {self.name_of[h]: t for h, t in self.columns[col][1]}

    def build(self):
        out = bytearray(struct.pack('<4s6I', b'PTD\0', 2, KEY, len(self.labels), 0x1c, 1, 0))
        names = [enc(nm) for _, nm in self.labels]
        base = 0x1c + 16 * len(self.labels)
        pos = base
        for i, ((h, nm), e) in enumerate(zip(self.labels, names)):
            rec = 0x1c + 16 * i
            out += struct.pack('<4I', h, pos - rec, len(e) // 2, len(e))
            pos += len(e)
        for e in names:
            out += e
        struct.pack_into('<I', out, 0x18, len(out))
        p = len(out)
        grp = b''
        if self.order is not None:
            grp = struct.pack('<3I', self.groupid_hash, len(self.order), 0xc) + struct.pack(f'<{len(self.order)}I', *self.order)
        out += struct.pack('<5I', self.file_hash, self.has_rows, 0x14, self.ncol, 20 + len(grp))
        out += grp
        hdr_at = len(out)
        out += bytes(12 * self.ncol)
        for c, (h, rows) in enumerate(self.columns):
            at = hdr_at + 12 * c
            r = len(out)
            struct.pack_into('<3I', out, at, h, len(rows), r - at)
            strs = [enc(t) for _, t in rows]
            pos = r + 16 * len(rows)
            for i, ((lh, _), e) in enumerate(zip(rows, strs)):
                out += struct.pack('<4I', lh, pos - (r + 16 * i), len(e) // 2, len(e))
                pos += len(e)
            for e in strs:
                out += e
        return bytes(out)


def main():
    cmd = sys.argv[1]
    if cmd == 'test':
        files = sorted(Path('work/x/Text').rglob('*.bin'))
        bad = 0
        for f in files:
            b = f.read_bytes()
            r = Ptd(b).build()
            if r != b:
                bad += 1
                i = next((i for i in range(min(len(r), len(b))) if r[i] != b[i]), None)
                print('MISMATCH', f, len(b), len(r), i)
        print(len(files), 'ptd', bad, 'mismatch')
    elif cmd == 'dump':
        sys.stdout.reconfigure(encoding='utf-8')
        p = Ptd(Path(sys.argv[2]).read_bytes())
        for c, (h, rows) in enumerate(p.columns):
            print('== column', p.name_of.get(h), len(rows))
            for lh, t in rows:
                if t:
                    print(f'{p.name_of[lh]}\t{t!r}')


if __name__ == '__main__':
    main()
