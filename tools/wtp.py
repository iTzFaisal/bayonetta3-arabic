"""Write a new single-texture BC3 BNTX (.wtp) of any size, using the file's own BNTX as the header template,
and patch the matching .wta (texture size)."""
import struct
import numpy as np
import etcpak
import bntx


def gob_layout(W, H):
    wb, hb, bpp = (W + 3) // 4, (H + 3) // 4, 16
    bhl = 4
    while bhl > 0 and hb <= (8 << bhl) // 2:
        bhl -= 1
    bh = 1 << bhl
    gw = (wb * bpp + 63) // 64
    rows = -(-hb // (8 * bh))
    size = gw * rows * bh * 512
    return wb, hb, bpp, bhl, size


def encode(rgba):
    H, W = rgba.shape[:2]
    return etcpak.compress_bc3(np.ascontiguousarray(rgba).tobytes(), W, H)


def make(orig, rgba, check_fmt=True):
    """orig: original BNTX bytes (1 texture, BC3, 1 mip, data at 0x1000); rgba: (H, W, 4) uint8 -> new BNTX bytes.
    check_fmt=False: the caller already patched the format field to BC3 (e.g. converting an ASTC texture)."""
    t = bntx.Tex(orig, 0)
    assert (t.fmt == 0x1c01 or not check_fmt) and t.mips == 1 and t.dp == 0x1000, (hex(t.fmt), t.mips, hex(t.dp))
    H, W = rgba.shape[:2]
    assert W % 4 == 0 and H % 4 == 0
    wb, hb, bpp, bhl, S = gob_layout(W, H)
    S = (S + 0x1ff) & ~0x1ff
    lin = np.frombuffer(encode(rgba), np.uint8).reshape(hb, wb, bpp)
    surf = np.zeros(S, np.uint8)
    off = bntx.swz(wb, hb, bpp, bhl)
    surf[off[..., None] + np.arange(bpp)] = lin
    rlt_old, fsz = struct.unpack_from('<II', orig, 0x18)
    out = bytearray(orig[:0x1000]) + surf.tobytes() + bytearray(orig[rlt_old:fsz])
    rlt = 0x1000 + S
    struct.pack_into('<II', out, 0x18, rlt, rlt + (fsz - rlt_old))
    assert out[0xff0:0xff4] == b'BRTD'
    struct.pack_into('<Q', out, 0xff8, S + 0x10)
    bi = t.bi
    struct.pack_into('<ii', out, bi + 0x24, W, H)
    struct.pack_into('<i', out, bi + 0x34, bhl)
    struct.pack_into('<I', out, bi + 0x50, S)
    assert out[rlt:rlt + 4] == b'_RLT'
    struct.pack_into('<I', out, rlt + 4, rlt)
    assert struct.unpack_from('<I', out, rlt + 0x30)[0] == 0xff0
    struct.pack_into('<I', out, rlt + 0x34, S + 0x10)
    return bytes(out)


def patch_wta(wta, size):
    b = bytearray(wta)
    assert b[:4] == b'WTB\0' and struct.unpack_from('<I', b, 8)[0] == 1
    so = struct.unpack_from('<I', b, 0x10)[0]
    struct.pack_into('<I', b, so, size)
    return bytes(b)


def pad16(b):
    return b + b'\0' * ((-len(b)) % 16)
