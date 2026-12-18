# Bayonetta 3 (Switch) Arabic mod

<!-- Project memory for future sessions. Keep it current: commands, data flow, what breaks. -->

Title `01004A4010FEA000`, game version **1.2.0** (base v65536 + update `01004A4010FEA800` v131072). Replaces
**English (US)** with Arabic: PTD text (subtitles, descriptions) via the global FTB fonts, MCD menus via shaped
slices, and the 194 language name cards in `miscTex_000.pkz` (Archives / Anatomia Complex / Characters pages,
`miscTex/<dir>/USen_<key>.dat|.dtt`). Staff credits (`ui_event_us` messevent.mcd) stay English. All 4,586 strings
translated (chunks 00-22, glossary 807 names).
Mod name `iTzFaisal-Arabic`. Follow `text/GUIDE.md` for any text. Reference projects: `../bayonetta2-arabic`,
`../bayonetta-arabic`. B3 RE notes: https://raw.githubusercontent.com/Zexyen/Witch-Time/main/docs/RE_NOTES.md

## Running the tools
- Run from the repo root with `uv run` and `PYTHONUTF8=1`. Write scripts containing Arabic with a file tool, not
  shell heredocs.
```sh
uv run tools/build_mod.py [--extra work/p4_ar.json]   # -> dist/iTzFaisal-Arabic/romfs/ui_001.pkz (~40 s)
uv run tools/check_ar.py text/ar_*.json   # must show 0 errors (tokens [..] and {..} checked by default)
uv run tools/preview.py out.png "<نص>\n<سطر>" [--font 2]   # PTD text through the built FTB font like the game
uv run tools/ftb_build.py preview 1 out.png "<نص>"        # raw font preview (no punctuation / alignment)
uv run tools/misc_build.py preview work/shots/misc_prev [KEYREGEX]   # before/after sheets of the miscTex name cards
```
- Dump: `tools/romfs_dump.py` (sparse NCA support in `tools/switchfs.py`); `--pkz-index` lists all 18,732 entries.
- Extract: `tools/extract_text.py` -> `text/en.json` (4,586 unique strings) + `work/occ.json` (occurrences).
- Chunks: `uv run tools/split_chunks.py text/en.json --sort --names-max 60 --names-key '^(core_name|core_name_link|hud_actguide|ui_[a-z]+_us)/|^core_pln/[A-Z_]*(NAME|HEAD|ARTS|WEIGHT|SIZE|CLASS|BIRTH|TITLE|COND|CORE_HOMUN_[0-9]|CORE_BEAST_[0-9])'`
  (`--sort` keeps subtitle conversations in order; names first in chunks 00-02).

## Data flow
- `work/rom/*.pkz` (Text_000, font_000, ui_000, root_000, event_002, miscTex_00x) -> `work/x` (extracted) ->
  `text/en.json` -> `text/chunk_NN.json` -> `text/ar_NN.json` (+ `text/fixups.json`) -> `dist/`.
- Edit `text/` or `tools/`, never `dist/`.
- `work/`, `text/en.json`, `text/chunk_*.json` are game content: git-ignored, never committed or published.
- Distribution: ONE extra pkz `romfs/ui_001.pkz` holding only our files (`Text/...`, `font/font_0N.dat|dtt`,
  `ui/ui_*_us.dat|dtt`, `miscTex/<dir>/USen_*<key>.dtt`). Any extra pkz in the RomFS root overrides the game's
  entries of the same name, across archives. Loose RomFS files are ignored. Entries stored with codec None.

## Text locations
- PTD (`Text_000.pkz`): `Text/CHAPTER/*_ev|_ta` (cutscene / talk subtitles incl. movie subs), `Text/UI/core_pln`,
  `core_name`, `hud_actguide`. Bytes +0x26; label hash `crc32(lower(name)) & 0x7fffffff`. Columns Text, CharName.
- MCD (`ui_000.pkz`): `ui/ui_{menu,core,hud,title}_us.dat` (mcd + wta) + `.dtt` (wtp atlas).
- Language images: 194 USen cards in `miscTex_000.pkz` (dirs chara_name / enemy_name_{angel,deamon,homun,other}).
  Translations: `text/ui/misc.json` {key: {"en","ar"}} (PTD core_name/<key> where a label exists + work/misc_manual.json
  for the 93 image-only strings). Key -> text: the Archives menu (sub-screen via "-" in gameplay, tab الأرشيف): book
  "Anatomia Complex" = enemy cards, "Characters" = chara cards. `misc_build.py` redraws each card in the style
  measured from the English original (sprite_art.Style, copied from B2): El Messiri for names/aliases/classes,
  Aref Ruqaa for gold (angel/golem names) and red (beast/demon) deco titles. The family's English font sizes/baselines
  vary; we centre the Arabic ink in the original bbox. β (Bayonetta β1...) is not in the Arabic fonts: its bitmap is
  cropped from the same-family original via sprite_art's {x0,y0,x1,y1} icon (put the placeholder AFTER the digit so
  the RTL reversal shows βN). Cards wider/taller than the canvas are re-rendered smaller. DCH-AN-... serial codes
  are left untouched. 191 built (3 codes skipped).

## Easy to break
- Translations are keyed by `<stem>/<label>` (PTD) and `ui_xxx_us/<label>` (MCD); see extract_text.py. Changing
  extraction order or filtering silently attaches text to the wrong lines.
- Keep Arabic in logical order in JSON; the builder shapes and reverses. Don't pre-shape, and don't add RLM/LRM or kashida.
- PTD / FTB (tools/ftb_build.py, build_mod.ptd_visual):
  - English uses FTB fonts 1, 2, 3 (4/5 SC, 6-8 KR, 9/10 TC). Glyphs added in free space of the last texture page;
    only touched BC3 rows are re-encoded. Engine advance = width - SPACING: font 1/2 = 10 (font 2 measured), font 3 = 0
    (unverified).
  - Glyph height MUST equal the font cell (41/41/20). Taller glyphs made subtitles drop their 3rd line. Arabic is
    scaled to fit the cell (`fit()`), with its own baseline.
  - U+E0xx code points render as U+FFFD (reserved by the engine). Our private glyphs live at U+F710.. (punctuation
    look-alikes, `PUNCT`) and U+F7F0.. (transparent spacers), calibration bars at U+E1F0..
  - Latin punctuation inside Arabic lines is swapped to look-alikes: the engine's kinsoku rules otherwise merge a
    line starting with '.' into the previous one.
  - The engine left-aligns lines; the builder prepends spacers so lines right-align (PER_CHAR = 1.6 measured).
  - The engine also AUTO-WRAPS long paragraphs, which breaks RTL order. build_mod.wrap() breaks Arabic lines at spaces
    to the box width in `tools/boxwidth.json` (work/boxwidth.py: widest Japanese lines per label group, which are
    hand-broken to fill the box; fall back to the widest English line for single-line groups). Subtitles keep their
    explicit `\n` (checker enforces max lines/width). ~92 strings still had to wrap because Arabic ran wider than any
    English in that field (candidate for shortening via text/fixups.json).
- MCD (tools/mcd_build.py): one shaped slice per run, advance = width - 8 (`SPACING=8`). The engine centres a glyph
  vertically on its line, so slices get `EXTRA` = `ABOVE` = 14 rows below/above (dots below, hamza above). Glyph
  fields above/below changed nothing. Font 7 = main menu font.

## Testing in the emulator
- Isolated Eden only (`work/eden_test`, made by mkeden.py). Never automate the user's own Eden profile.
- Deploy: `PYTHONUTF8=1 uv run work/deploy.py --title-id 01004A4010FEA000 --mod dist/iTzFaisal-Arabic --game
  "D:/Switch Games/Roms/BAYONETA3-(US)/Bayonetta 3 [01004A4010FEA000][v65536][US][Base].nsp" --wait 75`; drive with
  `work/ctl.py` (c=A, x=B, v=X, z=Y, e=R, q=L, t=ZR, r=ZL, m=+, n=-, arrows, `shot:NAME`, numbers = seconds),
  screenshots in `work/shots/`.
  Title -> `c 4` main menu; NEW GAME -> `c 4` difficulty; prologue subtitles: `c 3 c 3 c 3 c 3 c 8`.
  In-game: menu `m` (pause: Photo Mode/Options/Title Screen; during cutscenes: Resume/Skip — `m 2 down 1 c` skips).
  Chapter menu (after skipping the first cutscene): `n` opens Chapter Select (map nodes, `c` = ابدأ). In gameplay `-`
  (`n`) opens the Subscreen: tabs العتاد / الأرشيف; in الأرشيف pick a book (L/R change book when inside). Archives is
  where the miscTex name cards show (Anatomia Complex = enemies, Characters = Rodin/Bayonetta...). The test save is
  at the game start; only a few archive entries are unlocked.
- The image reader often reports a fresh screenshot as missing: read it again.
- `work/eden_test` holds copied keys: delete it when finished (done after the v1.0 release; recreate with mkeden.py to
  test again). Release: `uv run tools/build_mod.py --release` -> dist/iTzFaisal-Arabic.zip (+ README, licenses,
  .sha256); published at https://github.com/iTzFaisal/bayonetta3-arabic/releases/tag/v1.0 (tag v1.0, repo public).
