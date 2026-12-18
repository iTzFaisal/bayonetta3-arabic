"""PlatinumGames DAT container (little-endian, Switch).

Header: 'DAT\\0', u32 count, u32 offsets_tbl, u32 ext_tbl, u32 names_tbl, u32 sizes_tbl, u32 hashmap, u32 0.
names_tbl starts with u32 name_len (incl. NUL), then fixed-width names.
"""
import struct, sys


class Dat:
    def __init__(s, data):
        s.data = data
        assert data[:4] == b'DAT\0', data[:4]
        s.count, s.o_off, s.o_ext, s.o_name, s.o_size, s.o_hash, s.o_unk = struct.unpack_from('<7I', data, 4)
        n = s.count
        s.offsets = list(struct.unpack_from(f'<{n}I', data, s.o_off))
        s.sizes = list(struct.unpack_from(f'<{n}I', data, s.o_size))
        s.exts = [data[s.o_ext + 4 * i:s.o_ext + 4 * i + 4].split(b'\0')[0].decode() for i in range(n)]
        w = struct.unpack_from('<I', data, s.o_name)[0]
        s.name_w = w
        s.names = [data[s.o_name + 4 + w * i:s.o_name + 4 + w * (i + 1)].split(b'\0')[0].decode() for i in range(n)]

    def files(s):
        return {nm: s.data[o:o + z] for nm, o, z in zip(s.names, s.offsets, s.sizes)}

    def get(s, name):
        i = s.names.index(name)
        return s.data[s.offsets[i]:s.offsets[i] + s.sizes[i]]

    def build(s, repl):
        """repl: {member name: new bytes}. Members keep their order; data after a changed member moves by a
        multiple of 0x2000 so every original alignment is preserved. Unchanged input -> identical output."""
        out = bytearray(s.data[:min(s.offsets)])
        shift = 0
        order = sorted(range(s.count), key=lambda i: s.offsets[i])
        offs, sizes = list(s.offsets), list(s.sizes)
        end_prev = None
        for i in order:
            o = s.offsets[i] + shift
            new = repl.get(s.names[i])
            # gap between previous member end and this member start (original padding bytes)
            if end_prev is not None and o < len(out):
                extra = -(-(len(out) - o) // 0x2000) * 0x2000
                shift += extra; o += extra
            out += b'\0' * (o - len(out)) if o > len(out) else b''
            body = new if new is not None else s.data[s.offsets[i]:s.offsets[i] + s.sizes[i]]
            if new is None and end_prev is not None:
                pass
            offs[i] = o; sizes[i] = len(body)
            out += body
            end_prev = len(out)
        # original trailing bytes after the last member
        last = order[-1]
        tail = s.data[s.offsets[last] + s.sizes[last]:]
        if repl.get(s.names[last]) is None:
            out += tail
        else:
            out += b'\0' * ((-len(out)) % 0x10)
        struct.pack_into(f'<{s.count}I', out, s.o_off, *offs)
        struct.pack_into(f'<{s.count}I', out, s.o_size, *sizes)
        return bytes(out)


if __name__ == '__main__':
    for p in sys.argv[1:]:
        d = Dat(open(p, 'rb').read())
        print(p, d.count, hex(d.o_off), hex(d.o_ext), hex(d.o_name), hex(d.o_size), hex(d.o_hash), d.o_unk)
        for nm, o, z in zip(d.names, d.offsets, d.sizes):
            print(f'   {nm:32s} {o:#10x} {z:9d}  {d.data[o:o+8]}')
