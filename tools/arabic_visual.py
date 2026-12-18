"""Arabic shaping + bidi for game text engines that only draw left-to-right and know nothing about Arabic.

convert(text) takes a translated string in LOGICAL order (as the translator wrote it) and returns it in
VISUAL order using Arabic Presentation Forms (U+FB50-U+FDFF, U+FE70-U+FEFF), so a plain LTR engine draws it
correctly if its font has those glyphs. Origin: smp-jamboree/tools/arabic.py (shipped, tested in-game).

Engine tags/placeholders stay atomic. Give a regex for them (default: `{key:value}` / `{key}` markup):
  - state keys (colour/size/font switches, e.g. {c:ff0000ff} ... {c:000000ff}) are re-emitted along the
    visual order, so coloured words stay coloured after reversal;
  - number keys behave like digits (stay LTR inside Arabic); word keys behave like an Arabic word;
  - every other token is a neutral object (icons, pauses, sound events).
  - plural tokens {p:form1|form2} get each form converted.

Use as a module (copy next to your tools) or CLI:
  python arabic_visual.py "مرحبا {v1:00cd}!"          -> prints visual text + code points
  python arabic_visual.py --newline "|" "سطر|سطر"
  python arabic_visual.py --selftest

Pre-shaping is only right when the engine does NOT shape Arabic itself. Check first (references/arabic-rendering.md).
"""
import re
import sys
import unicodedata

DEFAULT_TOKEN_RE = re.compile(r"\{(?P<k>[A-Za-z]\w*)(?::(?P<v>[^{}]*))?\}")

# joining types: D dual, R right-joining, U non-joining
R_JOIN = set("آأؤإادذرزوةٱڈڑژ")
D_JOIN = set("ئبتثجحخسشصضطظعغـفقكلمنهيىپچکگیڤ")
HARAKAT = re.compile("[ً-ٰٟۖ-ۭ]")
CONTROL = re.compile("[‎‏‪-‮⁦-⁩ـ]")  # bidi marks, tatweel: never wanted
ARABIC = re.compile("[؀-ۿ]")


def _forms():
    tbl = {}
    for cp in list(range(0xFE70, 0xFEFD)) + list(range(0xFB50, 0xFC00)):
        m = re.match(r"<(isolated|final|initial|medial)> (.*)", unicodedata.decomposition(chr(cp)))
        if m:
            base = "".join(chr(int(x, 16)) for x in m.group(2).split())
            tbl.setdefault(base, {}).setdefault(m.group(1), chr(cp))
    return tbl


FORMS = _forms()
LAM_ALEF = {"آ", "أ", "إ", "ا"}
OBJ = "￼"


def jt(ch):
    return "D" if ch in D_JOIN else "R" if ch in R_JOIN else "U"


def shape(chars):
    """chars: list of 1-char strings (OBJ for tokens). -> [(presentation char, source index)];
    lam+alef become one ligature item."""
    out, n, i = [], len(chars), 0

    def prev_joins(k):
        return k > 0 and jt(chars[k - 1]) == "D"

    while i < n:
        c = chars[i]
        t = jt(c)
        if t == "U":
            out.append((FORMS.get(c, {}).get("isolated", c), i))
            i += 1
            continue
        if c == "ل" and i + 1 < n and chars[i + 1] in LAM_ALEF:
            out.append((FORMS[c + chars[i + 1]]["final" if prev_joins(i) else "isolated"], i))
            i += 2
            continue
        jp = prev_joins(i)
        jn = t == "D" and i + 1 < n and jt(chars[i + 1]) in ("D", "R")
        form = {(False, False): "isolated", (True, False): "final", (False, True): "initial", (True, True): "medial"}[(jp, jn)]
        fm = FORMS.get(c, {})
        out.append((fm.get(form) or fm.get("isolated") or c, i))
        i += 1
    return out


MIRROR = dict(zip("()[]<>{}«»", ")(][><}{»«"))


def levels(types):
    """Simplified UBA for an RTL paragraph. types: bidi classes -> levels (1 = RTL, 2 = LTR)."""
    t, n = list(types), len(types)
    for i in range(1, n - 1):
        if t[i] in ("ES", "CS") and t[i - 1] == "EN" and t[i + 1] == "EN":
            t[i] = "EN"
    for i in range(n):
        if t[i] == "ET":
            j = i
            while j < n and t[j] == "ET":
                j += 1
            if (i and t[i - 1] == "EN") or (j < n and t[j] == "EN"):
                for k in range(i, j):
                    t[k] = "EN"
    last = "R"
    for i in range(n):
        if t[i] in ("L", "R"):
            last = t[i]
        elif t[i] == "EN" and last == "L":
            t[i] = "L"
    i = 0
    while i < n:
        if t[i] not in ("L", "R", "EN"):
            j = i
            while j < n and t[j] not in ("L", "R", "EN"):
                j += 1
            a = "L" if (t[i - 1] if i else "R") in ("L", "EN") else "R"
            b = "L" if (t[j] if j < n else "R") in ("L", "EN") else "R"
            for k in range(i, j):
                t[k] = "L" if a == b == "L" else "R"
            i = j
        else:
            i += 1
    return [1 if x == "R" else 2 for x in t]


def reorder(lv):
    idx = list(range(len(lv)))
    for level in (2, 1):
        i = 0
        while i < len(idx):
            if lv[idx[i]] >= level:
                j = i
                while j < len(idx) and lv[idx[j]] >= level:
                    j += 1
                idx[i:j] = idx[i:j][::-1]
                i = j
            else:
                i += 1
    return idx


def _key(m):
    return m.groupdict().get("k") or m.group(0)


def convert(text, token_re=DEFAULT_TOKEN_RE, state_keys=("c", "s", "f"), number_keys=("v0", "v2", "v3"),
            word_keys=("v1", "p"), newline="\n", keep_harakat=False):
    """logical-order string -> visual-order string with presentation forms. Strings without Arabic are returned unchanged."""
    if not ARABIC.search(text):
        return text
    text = CONTROL.sub("", text)
    if not keep_harakat:
        text = HARAKAT.sub("", text)
    matches = list(token_re.finditer(text)) if token_re else []
    default = {}
    for m in matches:
        if _key(m) in state_keys:
            default[_key(m)] = m.group(0)
    state = dict(default)
    lines, pos = [[]], 0
    for m in matches + [None]:
        seg = text[pos:m.start() if m else len(text)]
        parts = seg.split(newline)
        for pi, part in enumerate(parts):
            if pi:
                lines.append([])
            lines[-1].extend((ch, None, dict(state)) for ch in part)
        if m is None:
            break
        k = _key(m)
        if k in state_keys:
            state[k] = m.group(0)
        else:
            raw = m.group(0)
            if k == "p" and m.groupdict().get("v") is not None:
                raw = "{p:%s}" % "|".join(convert(f, None, newline="\0") for f in m.group("v").split("|"))
            lines[-1].append((OBJ, (k, raw), dict(state)))
        pos = m.end()
    final_state = dict(state)
    emitted = dict(default)
    out_lines = []
    for items in lines:
        shaped = shape([c for c, _, _ in items])
        types = []
        for c, i in shaped:
            tok = items[i][1]
            if tok is not None:
                types.append("EN" if tok[0] in number_keys else "R" if tok[0] in word_keys else "ON")
            else:
                b = unicodedata.bidirectional(c)
                types.append({"AL": "R", "AN": "EN", "B": "WS", "S": "WS", "NSM": "ON", "BN": "ON"}.get(b, b))
        lv = levels(types)
        out = []
        for vi in reorder(lv):
            c, i = shaped[vi]
            _, tok, st = items[i]
            for k in state_keys:
                if st.get(k) is not None and st.get(k) != emitted.get(k):
                    out.append(st[k])
                    emitted[k] = st[k]
            if tok is not None:
                out.append(tok[1])
            else:
                out.append(MIRROR.get(c, c) if lv[vi] == 1 else c)
        out_lines.append("".join(out))
    res = newline.join(out_lines)
    for k in state_keys:  # restore the logical end state so following text is unaffected
        if final_state.get(k) is not None and emitted.get(k) != final_state[k]:
            res += final_state[k]
    return res


def visual_runs(text):
    """plain logical line -> [(substring, is_rtl)] in visual (left-to-right) order, for shaping each run with
    HarfBuzz in its own direction (font previews, rendering text into images)."""
    if not text:
        return []
    types = []
    for c in text:
        b = unicodedata.bidirectional(c)
        types.append({"AL": "R", "AN": "EN", "B": "WS", "S": "WS", "NSM": "ON", "BN": "ON"}.get(b, b))
    lv = levels(types)
    runs, start = [], 0
    for i in range(1, len(text) + 1):
        if i == len(text) or lv[i] != lv[start]:
            runs.append((text[start:i], lv[start] == 1))
            start = i
    return runs[::-1]


def needed_glyphs(visual_strings):
    """All characters the font must contain to draw these converted strings (tokens removed by caller)."""
    s = set()
    for t in visual_strings:
        s |= set(t)
    return s


def presentation_set():
    """Every presentation-form code point used for basic Arabic letters (good default glyph set to add to a font)."""
    out = set()
    for base, forms in FORMS.items():
        if all("ء" <= ch <= "ي" for ch in base):
            out |= {ord(v) for v in forms.values()}
    return sorted(out | {ord(c) for c in "،؛؟"})


def _selftest():
    assert convert("abc") == "abc"
    v = convert("لا")
    assert v == "ﻻ", v
    v = convert("سلام")  # س initial, لا final ligature, م isolated -> visual order reversed
    assert v == "ﻡﻼﺳ", [hex(ord(c)) for c in v]
    v = convert("كتب")  # ك initial, ت medial, ب final
    assert v == "ﺐﺘﻛ", [hex(ord(c)) for c in v]
    v = convert("عدد 25 نقطة")
    assert "25" in v, v
    v = convert("اضغط {i:e000} الآن")
    assert "{i:e000}" in v
    v = convert("{c:ff0000ff}أحمر{c:000000ff} عادي")
    # the red run must still wrap exactly the (reversed) red word
    red = v[v.index("{c:ff0000ff}") + 12:]
    assert red[:red.index("{c:000000ff}")] == convert("أحمر"), v
    v = convert("سطر|سطر", newline="|")
    assert v.count("|") == 1
    v = convert("لديك {v0:00cd} {p:عملة|عملات}")
    assert "{v0:00cd}" in v and "{p:" in v
    print("selftest ok")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args == ["--selftest"]:
        _selftest()
        sys.exit()
    nl = "\n"
    if args[:1] == ["--newline"]:
        nl, args = args[1], args[2:]
    for a in args:
        v = convert(a, newline=nl)
        print(v)
        print(" ".join(f"{ord(c):04X}" for c in v))
