# /// script
# requires-python = ">=3.10"
# dependencies = ["uharfbuzz>=0.39", "freetype-py>=2.4", "numpy>=1.26", "pillow>=10", "fonttools>=4.50"]
# ///
"""Render Arabic glyphs with HarfBuzz + FreeType: to add them to a game font, or to preview fonts.

Origin: smp-jamboree/tools/arfont.py (bitmap font glyphs) + well-dweller build_glyphs.py (ZWJ context trick).

Library use (copy into the project's tools/):
    r = Renderer("fonts/BalooBhaijaan2.ttf", px=32, wght=700)
    for cp, (text, idx) in glyph_set().items():
        coverage, origin_x, baseline_y, advance = r.render(text, idx)   # float32 [h, w] 0..1 at 1x
  Each presentation form is shaped IN CONTEXT (ZWJ before/after), so the font's own joining strokes are used and the
  glyph connects to its neighbours when the engine places them side by side with zero spacing.

CLI:
  uv run glyph_render.py preview FONT.ttf out.png "نص عربي للتجربة" [--px 48] [--wght 700]
      full HarfBuzz shaping (what the text SHOULD look like) - use it to pick a font and weight
  uv run glyph_render.py forms FONT.ttf out.png [--px 40] [--wght 700]
      every presentation form rendered with this module, joined in sample words - shows whether glyph-by-glyph
      drawing (what a game engine will do) still joins cleanly. Fonts relying on GPOS/contextual alternates
      (e.g. Aref Ruqaa, Nastaliq styles) break here: pick another font.

Font choices that shipped: Noto Naskh Arabic (dialogue, small sizes), Baloo Bhaijaan 2 (playful, Nintendo-style),
El Messiri + Markazi Text (elegant titles + subtitles), Lalezar (big bold titles). All SIL OFL.
"""
import os
import re
import sys
import unicodedata
from functools import lru_cache

import freetype
import numpy as np
import uharfbuzz as hb

SS = 4  # supersampling factor


@lru_cache(None)
def font_file(path, wght=None):
    """static instance of a variable font at weight wght (cached under work/fontcache)."""
    if wght is None:
        return path
    from fontTools.ttLib import TTFont
    from fontTools.varLib import instancer

    f = TTFont(path)
    if "fvar" not in f:
        return path
    dst = os.path.join("work", "fontcache", f"{os.path.splitext(os.path.basename(path))[0]}-{wght}.ttf")
    if not os.path.exists(dst):
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        instancer.instantiateVariableFont(f, {"wght": wght}, inplace=True)
        tmp = f"{dst}.{os.getpid()}"
        f.save(tmp)
        os.replace(tmp, dst)
    return dst


def glyph_set(extra="،؛؟"):
    """-> {codepoint: (string to shape, index of the target char)} for all basic Arabic presentation forms."""
    out = {}
    for cp in range(0xFE70, 0xFEFD):
        m = re.match(r"<(isolated|final|initial|medial)> (.*)", unicodedata.decomposition(chr(cp)))
        if not m:
            continue
        base = "".join(chr(int(x, 16)) for x in m.group(2).split())
        if not ("ء" <= base[0] <= "ي"):
            continue  # harakat forms
        form = m.group(1)
        pre = "‍" if form in ("final", "medial") else ""
        post = "‍" if form in ("initial", "medial") else ""
        out[cp] = (pre + base + post, len(pre))
    for c in extra:
        out[ord(c)] = (c, 0)
    return out


class Renderer:
    def __init__(self, path, px, wght=None):
        self.path = font_file(path, wght)
        self.px = px
        self.ft = freetype.Face(self.path)
        self.ft.set_char_size(int(round(px * SS * 64)), 0, 72, 72)
        self.hbf = hb.Font(hb.Face(hb.Blob.from_file_path(self.path)))
        self.upem = self.hbf.face.upem

    def _bitmap(self, gid):
        self.ft.load_glyph(gid, freetype.FT_LOAD_NO_HINTING | freetype.FT_LOAD_RENDER)
        b = self.ft.glyph.bitmap
        if b.rows:
            # read the FreeType buffer directly (b.buffer builds a Python list: very slow for big glyphs)
            raw = np.ctypeslib.as_array(b._FT_Bitmap.buffer, shape=(b.rows * b.pitch,))
            a = raw.reshape(b.rows, b.pitch)[:, :b.width].copy()
        else:
            a = np.zeros((0, 0), np.uint8)
        return a, self.ft.glyph.bitmap_left, self.ft.glyph.bitmap_top

    def shape(self, text):
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hbf, buf, {"kern": True, "liga": True})
        return buf

    def _compose(self, items, adv_ss):
        bms = [(self._bitmap(g), gx, gy) for g, gx, gy in items]
        x0 = min([gx + l for (a, l, t), gx, gy in bms if a.size] + [0])
        x1 = max([gx + l + a.shape[1] for (a, l, t), gx, gy in bms if a.size] + [adv_ss])
        y0 = min([-(gy + t) for (a, l, t), gx, gy in bms if a.size] + [0])
        y1 = max([-(gy + t) + a.shape[0] for (a, l, t), gx, gy in bms if a.size] + [0])
        ox, oy = int(np.floor(x0 / SS)), int(np.floor(y0 / SS))
        W, H = int(np.ceil(x1 / SS)) - ox + 1, int(np.ceil(y1 / SS)) - oy + 1
        c = np.zeros((H * SS, W * SS), np.float32)
        for (a, l, t), gx, gy in bms:
            if not a.size:
                continue
            px, py = int(round(gx + l)) - ox * SS, int(round(-(gy + t))) - oy * SS
            d = c[py:py + a.shape[0], px:px + a.shape[1]]
            np.maximum(d, a[:d.shape[0], :d.shape[1]] / 255.0, out=d)
        return c.reshape(H, SS, W, SS).mean((1, 3)), -ox, -oy, int(round(adv_ss / SS))

    def render(self, text, target):
        """glyph(s) of the cluster at text[target] -> (coverage [h,w] float 0..1, origin_x, baseline_y, advance_px)"""
        buf = self.shape(text)
        k = self.px * SS / self.upem
        items, x = [], 0.0
        for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
            lam_alef = text[target] == "ل" and info.cluster == target + 1 and len(text) > target + 1 and text[target + 1] in "آأإا"
            if info.cluster == target or lam_alef:
                items.append((info.codepoint, x + pos.x_offset * k, pos.y_offset * k))
                x += pos.x_advance * k
        return self._compose(items, x)

    def render_line(self, text):
        """a whole logical string, split into bidi runs (arabic_visual.visual_runs), each run fully shaped by
        HarfBuzz in its own direction. Reference rendering: what the text SHOULD look like.
        (HarfBuzz alone would shape one RTL run and reverse numbers/Latin.)"""
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        from arabic_visual import visual_runs

        k = self.px * SS / self.upem
        items, x = [], 0.0
        for run, rtl in visual_runs(text):
            buf = hb.Buffer()
            buf.add_str(run)
            buf.direction = "rtl" if rtl else "ltr"
            buf.script = "Arab" if rtl else "Latn"
            hb.shape(self.hbf, buf, {"kern": True, "liga": True})
            for info, pos in zip(buf.glyph_infos, buf.glyph_positions):
                items.append((info.codepoint, x + pos.x_offset * k, pos.y_offset * k))
                x += pos.x_advance * k
        return self._compose(items, x)


def _save(cov, path, pad=8):
    from PIL import Image

    a = (255 - np.clip(cov, 0, 1) * 255).astype(np.uint8)
    a = np.pad(a, pad, constant_values=255)
    Image.fromarray(a).save(path)
    print("wrote", path, a.shape[::-1])


def _forms_demo(r, words=("بسم الله", "مستشفى", "لا إله", "كتب يكتبون", "عصفور صغير", "ضغط مطولا", "؟،؛")):
    """draw words glyph-by-glyph like an engine would: visual order, advance-based placement, zero spacing"""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from arabic_visual import convert

    cache = {cp: r.render(t, i) for cp, (t, i) in glyph_set().items()}
    lines = []
    for w in words:
        vis = convert(w)
        cells, x = [], 0
        for ch in vis:
            if ord(ch) in cache:
                cov, ox, by, adv = cache[ord(ch)]
            else:
                cov, ox, by, adv = r.render(ch, 0)
            cells.append((cov, x - ox, by))
            x += adv
        top = max([by for _, _, by in cells] + [0])
        bot = max([c.shape[0] - by for c, _, by in cells] + [0])
        minx = min([px for _, px, _ in cells] + [0])
        W = max([px + c.shape[1] for c, px, _ in cells] + [x]) - minx
        img = np.zeros((top + bot, W), np.float32)
        for c, px, by in cells:
            y, xx = top - by, px - minx
            d = img[y:y + c.shape[0], xx:xx + c.shape[1]]
            np.maximum(d, c[:d.shape[0], :d.shape[1]], out=d)
        lines.append(img)
    W = max(l.shape[1] for l in lines)
    return np.vstack([np.pad(l, ((4, 4), (W - l.shape[1], 0))) for l in lines])  # right-aligned


if __name__ == "__main__":
    import argparse

    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["preview", "forms"])
    ap.add_argument("font")
    ap.add_argument("out")
    ap.add_argument("text", nargs="?", default="مرحبا بك! اضغط للمتابعة، هل أنت مستعد؟ 123")
    ap.add_argument("--px", type=int, default=48)
    ap.add_argument("--wght", type=int)
    a = ap.parse_args()
    r = Renderer(a.font, a.px, a.wght)
    if a.cmd == "preview":
        _save(r.render_line(a.text)[0], a.out)
    else:
        _save(_forms_demo(r), a.out)
