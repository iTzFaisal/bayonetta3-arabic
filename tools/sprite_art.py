"""Arabic lettering in the style of an original sprite (from the Bayonetta 1 mod's ui_build.py).

Style(crop) measures the original lettering (fill colour, vertical gradient, outline/glow profile, cap height, line
pitch); compose(text, w, h, style) shapes and draws Arabic to fit w x h in that style. write_texture re-encodes only
the touched 4x4 blocks of a BC1/BC3/RGBA8 texture in place.
"""
import re

import cv2
import etcpak
import numpy as np
from scipy import ndimage

from artext import SS, Font, layout, raster
from bntx import swz


FACE = ("ElMessiri", 600)
SIZE = 0.94  # alef height relative to the Latin cap height
NB = 14  # distance bins outside the stroke (px)


_fonts = {}


def font(px, face=FACE):
    k = (face, round(px * 4) / 4)
    if k not in _fonts:
        _fonts[k] = Font(face[0], face[1], k[1])
    return _fonts[k]


_alef = {}


def alef(face=FACE):
    """height of the isolated alef relative to the em"""
    if face not in _alef:
        r = font(100, face)
        _alef[face] = r.glyph(r.shape("ا", True)[0][0])[2] / SS / 100
    return _alef[face]


ALEF = alef()


# ------------------------------------------------------------------ analysis of the original lettering
class Style:
    def __init__(s, im):
        """im: RGBA crop on transparency"""
        a = im[..., 3].astype(np.float32) / 255
        v = im[..., :3].max(2).astype(np.float32) / 255
        p = a * v
        hi = np.percentile(p[p > 0.1], 92) if (p > 0.1).sum() > 8 else 1.0
        core = p > 0.55 * hi
        s.dark = False
        if core.sum() < 6:
            core = a > 0.5
        s.core = core
        h = im.shape[0]
        rows = core.sum(1).astype(float)
        s.lines = s.split(rows)
        caps, bases = [], []
        for y0, y1 in s.lines:
            r = rows[y0:y1]
            top = y0
            m = np.sort(r)[-max(1, len(r) // 4) :].mean()
            b = y0 + max(i for i in range(len(r)) if r[i] > 0.38 * m) + 1
            # skip accents: the cap line is where density becomes substantial
            t = y0 + min(i for i in range(len(r)) if r[i] > 0.16 * m)
            caps.append(max(4, b - t))
            bases.append(b)
        s.caps, s.bases = caps, bases
        s.cap = float(np.median(caps)) if caps else h * 0.6
        s.pitch = float(np.median(np.diff(bases))) if len(bases) > 1 else s.cap * 1.75
        xs = np.nonzero(a.max(0) > 0.1)[0]
        s.pad = int(np.clip(xs[0] if len(xs) else 2, 1, 4))
        # ---- radial profile outside, vertical gradient inside
        d = ndimage.distance_transform_edt(~core)
        s.prof_a = np.zeros(NB + 1, np.float32)
        s.prof_c = np.zeros((NB + 1, 3), np.float32)
        col = im[..., :3].astype(np.float32)
        inner = ndimage.binary_erosion(core)
        k = inner if inner.sum() > 20 else core
        s.fill = np.median(col[k], 0) if k.any() else np.array([255.0, 255, 255])
        s.fill_a = float(np.median(a[k])) if k.any() else 1.0
        last = s.fill
        for i in range(1, NB + 1):
            m = (d > i - 0.5) & (d <= i + 0.5)
            if m.sum() > 4:
                w = a[m]
                s.prof_a[i] = w.mean()
                if w.sum() > 0.5:
                    last = (col[m] * w[:, None]).sum(0) / w.sum()
            s.prof_c[i] = last
        s.prof_a[0] = s.fill_a
        s.prof_c[0] = s.fill
        s.prof_a = np.minimum.accumulate(s.prof_a)
        s.prof_a[s.prof_a < 0.02] = 0
        # vertical gradient relative to cap height
        g = []
        for (y0, y1), b, c in zip(s.lines, bases, caps):
            for y in range(max(0, b - c), b):
                m = k[y]
                if m.sum() >= 3:
                    g.append(((b - y) / c, np.median(col[y][m], 0)))
        s.grad = None
        if len(g) > 5:
            t = np.array([x[0] for x in g])
            cs = np.array([x[1] for x in g])
            bins = [cs[(t >= q / 5) & (t <= (q + 1) / 5 + 1e-6)].mean(0) if ((t >= q / 5) & (t <= (q + 1) / 5 + 1e-6)).any() else s.fill for q in range(5)]
            if np.ptp(np.array(bins), axis=0).max() > 14:
                s.grad = np.array(bins)

    @staticmethod
    def split(rows):
        on = rows > 0
        L, i, n = [], 0, len(rows)
        while i < n:
            if on[i]:
                j = i
                while j < n and on[j]:
                    j += 1
                L.append([i, j])
                i = j
            else:
                i += 1
        if not L:
            return []
        big = max(b - a for a, b in L)
        # merge accents / dots into the neighbouring line
        out = []
        for a, b in L:
            if out and ((b - a) < 0.42 * big or (out[-1][1] - out[-1][0]) < 0.42 * big) and a - out[-1][1] < 0.45 * big:
                out[-1][1] = b
            else:
                out.append([a, b])
        # a tall block may hold several touching lines
        fin = []
        for a, b in out:
            fin.append((a, b))
        return fin


def paint(cov, st, baseline_of_row, cap, scale=1.0):
    """cov: coverage at SS res -> RGBA float premult-free image at 1x"""
    H, W = cov.shape[0] // SS, cov.shape[1] // SS
    d = ndimage.distance_transform_edt(cov < 0.5) / SS / scale
    x = np.clip(d, 0, NB)
    i = np.arange(NB + 1)
    al = np.interp(x, i, np.r_[st.prof_a[1], st.prof_a[1:]])
    al[d > NB] = 0
    c = np.stack([np.interp(x, i, np.r_[st.prof_c[1, q], st.prof_c[1:, q]]) for q in range(3)], 2)
    if st.grad is not None:
        y = np.arange(H * SS) / SS
        t = np.clip((baseline_of_row(y) - y) / cap, 0, 1) * 5 - 0.5
        f = np.stack([np.interp(t, np.arange(5), st.grad[:, q]) for q in range(3)], 1)[:, None, :]
    else:
        f = st.fill[None, None, :]
    cv = cov[..., None]
    ca = cv * st.fill_a + (1 - cv) * al[..., None]
    rgbp = cv * st.fill_a * f + (1 - cv) * al[..., None] * c
    ca = ca[: H * SS, : W * SS].reshape(H, SS, W, SS).mean((1, 3))
    rgbp = rgbp[: H * SS, : W * SS].reshape(H, SS, W, SS, 3).mean((1, 3))
    rgb = np.where(ca[..., None] > 1e-3, rgbp / np.maximum(ca[..., None], 1e-3), st.prof_c[NB])
    return np.dstack([rgb, ca * 255])


ICON = re.compile(r"\{(\d+),(\d+),(\d+),(\d+)\}")


def compose(text, w, h, st, align="c", px=None, src=None, tight=False, boxfit=False, lines_hint=None, face=FACE, size=SIZE):
    """-> (RGBA uint8 h x w', font px, icons composited)"""
    icons = []

    def rep(m):
        icons.append(tuple(map(int, m.groups())))
        return chr(0xE000 + len(icons) - 1)

    text = ICON.sub(rep, text)
    L = text.split("|")
    n = len(L)
    glow = int(np.nonzero(st.prof_a > 0.04)[0].max()) if (st.prof_a > 0.04).any() else 0
    m = min(max(1, glow), 4)
    ALEF = alef(face)
    px = px or st.cap / ALEF * size
    pitch0 = st.pitch if len(st.bases) > 1 else (h / max(n, 1) if n > 1 else h)
    for _ in range(120):
        f = font(px, face)
        gap = px * 0.12

        def iadv(c):
            r = icons[ord(c) - 0xE000]
            return (r[2] - r[0]) + 2 * gap

        lay = [layout(f, t, icon_adv=iadv) for t in L]
        tw = max(x[1] for x in lay)
        # vertical ink extents
        asc, desc = 0.0, 0.0
        ext = []
        for it, _, _ in lay:
            a = d = 0.0
            for g in it:
                if g[0] == "g":
                    b, l, t = g[1].glyph(g[2])
                    if b.size:
                        a = max(a, t / SS + g[4])
                        d = max(d, (b.shape[0] - t) / SS - g[4])
                else:
                    r = icons[ord(g[1]) - 0xE000]
                    a = max(a, (r[3] - r[1]) * 0.5 + px * ALEF * 0.5)
                    d = max(d, (r[3] - r[1]) * 0.5 - px * ALEF * 0.5)
            ext.append((a, d))
        pitch = max(pitch0 if n > 1 else 0, 0)
        if n > 1:
            avail = h - 2 * min(m, 2) - ext[0][0] - ext[-1][1]
            pitch = min(pitch0, avail / (n - 1))
            okv = pitch >= px * 0.80
        else:
            okv = ext[0][0] + ext[0][1] <= h - 2 * min(m, 2)
        if tw <= w - 2 * min(m, 2) and okv:
            break
        # jump straight to the width that fits when far off (blurred glow layers measure a huge cap), else nudge down
        px *= min(0.965, max(0.3, (w - 2 * min(m, 2)) / max(tw, 1) * 0.97)) if tw > w - 2 * min(m, 2) else 0.965
    # ---- baselines
    if n == 1:
        b = st.bases[0] if len(st.bases) == 1 else (h + ext[0][0] - ext[0][1]) / 2
        mm = min(m, 2)
        b = min(b, h - mm - ext[0][1])
        b = max(b, ext[0][0] + mm)
        bs = [b]
    else:
        tot = ext[0][0] + pitch * (n - 1) + ext[-1][1]
        y = (h - tot) / 2 + ext[0][0]
        bs = [y + pitch * i for i in range(n)]
    W = w
    if tight:
        W = min(w, int(np.ceil(tw)) + 2 * max(st.pad, min(m, 3)))
    cov = np.zeros((h * SS, W * SS), np.float32)
    put = []
    for (it, lw, _), b in zip(lay, bs):
        if tight and n == 1:
            x0 = (W - lw) / 2
        else:
            x0 = {"c": (W - lw) / 2, "l": min(m, 3), "r": W - lw - min(m, 3)}[align]
        np.maximum(cov, raster(it, W, h, b, x0), out=cov)
        for g in it:
            if g[0] == "i":
                r = icons[ord(g[1]) - 0xE000]
                put.append((int(round(x0 + g[2] + gap)), int(round(b - px * ALEF * 0.5 - (r[3] - r[1]) / 2)), r))

    def bl(y):
        q = np.array(bs)
        return q[np.abs((q - px * 0.3)[None, :] - y[:, None]).argmin(1)]

    out = paint(cov, st, bl, px * ALEF, 1.0)
    out = np.clip(np.round(out), 0, 255).astype(np.uint8)
    for x, y, r in put:
        ic = src[r[1] : r[3], r[0] : r[2]]
        y = int(np.clip(y, 0, max(0, h - ic.shape[0])))
        x = int(np.clip(x, 0, max(0, W - ic.shape[1])))
        ic = ic[: h - y, : W - x]
        a = ic[..., 3:].astype(np.float32) / 255
        d = out[y : y + ic.shape[0], x : x + ic.shape[1]].astype(np.float32)
        da = d[..., 3:] / 255
        oa = a + da * (1 - a)
        rgb = (ic[..., :3] * a + d[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-3)
        out[y : y + ic.shape[0], x : x + ic.shape[1]] = np.dstack([rgb, oa * 255]).round().astype(np.uint8)
    return out, px


def over(dst, src):
    a = src[..., 3:].astype(np.float32) / 255
    da = dst[..., 3:].astype(np.float32) / 255
    oa = a + da * (1 - a)
    rgb = (src[..., :3] * a + dst[..., :3] * da * (1 - a)) / np.maximum(oa, 1e-3)
    rgb = np.where(oa > 0, rgb, src[..., :3])
    return np.dstack([rgb, oa * 255]).round().clip(0, 255).astype(np.uint8)

def draw_mixed(crop, parts, others=(), face=FACE, size=SIZE):
    """erase each text box (borrow text-free pixels from other languages, else inpaint) and redraw"""
    out = crop.copy()
    H, W = out.shape[:2]
    for p in parts:
        x0, y0, x1, y1 = p["box"]
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
        reg = crop[y0:y1, x0:x1]
        if reg.size == 0:
            continue
        ring = np.concatenate([reg[0], reg[-1], reg[:, 0], reg[:, -1]])
        # opaque if the box mostly sits on art (banners, badges); a text box on transparency (median border ~0) is just cleared
        opaque = (reg[..., 3] > 128).mean() > 0.35 and np.median(ring[:, 3]) > 32
        if opaque:
            bg = np.median(ring[:, :3].astype(float), 0)
            pad = 6
            X0, Y0, X1, Y1 = max(0, x0 - pad), max(0, y0 - pad), min(W, x1 + pad), min(H, y1 + pad)
            big = out[Y0:Y1, X0:X1]
            g = big[..., :3].astype(np.float32)
            blur = cv2.medianBlur(big[..., :3].copy(), 2 * min(15, max(3, (y1 - y0) // 2)) + 1).astype(np.float32)
            diff = np.abs(g - blur).max(2)
            mask = np.zeros(diff.shape, np.uint8)
            sub = (diff > 22)[y0 - Y0 : y1 - Y0, x0 - X0 : x1 - X0]
            mask[y0 - Y0 : y1 - Y0, x0 - X0 : x1 - X0] = cv2.dilate(sub.astype(np.uint8), np.ones((5, 5), np.uint8))
            clean = cv2.inpaint(big[..., :3].copy(), mask, 4, cv2.INPAINT_TELEA)
            if p.get("erase") == "tile":
                # patterned plate (banners): rebuild the erased zone from mirrored tiles of the clean strip left of it
                sw = min(32, X0)
                src = crop[Y0:Y1, X0 - sw:X0, :3].astype(np.float32)
                tiles = np.concatenate([e for _ in range(4) for e in (src, src[:, ::-1])], 1)
                clean = np.ascontiguousarray(tiles[:, :X1 - X0]).astype(np.uint8)
            acc, cnt = np.zeros(clean.shape, np.float32), np.zeros(mask.shape, np.float32)
            est = cv2.GaussianBlur(clean, (0, 0), 3).astype(np.float32)
            for p2 in others:
                z = p2[Y0:Y1, X0:X1, :3]
                zb = cv2.medianBlur(z.copy(), 2 * min(15, max(3, (y1 - y0) // 2)) + 1).astype(np.float32)
                tm = cv2.dilate((np.abs(z.astype(np.float32) - zb).max(2) > 22).astype(np.uint8), np.ones((5, 5), np.uint8))
                good = (mask > 0) & (tm == 0) & (np.abs(z.astype(np.float32) - est).max(2) < 30)
                acc[good] += z[good]
                cnt[good] += 1
            use = cnt > 0
            clean[use] = (acc[use] / cnt[use][:, None]).round().astype(np.uint8)
            # style measured on the difference to the clean plate
            dl = reg[..., :3].astype(np.float32) - clean[y0 - Y0 : y1 - Y0, x0 - X0 : x1 - X0]
            lum = dl.mean(2)
            sign = 1 if np.percentile(lum, 98) >= -np.percentile(lum, 2) else -1
            e = np.clip(lum * sign / max(20, np.percentile(lum * sign, 99)), 0, 1)
            fake = np.dstack([reg[..., :3], e * 255]).astype(np.uint8)
            k = e > 0.6
            if sign < 0:
                fake[..., :3] = 255
            st = Style(fake)
            if k.sum() > 4:
                st.fill = np.median(reg[..., :3][k].astype(np.float32), 0)
            st.grad = None
            st.fill_a = 1.0
            st.prof_a[:] = 0
            st.prof_a[0] = 1
            if sign > 0 and st.cap >= 9:
                st.prof_a[1:4] = (0.55, 0.3, 0.1)
            st.prof_c[:] = bg * 0.25 if sign > 0 else bg
            st.prof_c[0] = st.fill
            out[Y0:Y1, X0:X1, :3] = clean
        else:
            st = Style(reg)
            out[y0:y1, x0:x1, 3] = 0
        if p.get("ar"):
            t, _ = compose(p["ar"], x1 - x0, y1 - y0, st, p.get("align", "c"), src=crop, face=face, size=size)
            out[y0:y1, x0:x1] = over(out[y0:y1, x0:x1], t)
    return out


def down2(im):
    h, w = im.shape[:2]
    if h == 1 and w == 1:
        return im
    p = np.pad(im, ((0, h & 1 if h > 1 else 1), (0, w & 1 if w > 1 else 1), (0, 0)), "edge")
    h, w = p.shape[:2]
    a = p[..., 3:]
    q = np.concatenate([p[..., :3] * a, a], 2).reshape(h // 2, 2, w // 2, 2, 4).mean((1, 3))
    c = p[..., :3].reshape(h // 2, 2, w // 2, 2, 3).mean((1, 3))
    return np.concatenate([np.where(q[..., 3:] > 0.5, q[..., :3] / np.maximum(q[..., 3:], 1e-3), c), q[..., 3:]], 2)


def encode(rgba, kind):
    h, w = rgba.shape[:2]
    if kind == "RGBA8":
        return rgba.tobytes()
    b = rgba.tobytes()
    if kind == "BC3":
        return etcpak.compress_bc3(b, w, h)
    if kind == "BC1":
        return etcpak.compress_bc1(b, w, h)
    raise ValueError(kind)


def write_texture(buf, t, img, touched):
    """re-encode only touched 4x4 blocks in every mip"""
    cur, tm = img.astype(np.float32), touched
    for m in range(t.mips):
        w, h, wb, hb, bpp, bhl = t.layout(m)
        bw, bh = t.f[1], t.f[2]
        W, H = wb * bw, hb * bh
        p = np.pad(cur.round().clip(0, 255).astype(np.uint8), ((0, H - h), (0, W - w), (0, 0)), "edge")
        tb = np.pad(tm, ((0, H - h), (0, W - w))).reshape(hb, bh, wb, bw).any((1, 3))
        if tb.any():
            new = np.frombuffer(encode(np.ascontiguousarray(p), t.f[0]), np.uint8).reshape(hb, wb, bpp)
            off = swz(wb, hb, bpp, bhl)
            arr = np.frombuffer(buf, np.uint8)
            o = t.mipo[m] + off[tb][:, None] + np.arange(bpp)
            arr[o] = new[tb]
        if m + 1 < t.mips:
            cur = down2(cur)
            h2, w2 = cur.shape[:2]
            q = np.pad(tm, ((0, 2 * h2 - tm.shape[0] if 2 * h2 > tm.shape[0] else 0), (0, 2 * w2 - tm.shape[1] if 2 * w2 > tm.shape[1] else 0)))
            tm = q[: 2 * h2, : 2 * w2].reshape(h2, 2, w2, 2).any((1, 3))

