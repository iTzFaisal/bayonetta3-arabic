"""Build Arabic MCD text + glyph atlas for one *_us.dat.

The engine draws MCD text glyph by glyph from a per-file atlas (symbol -> glyph rect), left to right, no shaping.
So each Arabic line is shaped with HarfBuzz, rasterised as a whole line, cut into slices at glyph-advance edges,
and each unique slice becomes a glyph + symbol (private-use char code) of the paragraph's font.
"""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from artext import Font, down, raster, visual_runs  # noqa: E402
import mcd  # noqa: E402
import xt1  # noqa: E402
from dat import Dat  # noqa: E402

# font id -> (cell height, baseline row, Latin cap height) measured from the game's own glyphs (work/metrics.py)
METRIC = {1: (24, 16, 12), 4: (76, 62, 44), 7: (45, 33, 23), 9: (44, 34, 23), 10: (74, 55, 38), 11: (36, 26, 14),
          16: (28, 20, 14), 17: (26, 19, 13), 18: (38, 33, 25), 30: (42, 36, 29)}
FACE = os.environ.get('B3_FACE', 'MarkaziText:600')
ALEF = float(os.environ.get('B3_ALEF', '1.25'))   # Arabic alef height / Latin cap height
KERN = {}                                        # font -> kerning written after every Arabic slice
KERN_DEFAULT = int(os.environ.get('B3_KERN', '0'))
BELOW = float(os.environ['B3_BELOW']) if os.environ.get('B3_BELOW') else None   # glyph field 8 for Arabic slices
SPACING = int(os.environ.get('B3_SPACING', '8'))   # engine spacing: advance = glyph width - 8 + kerning (CAL bars in Options, kerning 8 = abutting)
PAD = SPACING // 2
CTX = min(2, PAD)   # real neighbour columns kept inside the padding
MAXW = int(os.environ.get('B3_MAXW', '1000'))   # widest slice (texels)
EXTRA = int(os.environ.get('B3_EXTRA', '14'))   # rows added under each Arabic slice (dots below the baseline)
# rows added above each Arabic slice (hamza over a tall alef). The engine centres a glyph vertically on its line
# (12 rows above moved the text down ~half that; glyph fields 'above'/'below' changed nothing), so ABOVE == EXTRA
# keeps the Arabic exactly where a cell-high slice would sit.
ABOVE = int(os.environ.get('B3_ABOVE', str(EXTRA)))
TOKEN = re.compile(r'\{(b|x[0-9a-f]{4}):(\d+)\}')
GRAD = None


def grad(font):
    global GRAD
    if GRAD is None:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'grad.json')
        GRAD = {int(k): v for k, v in json.load(open(p)).items()} if os.path.exists(p) else {}
    g = GRAD.get(font)
    H = METRIC.get(font, (53,))[0] + EXTRA + ABOVE
    if not g:
        return np.full((H, 3), 255, np.uint8)   # B3 menu glyphs are plain white
    g = np.array(g, float)
    rows = np.where(g.sum(1) > 0)[0]
    out = np.zeros((len(g), 3))
    for r in range(len(g)):
        out[r] = g[rows[np.argmin(np.abs(rows - r))]]
    return out.astype(np.uint8)


HL_OPEN = (0x8006, 0x8008)   # {x8008:65535}{x8006:1} ... {x8007:32778} = highlighted (coloured) words
HL_CLOSE = (0x8007,)


def swap_highlights(t, icons):
    """The engine reads codes left to right, but the line is drawn reversed (RTL). Swap each open/close code group in
    the logical text (open group reversed in place of the close, close in place of the open) so that after the
    visual reversal the open codes precede the highlighted words again, in their original order."""
    groups = []    # (start, end, kind) of runs of private-use code chars
    for mt in re.finditer('[\ue000-\uf8ff]+', t):
        codes = {icons[ord(c) - 0xE000][0] for c in mt.group()}
        kind = 'o' if codes & set(HL_OPEN) and not codes & set(HL_CLOSE) else \
               'c' if codes <= set(HL_CLOSE) else None
        if kind:
            groups.append((mt.start(), mt.end(), kind))
    pairs = []; stack = []
    for g in groups:
        if g[2] == 'o':
            stack.append(g)
        elif stack:
            pairs.append((stack.pop(), g))
    if not pairs:
        return t
    rep = {}
    for o, c in pairs:
        rep[o[:2]] = t[c[0]:c[1]]
        rep[c[:2]] = t[o[0]:o[1]][::-1]
    out = []; i = 0
    for (a, b) in sorted(rep):
        out.append(t[i:a]); out.append(rep[(a, b)]); i = b
    out.append(t[i:])
    return ''.join(out)


_fonts = {}


def face_for(font):
    if font not in _fonts:
        name, w = FACE.split(':')
        cell, base, cap = METRIC.get(font, (53, 36, 19))
        f = Font(name, int(w), 10.0)
        # alef height at 10 px
        gid = f.shape('ا', True)[0][0]
        a, l, t = f.glyph(gid)
        alef = a.shape[0] / 4 / 10.0     # SS = 4 -> alef height per px of em
        _fonts[font] = Font(name, int(w), cap * ALEF / alef)
    return _fonts[font]


class Atlas:
    def __init__(s):
        s.items = []      # (rgba array)
        s.idx = {}
        s.below = {}      # atlas idx -> glyph 'below' field override

    def add(s, rgba, key=None):
        k = key if key is not None else (rgba.shape, rgba.tobytes())
        if k not in s.idx:
            s.idx[k] = len(s.items)
            s.items.append(rgba)
        return s.idx[k]

    def pack(s):
        P = 2
        order = sorted(range(len(s.items)), key=lambda i: (-s.items[i].shape[0], -s.items[i].shape[1]))
        for W, H in [(256, 256), (512, 256), (512, 512), (1024, 512), (1024, 1024), (2048, 1024), (2048, 2048), (4096, 2048), (4096, 4096)]:
            pos = {}; x = y = P; rowh = 0; ok = True
            for i in order:
                h, w = s.items[i].shape[:2]
                if x + w + P > W:
                    x, y = P, y + rowh + P; rowh = 0
                if y + h + P > H or w + 2 * P > W:
                    ok = False; break
                pos[i] = (x, y); x += w + P; rowh = max(rowh, h)
            if ok:
                img = np.zeros((H, W, 4), np.uint8)
                for i, (x, y) in pos.items():
                    a = s.items[i]; h, w = a.shape[:2]
                    # extrude edges by one pixel so bilinear filtering never shows seams between slices
                    img[y - 1:y + h + 1, x - 1:x + w + 1] = np.pad(a, ((1, 1), (1, 1), (0, 0)), 'edge')
                return W, H, pos, img
        raise RuntimeError('atlas overflow')


class Composer:
    def __init__(s, atlas):
        s.at = atlas

    def line(s, text, font):
        """logical Arabic line (with {b:N} tokens) -> list of (kind, value): ('g', atlas idx) | ('c', [codes])"""
        cell, base, cap = METRIC.get(font, (53, 36, 19))
        cell += EXTRA + ABOVE
        base += ABOVE
        if text.startswith('\x01CAL'):   # calibration: 8 solid bars of 20 px, alternating bright / dim
            parts = text.split(':')     # \x01CAL:kern:width:count
            k = int(parts[1]); bw = int(parts[2]) if len(parts) > 2 else 20
            n = int(parts[3]) if len(parts) > 3 else 8
            out = []
            for i in range(n):
                a = np.zeros((cell, bw, 4), np.uint8)
                a[base - cap:base, :, :3] = 255
                a[base - cap:base, :, 3] = 255 if i % 2 == 0 else 110
                out.append(('k', (s.at.add(a), k)))
            return out
        f = face_for(font)
        icons = []

        def ic(m):
            icons.append([0x8003 if m.group(1) == 'b' else int(m.group(1)[1:], 16), int(m.group(2))])
            return chr(0xE000 + len(icons) - 1)
        t = TOKEN.sub(ic, text).strip()
        if not t:
            return []
        t = swap_highlights(t, icons)
        x = 0; items = []; units = []
        for r, rtl in visual_runs(t):
            parts = [p for p in re.split('([\ue000-\uf8ff])', r) if p]
            for p in (parts[::-1] if rtl else parts):
                if '\ue000' <= p[0] <= '\uf8ff':
                    units.append(('c', icons[ord(p) - 0xE000]))
                    continue
                for gid, cl, adv, xo, yo in f.shape(p, rtl):
                    c = p[cl]
                    w = int(adv) if '\u0620' <= c <= '\u06ff' and adv >= 5 else int(round(adv))
                    items.append(('g', f, gid, x + xo, yo))
                    if w > 0:
                        units.append(('s', x, x + w)); x += w
        M = 8
        cov = down(raster(items, x + 2 * M, cell, base, M))
        alpha = np.round(np.clip(cov, 0, 1) * 255).astype(np.uint8)
        g = grad(font)
        rgb = np.repeat(g[:cell, None, :], alpha.shape[1], 1)
        rgb = np.where(alpha[..., None] > 0, rgb, 0).astype(np.uint8)   # like the originals: black where transparent
        # (some UI elements blend by colour too: grey under alpha 0 showed as a solid box on the title screen)
        rgba = np.concatenate([rgb, alpha[..., None]], 2)
        # The engine advances by glyph width - SPACING (msgcomn.mst: 12 for every font) + kerning. So every slice
        # carries SPACING/2 columns of padding per side: CTX columns of the real neighbouring pixels (no bilinear seam
        # at the cut), transparent beyond. The first and last slice keep their whole padding (ink overhanging the
        # line ends). Advance = content width exactly, kerning 0.
        # Merge glyph advances into as few slices as possible (one per run between icons, at most MAXW wide): some
        # screens add their own letter spacing (title wheel fonts 1/2, "NO DATA"), which would tear small slices apart.
        merged = []
        for u in units:
            if u[0] == 's' and merged and merged[-1][0] == 's' and u[2] - merged[-1][1] <= MAXW:
                merged[-1] = ('s', merged[-1][1], u[2])
            else:
                merged.append(u)
        units = merged
        segs = [u for u in units if u[0] == 's']
        first = segs[0] if segs else None
        lastseg = segs[-1] if segs else None
        out = []
        for u in units:
            if u[0] == 'c':
                out.append(u)
                continue
            x0, x1 = M + u[1], M + u[2]
            sl = rgba[:, x0 - PAD:x1 + PAD].copy()
            if u is not first:
                sl[:, :PAD - CTX] = 0
            if u is not lastseg:
                sl[:, sl.shape[1] - (PAD - CTX):] = 0
            out.append(('g', s.at.add(sl)))
        return out


ICON_W = 40   # rough advance of an inline button icon (texels), only used for alignment


def right_align(lines, at, font):
    """The engine left-aligns the lines of a paragraph inside its block. Prepend a transparent spacer to shorter lines
    so all lines end at the same right edge (Arabic reads right to left). Spacer advance = width - SPACING."""
    def adv(items):
        return sum(at.items[v].shape[1] - SPACING if k == 'g' else ICON_W if k == 'c' and v[0] == 0x8003 else 0
                   for k, v in items)
    ws = [adv(l) for l in lines]
    full = max(ws, default=0)
    cell = METRIC.get(font, (53,))[0] + EXTRA + ABOVE
    out = []
    for l, w in zip(lines, ws):
        if l and full - w >= 2:
            out.append([('g', at.add(np.zeros((cell, full - w + SPACING, 4), np.uint8)))] + l)
        else:
            out.append(l)
    return out


def build(dat_bytes, dtt_bytes, tr, report=None):
    """tr: {paragraph english text: arabic} -> (new dat bytes, new dtt bytes, last atlas image), or None if nothing
    changed. B3: the .mcd and .wta are in the .dat, the atlas pixels (.wtp of the same stem) in the .dtt."""
    d = Dat(dat_bytes)
    t = Dat(dtt_bytes)
    rep = {}; rep_t = {}; img = None
    for mn in [n for n in d.names if n.endswith('.mcd')]:
        stem = mn[:-4]
        if stem + '.wtp' not in t.names or stem + '.wta' not in d.names:
            continue
        r = build_one(d, t, mn, stem + '.wtp', stem + '.wta', tr, report)
        if r:
            for k, v in r[0].items():
                if isinstance(k, tuple):
                    rep_t[k[1]] = v
                else:
                    rep[k] = v
            img = r[1]
    if not rep:
        return None
    return d.build(rep), t.build(rep_t), img


def build_one(d, t, mn, wn, an, tr, report=None):
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from extract_text import para_text, wanted
    m = mcd.parse(d.get(mn))
    texb = t.get(wn)
    wta = xt1.Wta(d.get(an))
    assert wta.n == 1 and wta.info[0].fmt == 0x44, (an, wta.n, hex(wta.info[0].fmt))
    img = xt1.decode(wta.info[0], texb)
    TH, TW = img.shape[:2]
    at = Atlas()
    # original glyphs first
    orig_idx = []
    for i, G in enumerate(m.glyphs):
        x0, y0, x1, y1 = round(G[1] * TW), round(G[2] * TH), round(G[3] * TW), round(G[4] * TH)
        orig_idx.append(at.add(img[y0:y1, x0:x1].copy(), key=('orig', i)))
    texhash = m.glyphs[0][0]
    co = Composer(at)
    new_syms = {}     # (font, atlas idx) -> symbol key
    changed = 0
    plan = []         # (para, [lines of out items], font)
    for msg in m.msgs:
        for pa in msg.paras:
            text, fonts, ok = para_text(m, pa)
            if text not in tr or not ok or not wanted(text, fonts):   # same filter as extraction (system/CJK fonts)
                continue
            font = fonts.most_common(1)[0][0] if fonts else pa.font
            lines = right_align([co.line(L, font) for L in tr[text].split('\n')], at, font)
            plan.append((pa, lines, font)); changed += 1
    if not changed:
        return None
    W, H, pos, atlas_img = at.pack()
    glyphs = []
    for i, G in enumerate(m.glyphs):
        x, y = pos[orig_idx[i]]; h, w = at.items[orig_idx[i]].shape[:2]
        glyphs.append((G[0], x / W, y / H, (x + w) / W, (y + h) / H, *G[5:]))
    gmap = {}
    syms = [tuple(s) for s in m.symbols]
    sym_of = {}

    def sym(font, ai):
        k = (font, ai)
        if k not in sym_of:
            if ('g', ai) not in gmap:
                x, y = pos[ai]; h, w = at.items[ai].shape[:2]
                cell = METRIC.get(font, (53, 36, 19))[0]
                below = next((fo[3] for fo in m.fonts if fo[0] == font), -10.0)
                below = at.below.get(ai, BELOW if BELOW is not None else below)
                gmap[('g', ai)] = len(glyphs)
                glyphs.append((texhash, x / W, y / H, (x + w) / W, (y + h) / H, float(w), float(h), 0.0, below, 0.0))
            syms.append((font, 0xE000 + len(sym_of), gmap[('g', ai)]))
            sym_of[k] = len(syms) - 1
        return sym_of[k]

    for pa, lines, font in plan:
        tmpl = pa.lines[0]
        newl = []
        k = KERN.get(font, KERN_DEFAULT)
        for items in lines:
            u = []
            for kind, v in items:
                if kind == 'g':
                    u += [sym(font, v), k & 0xffff]
                elif kind == 'k':   # explicit kerning (calibration)
                    u += [sym(font, v[0]), v[1] & 0xffff]
                else:
                    u += v
            u.append(0x8000)
            newl.append(mcd.Line(u, tmpl.pad, len(u), tmpl.below, tmpl.horiz))
        pa.lines = newl
    # sort symbols like the game (font, char) and remap text
    # The engine assumes symbol i uses glyph i (true in every original file), so glyphs follow symbol order.
    order = sorted(range(len(syms)), key=lambda i: (syms[i][0], syms[i][1]))
    remap = {o: n for n, o in enumerate(order)}
    m.symbols = [(syms[o][0], syms[o][1], n) for n, o in enumerate(order)]
    m.glyphs = [glyphs[syms[o][2]] for o in order]
    for msg in m.msgs:
        for pa in msg.paras:
            for l in pa.lines:
                u = l.units; i = 0
                while i < len(u):
                    c = u[i]
                    if c == 0x8000:
                        break
                    if c < 0x8000:
                        u[i] = remap[c]
                    i += 2
    newwta, newtex = xt1.make_bc3(d.get(an), atlas_img)
    out = {mn: mcd.build(m), an: newwta, ('dtt', wn): newtex}
    if report is not None:
        tex = report.get('texture', (0, 0))
        report.update(texture=max(tex, (W, H), key=lambda t: t[0] * t[1]), glyphs=report.get('glyphs', 0) + len(glyphs),
                      symbols=report.get('symbols', 0) + len(m.symbols),
                      paragraphs=report.get('paragraphs', 0) + changed)
    return out, atlas_img
