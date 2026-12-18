"""Add Arabic glyphs (presentation forms) to the game's global FTB fonts (font/font_NN.dat + .dtt).

PTD text (subtitles, descriptions) is drawn glyph by glyph from these fonts by character code, left to right, no
shaping. The builder converts every Arabic string to visual-order presentation forms (arabic_visual.convert), and
this module adds one glyph per form, rendered IN CONTEXT (glyph_render: ZWJ before/after) so neighbours join.

Glyph cell = the font's own cell height with the Latin baseline; width = advance + SPACING (SPACING/2 transparent
columns each side), because the engine advances by width - SPACING (calibrated in game, see CAL below).
Glyphs go into free space at the bottom of the font's last texture page; only touched BC3 blocks are re-encoded.

  uv run tools/ftb_build.py preview 1 out.png "نص عربي"     # simulate the engine with the built glyphs
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftb  # noqa: E402
import xt1  # noqa: E402
from dat import Dat  # noqa: E402
from glyph_render import Renderer, glyph_set  # noqa: E402

FACE = ('fonts/MarkaziText.ttf', 600)
# font -> cell height, Latin baseline row, Latin cap height (measured from H / x / g cells)
# Glyph height MUST equal the font's cell: taller glyphs make the engine drop subtitle lines (3-line subs showed 2).
# So Arabic is scaled down if its ink (hamza above alef .. dots under final yeh) doesn't fit, and gets its own
# baseline (fit()).
CFG = {1: dict(cell=41, base=31, cap=20, extra=0), 2: dict(cell=41, base=30, cap=16, extra=0),
       3: dict(cell=20, base=16, cap=11, extra=0)}
ALEF = float(os.environ.get('B3_FALEF', '1.25'))      # Arabic alef height / Latin cap height
# engine: advance = glyph width - SPACING[font]. Font 2 measured in game (calibration bars 20/30 px: advance = w - 10);
# font 1 has the same Latin side bearings (8 + 7 px); font 3 (half-size texture) has ~1 px bearings -> 0 (unverified)
SPACING = {1: 10, 2: 10, 3: 0}
# Latin punctuation inside Arabic lines -> private-use glyphs drawn in the Arabic face (avoids the engine's kinsoku rules)
PUNCT = {'.': 0xF710, '!': 0xF711, ':': 0xF712, '(': 0xF713, ')': 0xF714, '"': 0xF715, '…': 0xF716,
         '—': 0xF717, '-': 0xF718, "'": 0xF719, '«': 0xF71A, '»': 0xF71B, ';': 0xF71C, '/': 0xF71D}
PUNCT_MAP = {ord(k): v for k, v in PUNCT.items()}
# U+E0xx is NOT usable: the engine draws U+FFFD for those codes (inline icons?) and can drop the rest of the line.
# Transparent spacers (advance 1, 2, 4 .. 64 px in font 2 texels): the engine left-aligns PTD lines, so the builder
# prepends spacers to shorter Arabic lines to right-align them.
SPACER = {0xF7F0 + k: 1 << k for k in range(7)}
CAL = {0xE1F0: (255, 20), 0xE1F1: (110, 20), 0xE1F2: (255, 30), 0xE1F3: (110, 30)}   # calibration bars (value, width)


def renderer(font):
    c = CFG[font]
    probe = Renderer(FACE[0], 40, FACE[1])
    cov, ox, by, adv = probe.render('ا', 0)
    rows = np.where(cov.max(1) > 0.5)[0]
    alef40 = rows[-1] - rows[0] + 1
    px = 40 * c['cap'] * ALEF / alef40
    return Renderer(FACE[0], px, FACE[1])


_FIT = {}


def fit(font, margin=1):
    """-> (renderer, arabic baseline row): the ALEF-sized face, shrunk until all Arabic ink fits the cell."""
    if font in _FIT:
        return _FIT[font]
    c = CFG[font]
    r = renderer(font)
    for _ in range(4):
        up = dn = 0
        for cp, (t, i) in glyph_set().items():
            cov, ox, by, adv = r.render(t, i)
            rows = np.where(cov.max(1) > 0.1)[0]
            if len(rows):
                up, dn = max(up, by - rows[0]), max(dn, rows[-1] - by + 1)
        room = c['cell'] - 2 * margin
        if up + dn <= room:
            break
        r = Renderer(FACE[0], r.px * room / (up + dn) * 0.995, FACE[1])
    # keep the Latin baseline if possible, else move it up just enough for the descenders
    base = min(c['base'], c['cell'] - margin - dn)
    base = max(base, margin + up)
    _FIT[font] = (r, base)
    return _FIT[font]


def glyph_images(font, cps=None):
    """-> {codepoint: rgba (cell, w, 4)} for every Arabic presentation form (+ calibration bars)."""
    c = CFG[font]
    H = c['cell'] + c['extra']
    pad = SPACING[font] // 2
    r, base = fit(font)
    out = {}
    gs = glyph_set()
    gs.update({v: (k, 0) for k, v in PUNCT.items()})
    for cp, (text, idx) in gs.items():
        if cps is not None and cp not in cps:
            continue
        cov, ox, by, adv = r.render(text, idx)
        w = max(adv, 1) + SPACING[font]
        a = np.zeros((H, w), np.float32)
        # paste coverage: origin at column pad, baseline at row base; ink beyond the cell is clipped
        y0 = base - by
        x0 = pad - ox
        ys, xs = max(0, -y0), max(0, -x0)
        ye, xe = min(cov.shape[0], H - y0), min(cov.shape[1], w - x0)
        if ye > ys and xe > xs:
            a[y0 + ys:y0 + ye, x0 + xs:x0 + xe] = cov[ys:ye, xs:xe]
        out[cp] = a
    for cp, adv in SPACER.items():
        if cps is None or cp in cps:
            out[cp] = np.zeros((H, max(1, round(adv * c['cell'] / 41)) + SPACING[font]), np.float32)
    for cp, (v, bw) in CAL.items():
        a = np.zeros((H, bw), np.float32)
        top = base - c['cap'] if font == 1 else base - c['cap'] // 2 if font == 2 else base - 3   # bar height tells the font
        a[top:base] = v / 255
        out[cp] = a
    res = {}
    for cp, a in out.items():
        al = np.round(np.clip(a, 0, 1) * 255).astype(np.uint8)
        rgb = np.where(al[..., None] > 0, 255, 0).astype(np.uint8)
        res[cp] = np.concatenate([np.repeat(rgb, 3, 2), al[..., None]], 2)
    return res


_ADV = {}
ICON_ADV = 40   # rough advance of an inline [BTN:..] icon
# measured on subtitles: a line is ~1.6 px per character wider than sum(width - SPACING) predicts (lines with fewer
# characters came out narrower, proportionally to the count), yet joins are seamless: probably per-glyph rounding at
# the subtitle's draw scale. Used only for right-alignment padding; the preview draws exact advances.
PER_CHAR = float(os.environ.get('B3_PERCHAR', '1.6'))


def advances(font, dat='work/x/font'):
    """-> {codepoint: engine advance} for the built font (original glyphs + ours), without building it."""
    if font not in _ADV:
        f = ftb.Ftb(Dat(open(f'{dat}/font_{font:02d}.dat', 'rb').read()).get(f'font_{font:02d}.ftb'))
        adv = {g[0]: g[2] - SPACING[font] for g in f.glyphs}
        adv.update({cp: a.shape[1] - SPACING[font] for cp, a in glyph_images(font).items()})
        _ADV[font] = adv
    return _ADV[font]


def line_width(font, line, tag_re=None):
    adv = advances(font)
    n = 0
    if tag_re is not None:
        line, n = tag_re.subn('', line)
    return sum(adv.get(ord(ch), 0) + PER_CHAR for ch in line) + n * ICON_ADV


def spacers(px):
    """-> string of spacer chars advancing ~px (font 2 texels)."""
    out = []
    for cp, a in sorted(SPACER.items(), key=lambda kv: -kv[1]):
        while px >= a + PER_CHAR - 0.5:
            out.append(chr(cp)); px -= a + PER_CHAR
    return ''.join(out)


def build(dat_bytes, dtt_bytes, font, cps=None):
    """-> (new font_NN.dat bytes, new font_NN.dtt bytes, {cp: glyph record})"""
    d, t = Dat(dat_bytes), Dat(dtt_bytes)
    stem = f'font_{font:02d}'
    f = ftb.Ftb(d.get(stem + '.ftb'))
    wta = xt1.Wta(d.get(stem + '.wta'))
    wtp = bytearray(t.get(stem + '.wtp'))
    page = f.ntex - 1
    inf = wta.info[page]
    off = wta.offs[page]
    img = xt1.decode(inf, bytes(wtp[off:off + inf.size]))
    used = [g for g in f.glyphs if g[1] == page]
    top = max(g[5] + g[3] for g in used) + 4
    top = (top + 3) & ~3
    imgs = glyph_images(font, cps)
    have = {g[0] for g in f.glyphs}
    x, y, H = 4, top, CFG[font]['cell'] + CFG[font]['extra']
    recs = {}
    for cp in sorted(imgs):
        a = imgs[cp]
        w = a.shape[1]
        if x + w + 4 > inf.w:
            x, y = 4, y + H + 4
        assert y + H <= inf.h, f'font {font}: page {page} full'
        img[y:y + H, x:x + w] = a
        recs[cp] = [cp, page, w, H, x, y]
        x += w + 4
    y_end = y + H
    f.glyphs = [g for g in f.glyphs if g[0] not in recs] + list(recs.values())
    assert not (set(recs) & have) or True
    # re-encode the touched block rows only (rows top .. y_end)
    import etcpak
    r0, r1 = (top // 4) * 4, ((y_end + 3) // 4) * 4
    band = np.ascontiguousarray(img[r0:r1])
    enc = etcpak.compress_bc3(band.tobytes(), inf.w, r1 - r0)
    lin = bytearray(xt1.unswizzle_blocks(inf, bytes(wtp[off:off + inf.size])))
    wb = inf.w // 4
    lin[(r0 // 4) * wb * 16:(r1 // 4) * wb * 16] = enc
    wtp[off:off + inf.size] = xt1.swizzle_blocks(inf, bytes(lin))
    new_dat = d.build({stem + '.ftb': f.build()})
    new_dtt = t.build({stem + '.wtp': bytes(wtp)})
    return new_dat, new_dtt, recs


def preview(font, text, path, dat='work/x/font', scale=3, visual=False):
    """Draw a converted (visual) string the way the engine does: glyph by glyph, advance = width - SPACING."""
    from PIL import Image
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from arabic_visual import convert
    stem = f'font_{font:02d}'
    nd, nt, recs = build(open(f'{dat}/{stem}.dat', 'rb').read(), open(f'{dat}/{stem}.dtt', 'rb').read(), font)
    d, t = Dat(nd), Dat(nt)
    f = ftb.Ftb(d.get(stem + '.ftb'))
    wta = xt1.Wta(d.get(stem + '.wta'))
    wtp = t.get(stem + '.wtp')
    pages = {}
    bc = f.by_char()
    lines = (text if visual else convert(text)).replace('\r\n', '\n').split('\n')
    H = CFG[font]['cell'] + CFG[font]['extra']
    W = int(max(sum(bc[ord(ch)][2] - SPACING[font] + PER_CHAR for ch in L if ord(ch) in bc) for L in lines)) + 30
    canvas = np.zeros((H * len(lines) + 10, W, 4), np.float32)
    for li, L in enumerate(lines):
        x = 10
        for ch in L:
            g = bc.get(ord(ch))
            if not g:
                continue
            if g[1] not in pages:
                i = g[1]
                pages[i] = xt1.decode(wta.info[i], wtp[wta.offs[i]:wta.offs[i] + wta.info[i].size])
            cell = pages[g[1]][g[5]:g[5] + g[3], g[4]:g[4] + g[2]].astype(np.float32) / 255
            xi = int(round(x))
            dst = canvas[5 + li * H:5 + li * H + g[3], xi:xi + g[2]]
            al = cell[..., 3:4]
            dst[..., :3] = dst[..., :3] * (1 - al) + cell[..., :3] * al
            dst[..., 3:4] = np.maximum(dst[..., 3:4], al)
            x += g[2] - SPACING[font]   # (joins are seamless in game; PER_CHAR is only an alignment fudge)
    bg = np.zeros_like(canvas); bg[..., 2] = 0.25; bg[..., 3] = 1
    out = bg * (1 - canvas[..., 3:4]) + canvas * canvas[..., 3:4]
    im = Image.fromarray((out * 255).astype(np.uint8)).convert('RGB')
    im.resize((im.width * scale, im.height * scale), Image.LANCZOS).save(path)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'preview':
        preview(int(sys.argv[2]), sys.argv[4], sys.argv[3])
