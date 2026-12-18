"""PlatinumGames MCD message file (Bayonetta 2 Switch; same family as NieR:Automata / Bayonetta 3).

header  {u32 offset, u32 count} x 5: messages, symbols, glyphs, fonts, events
message (16)   u32 paragraphs offset, u32 paragraph count, u32 seq, u32 event hash
paragraph (20) u32 lines offset, u32 line count, u32 a, u32 b, u32 font id
line (24)      u32 text offset, u32 pad, u32 units, u32 units2, f32 below, f32 horizontal
text           u16 pairs (symbol index, i16 kerning after it); 0x8001 <width> = space; 0x8000 = end
symbol (8)     u16 font id, u16 char, u32 glyph index
glyph (40)     u32 texture hash, f32 u0 v0 u1 v1, f32 width height above below horizontal
font (20)      u32 id, f32 width height below horizontal
event (40)     u32 hash, u32 message index, char name[32]

File order: header, texts, messages, paragraphs, lines, symbols, glyphs, fonts, events.
"""
import struct, sys, zlib
from dataclasses import dataclass, field


@dataclass
class Line:
    units: list            # raw u16 list incl. terminator 0x8000
    pad: int = 0
    n2: int = 0
    below: float = 0.0
    horiz: float = 0.0
    raw_n2: bool = True


@dataclass
class Para:
    lines: list
    a: int
    b: int
    font: int


@dataclass
class Msg:
    paras: list
    seq: int
    ev: int


@dataclass
class Mcd:
    msgs: list
    symbols: list      # (font, char, glyph)
    glyphs: list       # tuples (tex, u0, v0, u1, v1, w, h, above, below, horiz) raw bytes kept
    fonts: list        # raw tuples
    events: list       # (hash, idx, name bytes 32)
    layout: dict = field(default_factory=dict)


def parse(b):
    mo, mc, so, sc, go, gc, fo, fc, eo, ec = struct.unpack_from('<10I', b, 0)
    msgs = []
    first_text = None
    for i in range(mc):
        po, pc, seq, ev = struct.unpack_from('<4I', b, mo + 16 * i)
        paras = []
        for j in range(pc):
            lo, lc, a, bb, font = struct.unpack_from('<5I', b, po + 20 * j)
            lines = []
            for k in range(lc):
                to, pad, n1, n2, below, horiz = struct.unpack_from('<4I2f', b, lo + 24 * k)
                units = list(struct.unpack_from(f'<{n1}H', b, to))
                lines.append(Line(units, pad, n2, below, horiz))
            paras.append(Para(lines, a, bb, font))
        msgs.append(Msg(paras, seq, ev))
    syms = [struct.unpack_from('<HHI', b, so + 8 * i) for i in range(sc)]
    glyphs = [struct.unpack_from('<I9f', b, go + 40 * i) for i in range(gc)]
    fonts = [struct.unpack_from('<I4f', b, fo + 20 * i) for i in range(fc)]
    events = [(*struct.unpack_from('<II', b, eo + 40 * i), b[eo + 40 * i + 8:eo + 40 * i + 40]) for i in range(ec)]
    return Mcd(msgs, syms, glyphs, fonts, events)


def build(m):
    out = bytearray(40)
    # texts
    for msg in m.msgs:
        for p in msg.paras:
            for l in p.lines:
                l._off = len(out)
                out += struct.pack(f'<{len(l.units)}H', *l.units)
    pad = 4 - len(out) % 4
    out += b'\0' * pad
    # messages, paragraphs, lines
    mo = len(out)
    out += b'\0' * (16 * len(m.msgs)) + b'\0' * 4
    pos = []
    for msg in m.msgs:
        pos.append(len(out))
        out += b'\0' * (20 * len(msg.paras))
    out += b'\0' * 4
    los = []
    for msg in m.msgs:
        for p in msg.paras:
            los.append(len(out))
            for l in p.lines:
                n = len(l.units)
                n2 = l.n2 if l.raw_n2 else n
                out += struct.pack('<4I2f', l._off, l.pad, n, n2, l.below, l.horiz)
    out += b'\0' * 4
    k = 0
    for i, msg in enumerate(m.msgs):
        struct.pack_into('<4I', out, mo + 16 * i, pos[i], len(msg.paras), msg.seq, msg.ev)
        for j, p in enumerate(msg.paras):
            struct.pack_into('<5I', out, pos[i] + 20 * j, los[k], len(p.lines), p.a, p.b, p.font)
            k += 1
    so = len(out)
    for s in m.symbols:
        out += struct.pack('<HHI', *s)
    out += b'\0' * 4
    go = len(out)
    for g in m.glyphs:
        out += struct.pack('<I9f', *g)
    out += b'\0' * 4
    fo = len(out)
    for f in m.fonts:
        out += struct.pack('<I4f', *f)
    out += b'\0' * 4
    eo = len(out)
    for h, idx, nm in m.events:
        out += struct.pack('<II', h, idx) + nm
    struct.pack_into('<10I', out, 0, mo, len(m.msgs), so, len(m.symbols), go, len(m.glyphs),
                     fo, len(m.fonts), eo, len(m.events))
    return bytes(out)


def ev_hash(name):
    return zlib.crc32(name.lower().encode()) & 0x7fffffff


if __name__ == '__main__':
    sys.path.insert(0, 'tools')
    from dat import Dat
    import glob
    bad = 0; n = 0
    for p in sys.argv[1:] or sorted(glob.glob('work/x/**/*.dat', recursive=True)):
        d = Dat(open(p, 'rb').read())
        for nm in d.names:
            if nm.endswith('.mcd'):
                b = d.get(nm)
                r = build(parse(b))
                n += 1
                if r != b:
                    bad += 1
                    i = next((i for i in range(min(len(r), len(b))) if r[i] != b[i]), None)
                    print('MISMATCH', p, nm, len(b), len(r), i)
    print(n, 'mcd', bad, 'mismatch')
