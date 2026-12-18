"""Extract Bayonetta 3's English text into text/en.json (+ every occurrence into work/occ.json).

Two sources:
  MCD  ui/ui_*_us.dat  mess*.mcd   menus, HUD, title, core labels. Id '<dat stem>/<event name>' (+ '#<paragraph>').
       Tokens: newline = MCD line, ' ' = 0x8001 space, {b:N} = 0x8003 button icon, {xHHHH:N} = other control code.
       Skipped: ui_event (staff credits, stay English), ui_test (unused), system/CJK fonts.
  PTD  Text/**/<name>_USen.bin  'Text' column    subtitles, descriptions, tutorials, skills. Id '<name>/<label>'.
       Kept verbatim: \\r\\n line breaks become '\\n'; [BTN:A ], [ICON:PUNCH ], [KC:B_AVOID ] tags stay as they are.

Identical English shares the first id. Existing ids in text/en.json are never renumbered: new texts are appended.
"""
import collections
import glob
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from dat import Dat  # noqa: E402
import mcd  # noqa: E402
import ptd  # noqa: E402

SKIP_FONTS = {0, 19, 21, 23}          # system font / Chinese / Korean fonts: never translated
SKIP_DATS = {'ui_event_us', 'ui_test_us'}


def mcd_sources():
    out = []
    for p in sorted(glob.glob('work/x/ui/*_us.dat'), key=lambda s: s.replace('\\', '/').lower()):
        stem = os.path.basename(p)[:-4]
        if stem in SKIP_DATS:
            continue
        d = Dat(open(p, 'rb').read())
        for nm in d.names:
            if nm.endswith('.mcd'):
                out.append((p.replace('\\', '/'), nm))
    return out


def ptd_sources():
    return sorted((p.replace('\\', '/') for p in glob.glob('work/x/Text/**/*_USen.bin', recursive=True)),
                  key=str.lower)


def decode_line(m, units):
    """-> (text, Counter of fonts, ok); ok False if it contains glyphs we cannot represent"""
    s = []; fonts = collections.Counter(); i = 0; ok = True
    while i < len(units):
        c = units[i]
        if c == 0x8000:
            break
        a = units[i + 1]
        if c == 0x8001:
            s.append(' ')
        elif c == 0x8003:
            s.append('{b:%d}' % a)
        elif c >= 0x8000:
            s.append('{x%04x:%d}' % (c, a))
        else:
            f, ch, g = m.symbols[c]
            fonts[f] += 1
            if ch in (0x7b, 0x7d):
                ok = False
            s.append(chr(ch))
        i += 2
    return ''.join(s), fonts, ok


def para_text(m, pa):
    lines = []; fonts = collections.Counter(); ok = True
    for l in pa.lines:
        t, f, o = decode_line(m, l.units)
        lines.append(t); fonts.update(f); ok &= o
    return '\n'.join(lines), fonts, ok


def wanted(text, fonts):
    if not re.search('[A-Za-z]', text):
        return False
    if fonts and set(fonts) <= SKIP_FONTS:
        return False
    if any(0x3000 <= ord(c) <= 0xffef for c in text):
        return False
    return True


def ptd_text(s):
    return s.replace('\r\n', '\n')


def ptd_wanted(s):
    return bool(re.search('[A-Za-z]', re.sub(r'\[[^\]]*\]', '', s)))


def main():
    en = json.load(open('text/en.json', encoding='utf-8')) if os.path.exists('text/en.json') else {}
    by_text = {v: k for k, v in en.items()}
    occ = []

    def add(key, text, info):
        if text in by_text:
            tid = by_text[text]
        else:
            tid = key; n = 2
            while tid in en:
                tid = f'{key}@{n}'; n += 1
            en[tid] = text; by_text[text] = tid
        occ.append(info + [tid])

    # PTD first (names: core_name), then MCD
    for p in ptd_sources():
        stem = re.sub(r'_USen$', '', os.path.basename(p)[:-4])
        t = ptd.Ptd(open(p, 'rb').read())
        if not t.columns:
            continue
        for lh, s in t.columns[0][1]:
            if not s or not ptd_wanted(s):
                continue
            label = t.name_of[lh]
            add(f'{stem}/{label}', ptd_text(s), ['ptd', p, label])
    for p, nm in mcd_sources():
        m = mcd.parse(Dat(open(p, 'rb').read()).get(nm))
        names = {i: n.split(b'\0')[0].decode('cp932', 'replace') for h, i, n in m.events}
        stem = os.path.basename(p)[:-4]
        for mi, msg in enumerate(m.msgs):
            base = f'{stem}/{names.get(mi, "msg%d" % mi)}'
            for pi, pa in enumerate(msg.paras):
                text, fonts, ok = para_text(m, pa)
                if not ok or not wanted(text, fonts):
                    continue
                add(base if pi == 0 else f'{base}#{pi}', text,
                    ['mcd', p, nm, mi, pi, fonts.most_common(1)[0][0] if fonts else pa.font])
    os.makedirs('text', exist_ok=True)
    json.dump(en, open('text/en.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    json.dump(occ, open('work/occ.json', 'w', encoding='utf-8'), ensure_ascii=False)
    print(len(occ), 'occurrences', len(en), 'unique strings', sum(len(t) for t in en.values()), 'chars')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    main()
