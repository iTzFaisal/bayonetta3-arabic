"""Split the extracted English script into translation chunks.

  python split_chunks.py text/en.json [--out text] [--max 13000] [--names-max 48] [--names-key REGEX] [--tokens REGEX]

Input  text/en.json : {id: "english"}  or  {id: {"en": "english", ...}}   (ids unique, order = game order)
Output text/chunk_NN.json : {id: "english"}  (the translator writes text/ar_NN.json with the same ids)

Short, single-line strings ("names": items, characters, places, menu labels) go into the FIRST chunks, so they are
translated first and fixed in text/glossary_names.json before any dialogue uses them. --names-key limits names to
ids matching a regex (e.g. '^(im_item|im_chara)/'); otherwise every entry of <= --names-max visible chars without a
line break counts. The rest follows in game order, about --max visible characters per chunk (13000 worked well
for one translation subagent per chunk).

Exact-duplicate English strings are kept (ids differ); the translator should translate them identically.
"""
import argparse
import json
import os
import re
import sys

DEFAULT_TOKENS = r"\{[^{}]*\}|\[[^\[\]]*\]"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("en")
    ap.add_argument("--out", default=None)
    ap.add_argument("--max", type=int, default=13000)
    ap.add_argument("--names-max", type=int, default=48)
    ap.add_argument("--names-key", default=None)
    ap.add_argument("--no-names", action="store_true")
    ap.add_argument("--newline", default="\n")
    ap.add_argument("--tokens", default=DEFAULT_TOKENS)
    ap.add_argument("--sort", action="store_true", help="order entries by id (keeps subtitle conversations together)")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    tok = re.compile(a.tokens)
    nl = a.newline.encode().decode("unicode_escape")
    out = a.out or os.path.dirname(a.en) or "."

    raw = json.load(open(a.en, encoding="utf-8"))
    en = {k: (v["en"] if isinstance(v, dict) else v) for k, v in raw.items()}
    if a.sort:
        en = dict(sorted(en.items()))
    vis = lambda s: tok.sub("", s)  # noqa: E731
    keyrx = re.compile(a.names_key) if a.names_key else None

    def is_name(k, s):
        if a.no_names or nl in s or not vis(s).strip():
            return False
        if keyrx and not keyrx.search(k):
            return False
        return len(vis(s)) <= a.names_max

    names = {k: s for k, s in en.items() if is_name(k, s)}
    rest = {k: s for k, s in en.items() if k not in names}
    chunks, n_name_chunks = [], 0
    for gi, group in enumerate((names, rest)):
        cur, n = {}, 0
        for k, s in group.items():
            cur[k] = s
            n += len(vis(s))
            if n >= a.max:
                chunks.append(cur)
                cur, n = {}, 0
        if cur:
            chunks.append(cur)
        if gi == 0:
            n_name_chunks = len(chunks)
    for old in os.listdir(out):
        if re.fullmatch(r"chunk_\d+\.json", old):
            os.remove(os.path.join(out, old))
    for i, c in enumerate(chunks):
        with open(os.path.join(out, f"chunk_{i:02d}.json"), "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
    total = sum(len(vis(s)) for s in en.values())
    print(f"{len(en)} entries, {total} visible chars -> {len(chunks)} chunks "
          f"(names: {len(names)} entries in chunk_00..{n_name_chunks - 1:02d})" if n_name_chunks else
          f"{len(en)} entries, {total} visible chars -> {len(chunks)} chunks")


if __name__ == "__main__":
    main()
