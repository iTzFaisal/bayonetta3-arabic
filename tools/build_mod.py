"""Build the Arabic mod: dist/iTzFaisal-Arabic/romfs/<PKZ_NAME>.pkz holding only the files we change.

  uv run tools/build_mod.py [--extra work/p4_ar.json] [--out dist/iTzFaisal-Arabic]

Translations: text/en.json ids -> text/ar_*.json (+ text/fixups.json, + --extra files for tests), Arabic in logical
order. MCD (menus) are shaped and sliced into each file's own atlas by mcd_build; PTD text is shaped to visual-order
presentation forms and drawn with the global FTB fonts (fonts built by ftb_build).
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ftb_build  # noqa: E402
import mcd_build  # noqa: E402
import misc_build  # noqa: E402
import pkz  # noqa: E402
import ptd  # noqa: E402
from arabic_visual import convert  # noqa: E402
from dat import Dat  # noqa: E402

PKZ_NAME = 'ui_001'   # any extra archive overrides the game's entries of the same name (tested in Eden)


def load_translations(extra=()):
    en = json.load(open('text/en.json', encoding='utf-8'))
    ar = {}
    for f in sorted(glob.glob('text/ar_*.json')):
        ar.update(json.load(open(f, encoding='utf-8')))
    if os.path.exists('text/fixups.json'):
        fx = json.load(open('text/fixups.json', encoding='utf-8'))
        ar.update(fx.get('id', {}))
    for f in extra:
        ar.update(json.load(open(f, encoding='utf-8')))
    return en, {k: v for k, v in ar.items() if k in en and v}


def build_mcd(en, ar, files, report):
    occ = json.load(open('work/occ.json', encoding='utf-8'))
    by_dat = {}
    for o in occ:
        if o[0] == 'mcd' and o[-1] in ar:
            by_dat.setdefault(o[1], {})[en[o[-1]]] = ar[o[-1]]
    for p, tr in sorted(by_dat.items()):
        dtt = p[:-4] + '.dtt'
        r = mcd_build.build(open(p, 'rb').read(), open(dtt, 'rb').read(), tr, report)
        if r:
            name = 'ui/' + os.path.basename(p)
            files[name] = r[0]
            files[name[:-4] + '.dtt'] = r[1]
            print(f'  mcd {name}: {len(tr)} texts')


PTD_TOKEN = re.compile(r'\[(?P<k>[A-Z_]+):(?P<v>[^\]]*)\]')   # [BTN:A ] [ICON:PUNCH ] [KC:B_AVOID ]: icons
FONTS = (1, 2, 3)    # global fonts English text uses (4/5 Chinese, 6-8 Korean, 9/10 Traditional Chinese)


ARABIC_CHARS = re.compile('[\u0600-\u06ff\ufb50-\ufdff\ufe70-\ufeff]')
TAG_SPLIT = re.compile(r'(\[[A-Z_]+:[^\]]*\])')


BOX = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'boxwidth.json')))
BOX_DEFAULT = 400


def box_group(stem, label):
    """label group -> key of boxwidth.json (made by work/boxwidth.py from the Japanese text, which is hand-broken to
    fill each box: the widest Japanese lines give the box width in font 2 texels)."""
    if stem.startswith('chapter') or stem.startswith('common'):
        return 'SUBS'
    return stem + ':' + re.sub(r'(_?[0-9]+[A-Za-z]?)+$', '', re.sub(r'_[0-9A-Z]{1,3}_[0-9]+.*$', '', label))


def vwidth(logical):
    return ftb_build.line_width(2, convert(logical, token_re=PTD_TOKEN, state_keys=(), number_keys=(), word_keys=())
                                .translate(ftb_build.PUNCT_MAP), PTD_TOKEN)


# Only prose descriptions are wrapped by us (the engine's own auto-wrap breaks RTL order). Names, list labels,
# HUD action-guide rows, skill command lines etc. must stay on one line (the game gives them a wider area).
WRAP_GROUPS = re.compile(r'^(core_pln:(COP_TUTO_DETAIL|COP_SHOP_IT|COP_DETAIL_\w+|CORE_\w+_DETAIL|COP_WITCHHEART_GUIDE|'
                         r'COP_MOONPEARL_GUIDE|COP_OPTION_WARNING|COP_SUB_DTUTORIAL_GUIDE)|core_pln_link:COP_DETAIL_\w+)$')
UNIT = re.compile(r'\[[A-Z_]+:[^\]]*\]|\S+')   # tokens (may contain a space before ']') are atomic


def wrap_line(line, box, report=None):
    if not ARABIC_CHARS.search(line) or vwidth(line) <= box:
        return [line]
    out, cur = [], ''
    for u in UNIT.findall(line):
        cand = u if not cur else cur + ' ' + u
        if cur and vwidth(cand) > box:
            out.append(cur)
            cur = u
        else:
            cur = cand
    out.append(cur)
    if report is not None:
        report['wrapped'] = report.get('wrapped', 0) + 1
    return out


def wrap(ar, group, report=None):
    """Break logical Arabic lines wider than the group's box at spaces."""
    box = BOX.get(group, BOX_DEFAULT)
    if group.startswith('core_pln:SK_DETAIL'):
        # header block (command line + "(Demon ... Skill)" tag) stays as written, only the description wraps
        if '\n\n' not in ar:
            return ar
        head, body = ar.split('\n\n', 1)
        out = []
        for line in body.split('\n'):
            out += wrap_line(line, box, report)
        return head + '\n\n' + '\n'.join(out)
    if not WRAP_GROUPS.match(group):
        return ar
    out = []
    for line in ar.split('\n'):
        out += wrap_line(line, box, report)
    return '\n'.join(out)


def ptd_visual(ar):
    """logical Arabic -> visual presentation forms, CRLF lines. Latin punctuation inside Arabic lines becomes private-use
    look-alikes (ftb_build.PUNCT): the engine applies Japanese line rules (kinsoku), and a line that starts with '.'
    (the logical end of an RTL line) gets merged into the previous one."""
    v = convert(ar, token_re=PTD_TOKEN, state_keys=(), number_keys=(), word_keys=())
    out = []
    for line in v.split('\n'):
        if ARABIC_CHARS.search(line):
            line = ''.join(p if TAG_SPLIT.fullmatch(p) else p.translate(ftb_build.PUNCT_MAP)
                           for p in TAG_SPLIT.split(line))
        out.append(line)
    # The engine left-aligns lines: pad shorter Arabic lines on the (visual) left so all end at the same right edge.
    # Widths are measured in font 2 (subtitles / descriptions); font 1 Arabic has nearly the same advances.
    if len(out) > 1 and ARABIC_CHARS.search(v):
        ws = [ftb_build.line_width(2, L, PTD_TOKEN) for L in out]
        full = max(ws)
        out = [ftb_build.spacers(full - w) + L if L and ARABIC_CHARS.search(L) else L for L, w in zip(out, ws)]
    return '\r\n'.join(out)


def build_ptd(en, ar, files, report):
    occ = json.load(open('work/occ.json', encoding='utf-8'))
    by_file = {}
    for o in occ:
        if o[0] == 'ptd' and o[-1] in ar:
            stem = os.path.basename(o[1])[:-len('_USen.bin')]
            grp = box_group(stem, o[2])
            by_file.setdefault(o[1], {})[o[2]] = ptd_visual(wrap(ar[o[-1]], grp, report))
    chars = set()
    for p, tr in sorted(by_file.items()):
        t = ptd.Ptd(open(p, 'rb').read())
        h, rows = t.columns[0]
        ids = {v: k for k, v in t.name_of.items()}
        new = [(lh, tr.get(t.name_of[lh], s)) for lh, s in rows]
        t.columns[0] = (h, new)
        for v in tr.values():
            chars |= set(PTD_TOKEN.sub('', v))
        name = p.split('work/x/', 1)[1]
        files[name] = t.build()
        print(f'  ptd {name}: {len(tr)} texts')
    report['ptd_chars'] = len(chars)
    return chars


def build_fonts(files, chars):
    for n in FONTS:
        stem = f'font_{n:02d}'
        d, t, recs = ftb_build.build(open(f'work/x/font/{stem}.dat', 'rb').read(),
                                     open(f'work/x/font/{stem}.dtt', 'rb').read(), n)
        files[f'font/{stem}.dat'] = d
        files[f'font/{stem}.dtt'] = t
        print(f'  font {stem}: +{len(recs)} glyphs')
    have = set()
    import ftb
    f = ftb.Ftb(Dat(files['font/font_01.dat']).get('font_01.ftb'))
    have = {chr(g[0]) for g in f.glyphs}
    missing = sorted(c for c in chars if c not in have and c not in '\r\n')
    if missing:
        print('  MISSING in font_01:', ''.join(missing), [hex(ord(c)) for c in missing][:20])


def release():
    """zip for the GitHub release: iTzFaisal-Arabic/ (romfs/ui_001.pkz only) + README + licenses + .sha256"""
    import glob
    import hashlib
    import zipfile
    dst = 'dist/iTzFaisal-Arabic.zip'
    items = []
    for p in sorted(glob.glob('dist/iTzFaisal-Arabic/**/*', recursive=True)):
        if os.path.isfile(p):
            items.append((p, p.split('dist/', 1)[1].replace(os.sep, '/')))
    for p in ['README.md', 'LICENSE'] + sorted(glob.glob('fonts/*OFL*')):
        if os.path.isfile(p):
            items.append((p, 'licenses/' + os.path.basename(p)))
    with zipfile.ZipFile(dst, 'w', zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for p, arc in items:
            z.write(p, arc)
    h = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
    open(dst + '.sha256', 'w').write(f'{h}  {os.path.basename(dst)}\n')
    print(f'release: {dst} ({len(items)} files, {os.path.getsize(dst) >> 20} MiB, sha256 {h[:16]}...)')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--extra', action='append', default=[])
    ap.add_argument('--out', default='dist/iTzFaisal-Arabic')
    ap.add_argument('--release', action='store_true', help='also zip dist/iTzFaisal-Arabic.zip (+ README, licenses)')
    a = ap.parse_args()
    t0 = time.time()
    en, ar = load_translations(a.extra)
    print(f'{len(ar)}/{len(en)} strings translated')
    files = {}
    report = {}
    build_mcd(en, ar, files, report)
    chars = build_ptd(en, ar, files, report)
    build_fonts(files, chars)
    if os.path.exists('text/ui/misc.json'):
        misc_build.build(files, report)
    out = Path(a.out)
    shutil.rmtree(out, ignore_errors=True)
    pkz.write_new(files, out / 'romfs' / f'{PKZ_NAME}.pkz')
    print(f'{len(files)} files -> {out}/romfs/{PKZ_NAME}.pkz  {report}  ({time.time() - t0:.1f} s)')
    if a.release:
        release()


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
