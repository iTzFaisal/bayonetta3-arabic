# iTzFaisal-Arabic: Bayonetta 3 (Switch) in Arabic

An unofficial fan localization that replaces **English** with **العربية** in **Bayonetta 3**: all cutscene and in-game
subtitles, menus, options, HUD, tutorials, item / weapon / accessory / skill descriptions, the Archives (character,
demon, angel, Homunculi and lore files), and the 191 name cards used in the Archives.

Title ID `01004A4010FEA000`, built for and tested with **v1.2.0** (update `01004A4010FEA800`, v131072). You need your
own copy of the game.

<div dir="rtl">

## بالعربية

**⬇️ [حمّل التعريب من صفحة الإصدارات](https://github.com/iTzFaisal/bayonetta3-arabic/releases/latest)**

تعريب غير رسمي للعبة **Bayonetta 3** على نينتندو سويتش، يحلّ محلّ اللغة الإنجليزية ويشمل:

- الترجمة النصية كاملة: 4,586 نصًا فريدًا في المشاهد السينمائية والداخلية، والقوائم والخيارات، وواجهة اللعب (HUD)، والدروس، وأوصاف الأسلحة والأدوات والإكسسوارات والمهارات، وملفات الأرشيف (الأناتوميا، الشخصيات، الشياطين، الملائكة، الهومونكولي، الملاحظات).
- 191 بطاقة اسم من بطاقات اللعبة أُعيد رسمها بالعربية بأسلوب الأصل: أسماء الشخصيات وألقابها، وأسماء الملائكة الذهبية، والشياطين الحمراء، وأسماء الهومونكولي، إلخ.
- الخطوط: Markazi Text لنصوص اللعبة، وEl Messiri للقوائم والبطاقات، وAref Ruqaa للألقاب الزخرفية.

**طريقة التثبيت على محاكي Eden:**

1. حمّل الملف `iTzFaisal-Arabic.zip` من [صفحة الإصدارات](https://github.com/iTzFaisal/bayonetta3-arabic/releases/latest) وفك ضغطه.
2. في Eden، انقر بالزر الأيمن على اللعبة واختر **Open Mod Data Location**.
3. الصق المجلد `iTzFaisal-Arabic` في المجلد الذي يُفتح.
4. شغّل اللعبة ولغة النظام هي **الإنجليزية** (الإعداد الافتراضي). اللعبة يجب أن تكون محدّثة إلى الإصدار **1.2.0**.

لإزالة التعريب، احذف المجلد. لا يعدّل التعريب أي ملف من ملفات اللعبة الأصلية، والأصوات تبقى كما هي.

</div>

## Install

**Eden and other yuzu-based emulators:**

1. Download `iTzFaisal-Arabic.zip` from the [releases page](https://github.com/iTzFaisal/bayonetta3-arabic/releases/latest) and extract it.
2. Right-click Bayonetta 3 in the game list and choose **Open Mod Data Location**.
3. Paste the whole `iTzFaisal-Arabic` folder into the folder that opens.
4. Start the game with the system language set to **English** and the game updated to **v1.2.0** (update `01004A4010FEA800`).

**Ryujinx:** right-click the game → **Open Mods Directory** and paste the `iTzFaisal-Arabic` folder there.

**Console (Atmosphère), untested:** copy `iTzFaisal-Arabic/romfs` to `sd:/atmosphere/contents/01004A4010FEA000/romfs` and set the system language to English.

To update, delete the old `iTzFaisal-Arabic` folder before pasting the new one. To uninstall, delete the folder.

## What is in the mod

The mod is a single file, `romfs/ui_001.pkz`, that contains **only the 240 files this project rebuilds**: 35 text
files, 4 menu files (+ atlas), 3 global fonts and the 191 name-card images. Bayonetta 3 loads any extra `.pkz` placed
in the RomFS root and lets its entries override the game's own files of the same name, so every other file is read
from your own copy of the game.

## Status

- All text (4,586 unique strings: 35 PTD files and 4 menu MCD files) is translated, and 191 of the 194 English name
  cards are redrawn (the 3 serial-code cards are identical in every language).
- Checked in-game: title screen, main menu, Options (tabs, controller diagram, camera, sound), difficulty select and
  its descriptions, pause menu, chapter menu and chapter select, HUD labels and button hints, movie and in-game
  subtitles, the Archives (Anatomia Complex entry for Stratus and Characters entry for Rodin, with the redrawn name
  cards) and the tutorial pop-ups.
- **Not fully checked in-game:** later chapters, the Gates of Hell shop screens, results screens, the Gallery, the
  skill descriptions (wrapped to the box like the rest), and some option sub-pages. Every image was checked against
  the original offline, but not each one on screen. Some cutscene lines were translated without seeing the scene, so
  an occasional "you" may have the wrong gender.
- Left in English: the BAYONETTA 3 logo, the copyright lines, staff credits and role names, the Homunculi serial
  codes (DCH-AN-...), some decorative text in the game's fantasy script, and a few short on-screen texts baked into
  images that are outside the Archives. Audio (English voices) is not changed.

Found a mistake? Open an issue with a screenshot.

## Build from source

Requires [uv](https://docs.astral.sh/uv/) and your own copy of the game (base NSP + v1.2.0 update NSP). Developed on
Windows; the commands below work in Git Bash.

```sh
export PYTHONUTF8=1
uv sync
# 1. dump the archives of your copy (needs prod.keys in your emulator's keys folder)
uv run tools/romfs_dump.py --title-id 01004A4010FEA000 --nsp "path/to/base.nsp" --nsp "path/to/update.nsp" \
    --out work/rom --pkz-index work/pkz_index.tsv
uv run tools/extract_text.py        # -> text/en.json + work/occ.json (needs work/x extracted from Text/ui/font/miscTex pkz)
# 2. build (about 40 seconds)
uv run tools/build_mod.py           # text + cards + fonts + pack -> dist/iTzFaisal-Arabic/romfs/ui_001.pkz
uv run tools/build_mod.py release   # -> dist/iTzFaisal-Arabic.zip + .sha256
```

`uv run tools/check_ar.py text/ar_*.json` validates the translation (0 errors before building).
`uv run tools/preview.py out.png "نص عربي"` renders subtitle/description text through the built font like the game.
`uv run tools/misc_build.py preview work/shots/misc_prev` makes before/after sheets of the redrawn name cards.

## Edit the translation

| What | Where |
|---|---|
| Subtitles, menus, descriptions | `text/ar_00..22.json` (id → Arabic; English is regenerated into `text/en.json`; `\n` = line break, `[BTN:ZR ]` / `[ICON:PUNCH ]` / `[KC:B_AVOID ]` = inline button/icon tokens, `{b:N}`/`{x8006:1}` = menu button/highlight tokens) |
| Corrections | `text/fixups.json` (`replace` pairs for every string, or whole `id` replacements) |
| Names glossary | `text/glossary_names.json` |
| Style guide and glossary | `text/GUIDE.md` |
| Name-card images | `text/ui/misc.json` (key → en + ar; keys are the `miscTex_000.pkz` image names) |

After editing text, run `uv run tools/check_ar.py text/ar_*.json` (0 errors) and rebuild.

## How it works

- **Container:** the mod supplies one extra archive, `romfs/ui_001.pkz`, holding only the files it changes. Bayonetta 3
  merges any extra `.pkz` in the RomFS root over the game's own archives by path (loose files are ignored), so our
  `Text/...`, `font/...`, `ui/...` and `miscTex/...` entries replace the originals. Entries are stored uncompressed
  (`None`).
- **PTD text (subtitles, descriptions, lore, tutorials, names):** the engine draws text glyph by glyph from three
  global FTB bitmap fonts with no shaping or bidi. Each Arabic string is converted to visual-order Arabic presentation
  forms, punctuation inside Arabic lines is swapped for private-use look-alike glyphs (the engine's line-breaking
  rules otherwise merge lines that start with a period), and the Arabic glyphs (one per presentation form, drawn in
  context with HarfBuzz) are added to the free space of each font's last texture page, re-encoding only the touched
  BC3 rows. Glyphs are sized to fit the font cell (so three-line subtitles keep all their lines), and the engine
  advances by `glyph width − spacing` (10 px in fonts 1/2). Long paragraphs are wrapped to the box width in
  `tools/boxwidth.json` (measured from the Japanese text, which is hand-broken to fill each box), and multi-line
  strings are right-aligned with invisible spacer glyphs.
- **MCD menus:** menu texts are shaped with HarfBuzz and rasterised as whole lines into each file's own glyph atlas,
  cut into slices padded for the engine's fixed 8-unit spacing; the atlas is repacked and right-alignment spacers are
  added for multi-line paragraphs.
- **Name cards (`miscTex/<dir>/USen_*.dtt`, BC3 XT1 textures):** each card is redrawn in the style measured from the
  English original (fill colour and gradient, outline/glow, cap height) and centred in the original spot. El Messiri
  is used for names, titles and Homunculi; Aref Ruqaa for the ornamental gold and red titles. The Greek β of
  "Bayonetta β1" is copied as a bitmap from the original card (it is not in the Arabic fonts).
- **Fonts:** Markazi Text (text), El Messiri (menus and cards), Aref Ruqaa (ornamental titles).

## License

- Everything in this project (code in `tools/`, the Arabic translation and guides in `text/`): [CC BY-NC-SA 4.0](LICENSE) (Attribution-NonCommercial-ShareAlike 4.0 International), to the extent of the authors' own rights
- Fonts (`fonts/`): Markazi Text, El Messiri and Aref Ruqaa, SIL Open Font License 1.1 (license texts alongside)

Bayonetta 3 and its content belong to SEGA, PlatinumGames and their respective owners. This project is not
affiliated with or endorsed by them or Nintendo. This repository contains no game files or keys; please don't ask for
them. The release archive contains only the project's own rebuilt files (plus documentation and licenses).
