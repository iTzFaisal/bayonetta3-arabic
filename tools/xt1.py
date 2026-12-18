"""Bayonetta 3 textures: WTB/WTA header (in the .dat) + XT1 records, pixel data in the .wtp (in the .dtt).

WTA ('WTB\\0', u32 3, u32 count, then offsets: u32 data offsets @+0x0c table, sizes, flags, hashes, XT1 info):
  0x00 'WTB\\0', u32 version 3, u32 count, u32 off_offsets, u32 off_sizes, u32 off_flags, u32 off_hashes, u32 off_info
  offsets: u32 offset of each texture in the .wtp; sizes: u32 byte size; flags: u32 (0x60000020); hashes: u32;
  info: XT1 records of 0x38 bytes:
    'XT1\\0', u8 1, u8 1, u8 0, u8 1, u64 size, u32 header size 0x38, u32 mips, u32 type (1 = 2D),
    u32 format, u32 width, u32 height, u32 depth, u32 ?, u32 block-height log2, u32 0x10007
  formats seen: 0x44 BC3, 0x79 ASTC 4x4 (sRGB?), 0x7d ASTC 8x8 ...

Texture data is block-linear (Tegra GOBs) like BNTX; bntx.swz gives the swizzle map.
"""
import struct
import numpy as np
import texture2ddecoder as td
from bntx import swz

FMT = {0x44: ('BC3', 4, 4, 16), 0x42: ('BC1', 4, 4, 8), 0x43: ('BC2', 4, 4, 16), 0x45: ('BC4', 4, 4, 8),
       0x46: ('BC5', 4, 4, 16), 0x49: ('BC7', 4, 4, 16), 0x25: ('RGBA8', 1, 1, 4), 0x26: ('RGBA8', 1, 1, 4),
       0x79: ('ASTC', 4, 4, 16), 0x80: ('ASTC', 4, 4, 16), 0x7d: ('ASTC', 8, 8, 16), 0x87: ('ASTC', 8, 8, 16)}


class Info:
    def __init__(self, b, o):
        assert b[o:o + 4] == b'XT1\0', b[o:o + 4]
        self.o = o
        # +0x14 u16 mips (the other half is junk in some files), +0x2c u32 flags (0 / 0x20),
        # +0x30 u8 block-height log2, u8 (4 or 3), u16 0; +0x34 0x10007
        (self.size, self.hsize, self.mips, _, self.type, self.fmt, self.w, self.h, self.d, self.unk, self.bhl,
         self.bhl2, _, self.tail) = struct.unpack_from('<QIHHIIIIIIBBHI', b, o + 8)


class Wta:
    def __init__(self, b):
        self.b = bytearray(b)
        assert b[:4] == b'WTB\0'
        self.ver, self.n, oo, osz, ofl, oh, oi = struct.unpack_from('<7I', b, 4)
        self.offs = list(struct.unpack_from(f'<{self.n}I', b, oo))
        self.sizes = list(struct.unpack_from(f'<{self.n}I', b, osz))
        self.flags = list(struct.unpack_from(f'<{self.n}I', b, ofl))
        self.hashes = list(struct.unpack_from(f'<{self.n}I', b, oh))
        self.info = [Info(b, oi + 0x38 * i) for i in range(self.n)]
        self.tab = (oo, osz, ofl, oh, oi)


def _fmt(info):
    if info.fmt not in FMT:
        raise NotImplementedError(f'XT1 format {info.fmt:#x}')
    return FMT[info.fmt]


def decode(info, data):
    """-> RGBA uint8 array (h, w, 4) of mip 0."""
    name, bw, bh, bpp = _fmt(info)
    wb, hb = (info.w + bw - 1) // bw, (info.h + bh - 1) // bh
    m = swz(wb, hb, bpp, info.bhl)
    raw = np.frombuffer(data, np.uint8)
    lin = np.empty(wb * hb * bpp, np.uint8)
    idx = (m.reshape(-1)[:, None] + np.arange(bpp)).reshape(-1)
    lin[:] = raw[idx]
    lin = lin.tobytes()
    if name == 'BC3':
        out = td.decode_bc3(lin, wb * 4, hb * 4)
    elif name == 'BC1':
        out = td.decode_bc1(lin, wb * 4, hb * 4)
    elif name == 'BC7':
        out = td.decode_bc7(lin, wb * 4, hb * 4)
    elif name == 'BC4':
        out = td.decode_bc4(lin, wb * 4, hb * 4)
    elif name == 'BC5':
        out = td.decode_bc5(lin, wb * 4, hb * 4)
    elif name == 'ASTC':
        out = td.decode_astc(lin, wb * bw, hb * bh, bw, bh)
    elif name == 'RGBA8':
        return np.frombuffer(lin, np.uint8).reshape(hb, wb, 4)[:info.h, :info.w].copy()
    a = np.frombuffer(out, np.uint8).reshape(hb * bh, wb * bw, 4)[:info.h, :info.w]
    return a[..., [2, 1, 0, 3]].copy()  # BGRA -> RGBA


def swizzle_blocks(info, lin_blocks):
    """linear block bytes (hb*wb*bpp) -> block-linear bytes of info.size."""
    name, bw, bh, bpp = _fmt(info)
    wb, hb = (info.w + bw - 1) // bw, (info.h + bh - 1) // bh
    m = swz(wb, hb, bpp, info.bhl)
    out = np.zeros(info.size, np.uint8)
    idx = (m.reshape(-1)[:, None] + np.arange(bpp)).reshape(-1)
    out[idx] = np.frombuffer(lin_blocks, np.uint8)
    return out.tobytes()


def gob_layout(W, H, bpp=16, bw=4, bh=4):
    """block height (log2) and byte size the way the originals' plain textures do it (bhl 4, shrunk for short ones)."""
    wb, hb = (W + bw - 1) // bw, (H + bh - 1) // bh
    bhl = 4
    while bhl > 0 and hb <= (8 << bhl) // 2:
        bhl -= 1
    gw = (wb * bpp + 63) // 64
    rows = -(-hb // (8 << bhl))
    return bhl, gw * rows * (1 << bhl) * 512


def make_bc3(wta_bytes, rgba, index=0):
    """New BC3 texture of any size (multiple of 4) for a WTA with one texture -> (new wta bytes, new wtp bytes).
    Patches the XT1 record (size, width, height, flags 0, block height) and the WTA size table."""
    import etcpak
    H, W = rgba.shape[:2]
    assert W % 4 == 0 and H % 4 == 0
    bhl, size = gob_layout(W, H)
    lin = etcpak.compress_bc3(np.ascontiguousarray(rgba).tobytes(), W, H)
    wta = Wta(wta_bytes)
    inf = wta.info[index]
    assert inf.fmt == 0x44
    inf.w, inf.h, inf.bhl, inf.size = W, H, bhl, size
    data = swizzle_blocks(inf, lin)
    b = bytearray(wta_bytes)
    o = inf.o
    struct.pack_into('<Q', b, o + 8, size)
    struct.pack_into('<II', b, o + 0x20, W, H)
    struct.pack_into('<I', b, o + 0x2c, 0)
    b[o + 0x30] = bhl
    b[o + 0x31] = 0
    struct.pack_into('<I', b, wta.tab[1] + 4 * index, size)
    return bytes(b), data


def unswizzle_blocks(info, data):
    name, bw, bh, bpp = _fmt(info)
    wb, hb = (info.w + bw - 1) // bw, (info.h + bh - 1) // bh
    m = swz(wb, hb, bpp, info.bhl)
    idx = (m.reshape(-1)[:, None] + np.arange(bpp)).reshape(-1)
    return np.frombuffer(data, np.uint8)[idx].tobytes()
