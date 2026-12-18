"""Render Arabic PTD text (subtitles, descriptions) through the built FTB font, like the game draws it.

  uv run tools/preview.py out.png "نص عربي\nسطر ثان" [--font 2]

Same conversion as the builder (build_mod.ptd_visual: visual order, punctuation look-alikes, right-align spacers),
then glyph by glyph with the engine's advance (width - SPACING). Lines are \\n in the argument.
"""
import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_mod  # noqa: E402
import ftb_build  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('text')
    ap.add_argument('--font', type=int, default=2, choices=(1, 2, 3))
    ap.add_argument('--scale', type=int, default=2)
    a = ap.parse_args()
    text = a.text.replace('\\n', '\n')
    ftb_build.preview(a.font, build_mod.ptd_visual(text), a.out, scale=a.scale, visual=True)
    print(a.out)


if __name__ == '__main__':
    main()
