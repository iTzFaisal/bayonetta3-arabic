"""PlatinumGames FTB bitmap font (Bayonetta 3 font/font_NN.dat: .ftb + .ktb + .wta; pixels in font_NN.dtt .wtp).

  0x00 'FTB ', u32 3, char[...] GUID string, NUL, 'font_NN' ..., source font name (cp932) at 0x4d
  0x6e i16 x8: (size?, line height?, baseline offset?, 0...) ; 0x7e u16 texture count, u16 0, u16 glyph count,
  u32 texture table offset (0x90), u32 glyph table offset, u32 (= glyph table offset)
  textures: 16 bytes {u16 index, u16 width, u16 height, u16 0, f32 ?, f32 ?} (2048 x 2048 BC3 pages)
  glyphs: 12 bytes {u16 char (UTF-16), u16 texture, u16 width, u16 height, u16 x, u16 y}, sorted by char
  then 144 zero bytes.
"""
import struct


class Ftb:
    def __init__(self, b):
        self.b = bytes(b)
        assert b[:4] == b'FTB '
        self.hdr = list(struct.unpack_from('<8h', b, 0x6e))
        self.ntex, self.z, n, self.toff, self.goff, self.goff2 = struct.unpack_from('<HHHIII', b, 0x7e)
        self.tex = [list(struct.unpack_from('<4H2f', b, self.toff + 16 * i)) for i in range(self.ntex)]
        self.glyphs = [list(struct.unpack_from('<6H', b, self.goff + 12 * i)) for i in range(n)]
        self.tail = b[self.goff + 12 * n:]

    def by_char(self):
        return {g[0]: g for g in self.glyphs}

    def build(self):
        """Rewrite with the current textures and glyphs (glyphs sorted by char)."""
        self.glyphs.sort(key=lambda g: g[0])
        out = bytearray(self.b[:self.toff])
        goff = self.toff + 16 * len(self.tex)
        struct.pack_into('<HHHIII', out, 0x7e, len(self.tex), self.z, len(self.glyphs), self.toff, goff, goff)
        for t in self.tex:
            out += struct.pack('<4H2f', *t)
        for g in self.glyphs:
            out += struct.pack('<6H', *g)
        out += self.tail
        return bytes(out)


if __name__ == '__main__':
    import glob
    for p in sorted(glob.glob('work/x/fontx/*.ftb')):
        b = open(p, 'rb').read()
        r = Ftb(b).build()
        print(p, 'identical' if r == b else f'DIFF {len(b)} {len(r)}')
