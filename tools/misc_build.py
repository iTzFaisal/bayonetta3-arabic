"""Redraw the baked-text miscTex name cards (character / enemy names, titles, classes) in Arabic.

Each card is a 1024x64/128 (homunculus aliases 512x64) BC3 image in miscTex_000.pkz (miscTex/<dir>/USen_<key>.dat|.dtt).
The Arabic is drawn in the style measured from the English original (sprite_art.Style: fill, gradient, glow/bevel) and
centred where the English text was:
  - names, classes, character titles: El Messiri
  - ornamental gold (angel/golem names) and red distressed (demons/beasts) titles: Aref Ruqaa
The English "β" glyphs (Bayonetta β1 ...) are not in the Arabic fonts: the bitmap is copied from the same-family
original into the Arabic line (sprite_art icon mechanism).
Output: replacement .dtt bytes (the .dat holds only the WTA header + UVD and stays unchanged).

  uv run tools/misc_build.py preview work/shots/misc_preview   # before/after sheets
"""
import json
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import etcpak  # noqa: E402
import sprite_art as sa  # noqa: E402
import xt1  # noqa: E402
from dat import Dat  # noqa: E402

PKZ = 'work/rom/miscTex_000.pkz'
DECO = ('CORE_ANGEL_NAME', 'CORE_GOLEM_NAME', 'CORE_BEAST_NAME', 'CORE_BEAST_ALIAS', 'CORE_DEMON_NAME',
        'CORE_DEMON_ALIAS')
# family -> (source key holding the same-family β, bbox x0,y0,x1,y1)
BETA = {'CORE_CHARA_NAME': ('CORE_CHARA_NAME_10', (596, 27, 630, 82)),
        'CORE_CHARA_ALIAS': ('CORE_CHARA_ALIAS_22', (389, 14, 410, 48))}
SIZE_DECO = float(os.environ.get('B3_MISC_DECO', '1.12'))
SIZE_PLAIN = float(os.environ.get('B3_MISC_SIZE', '0.94'))


def family(key):
    return re.sub(r'_\d+$', '', key)


def redraw(img, text, fam, src=None):
    """img: original RGBA; text: logical Arabic with | line breaks and {x0,y0,x1,y1} icons; -> new RGBA."""
    H, W = img.shape[:2]
    a = img[..., 3] > 16
    ys, xs = np.where(a.any(1))[0], np.where(a.any(0))[0]
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    crop = img[y0:y1, x0:x1]
    st = sa.Style(crop)
    deco = fam in DECO
    face = ('ArefRuqaa', None) if deco else ('ElMessiri', 600)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    boxw = int(2 * min(cx, W - cx) - 16)
    size = SIZE_DECO if deco else SIZE_PLAIN
    for _ in range(6):
        t, px = sa.compose(text, boxw, crop.shape[0] + 24, st, align="c", src=src, face=face, size=size)
        ta = t[..., 3] > 8
        tys, txs = np.where(ta.any(1))[0], np.where(ta.any(0))[0]
        ti = t[tys.min():tys.max() + 1, txs.min():txs.max() + 1]
        k = min((H - 2) / ti.shape[0], (W - 2) / ti.shape[1])
        if k >= 1:
            break
        size *= k * 0.99          # taller than the card (dots / two lines): shrink and re-render
    out = np.zeros_like(img)
    ox, oy = int(round(cx - ti.shape[1] / 2)), int(round(cy - ti.shape[0] / 2))
    ox, oy = max(0, min(W - ti.shape[1], ox)), max(0, min(H - ti.shape[0], oy))
    out[oy:oy + ti.shape[0], ox:ox + ti.shape[1]] = ti
    return out, px


def load_originals():
    import pkz
    p = pkz.Pkz(PKZ)
    urls = {}
    for n in p.by_name:
        m = re.match(r'miscTex/(\w+)/USen_(.+)\.(dat|dtt)$', n)
        if m:
            urls.setdefault(m.group(2), {})[m.group(3)] = n
    cache = {}

    def orig(key):
        if key not in cache:
            u = urls[key]
            d, t = Dat(p.read(u['dat'])), Dat(p.read(u['dtt']))
            wname = [x for x in d.names if x.endswith('.wta')][0]
            tname = [x for x in t.names if x.endswith('.wtp')][0]
            wta = xt1.Wta(d.get(wname))
            img = xt1.decode(wta.info[0], t.get(tname))
            cache[key] = dict(dat=d, dtt=t, wta=wta, wname=wname, tname=tname, img=img, urls=u)
        return cache[key]
    return orig, urls


def render(key, ar, orig):
    o = orig(key)
    fam = family(key)
    text = ar.replace('\n', '|')
    src = None
    if 'β' in text:
        sk, rect = BETA[fam]
        src = orig(sk)['img']
        # the icon placeholder is bidi-neutral in artext: put it AFTER the digit so the RTL reversal shows "βN"
        text = re.sub(r'β(\d)', lambda m: m.group(1) + '{%d,%d,%d,%d}' % rect, text)
    new, px = redraw(o['img'], text, fam, src)
    inf = o['wta'].info[0]
    lin = etcpak.compress_bc3(np.ascontiguousarray(new).tobytes(), inf.w, inf.h)
    wtp = xt1.swizzle_blocks(inf, lin)
    new_dtt = o['dtt'].build({o['tname']: wtp})
    return o['urls']['dtt'], new_dtt, new


def build(files, report=None):
    table = json.load(open('text/ui/misc.json', encoding='utf-8'))
    orig, urls = load_originals()
    n = 0
    for key, tr in sorted(table.items()):
        ar = tr['ar']
        if not ar or ar == tr['en']:
            continue   # codes (DCH-AN-...) stay as they are
        path, dtt, _ = render(key, ar, orig)
        files[path] = dtt
        n += 1
    if report is not None:
        report['misc'] = n
    return n


def preview(outdir, keys=None):
    from PIL import Image, ImageDraw
    table = json.load(open('text/ui/misc.json', encoding='utf-8'))
    orig, urls = load_originals()
    os.makedirs(outdir, exist_ok=True)
    rows = []
    for key in sorted(table):
        tr = table[key]
        if not tr['ar'] or tr['ar'] == tr['en']:
            continue
        if keys and not any(re.search(k, key) for k in keys):
            continue
        _, _, new = render(key, tr['ar'], orig)
        o = orig(key)['img']
        bg = np.zeros_like(o, dtype=np.float32); bg[..., 2] = 48
        def comp(a):
            al = a[..., 3:4] / 255.0
            return (bg[..., :3] * (1 - al) + a[..., :3] * al).astype(np.uint8)
        W = max(o.shape[1], new.shape[1])
        pair = np.hstack([np.pad(comp(new), ((0, 0), (0, W - new.shape[1]), (0, 0))),
                          np.pad(comp(o), ((0, 0), (0, W - o.shape[1]), (0, 0)))])
        rows.append((key, pair))
    per = max(1, 1700 // 128)
    for s in range(0, len(rows), per):
        chunk = rows[s:s + per]
        sheet = Image.new('RGB', (max(r[1].shape[1] for r in chunk) + 8, sum(r[1].shape[0] + 14 for r in chunk)), (16, 16, 32))
        dr = ImageDraw.Draw(sheet)
        y = 0
        for key, pair in chunk:
            dr.text((4, y + 1), key, fill=(255, 220, 100))
            sheet.paste(Image.fromarray(pair), (4, y + 13))
            y += pair.shape[0] + 14
        sheet.save(os.path.join(outdir, f'sheet_{s // per:02d}.png'))
    print(len(rows), 'rendered')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if sys.argv[1] == 'preview':
        preview(sys.argv[2], sys.argv[3:])
