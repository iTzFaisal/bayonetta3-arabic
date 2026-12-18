# Bayonetta 3 -> Arabic: translation guide

Game: Bayonetta 3 (PlatinumGames, Nintendo Switch). Stylish dark-fantasy action across the Multiverse. Homunculi,
man-made bioweapons led by Singularity, are destroying world after world. Viola, a punk Umbra Witch in training from
another universe, asks Bayonetta for help: with Jeanne, Luka (now the wolf-man Lukaon) and Rodin, Bayonetta travels
to other worlds with the scientist Sigurd to collect the Chaos Gears, meets her Alters (other-world Bayonettas),
and uses Demon Slave (summoning Infernal Demons) and Demon Masquerade (fusing with them). Sequel to Bayonetta 1 and
2: same names and terms where they recur (glossary).
Register: fluent, natural Modern Standard Arabic as in high-quality game/film localization, not literal.
Tone: elegant, witty, sharp sarcasm; innuendo stays witty; demons, angels, Singularity and myth narration are grand
and archaic; soldiers' radio chatter is short and military.
Mild profanity -> natural Arabic insults (تبًا، أيها الوغد، اللعنة، اللعين...), not obscene.
Keep UI strings short: they must fit small menu boxes.

## Characters (voice and grammatical gender)
Bayonetta = بايونيتا (female, id suffix BAYO): teasing, confident, elegant sarcasm. Real name Cereza = سيريزا;
 "Cerezita" (Luka's pet name) = سيريزيتا. Other-world Bayonettas (BET0..BET6, "Bayonetta β1".., "Bayonetta 1/2") are
 all female.
Viola = فيولا (female, id suffix GIRL): young punk Umbra Witch in training, brash, clumsy, impatient, rough street
 slang, often nervous; British-Japanese. Her Infernal Demon Cheshire = شيشاير (a giant cat; she also calls her
 sword Cheshire).
Jeanne = جان (female, JANN): proud, refined, cool; in her spy chapters terse and professional.
Luka (Redgrave) = لوكا (ريدغريف) (male, LUKA): dramatic journalist, flirty, comic; his wolf form Lukaon = لوكاون;
 "Strider" = الجوال.
Rodin = رودان (male, RODN): cool, deep, streetwise bartender/arms dealer, runs "The Gates of Hell" بوابات الجحيم.
Enzo = إنزو (male, ENZO): whiny, fast-talking, crude comic; wife Edna = إدنا; his kids.
Sigurd = سيغورد (male, DOCT/FIXR..): the gentle "professor"/"doctor" scientist (Connor Sigurd كونور سيغورد,
 Midmyers Sigurd ميدمايرز سيغورد). Bayonetta calls him "professor" = يا بروفيسور.
Singularity = سينغيولاريتي (male, BOS1..): grand, cold, sinister villain; "Alpha" = ألفا.
Rosa = روزا (female). Baal / Baal Zebul = بعل / بعل زبول (female demon queen, BAEL). Phantasmaraneae = فانتازمارانيا.
Infernal Demons that speak (PHAN Phantasmaraneae, SPHA...) are MASCULINE; they call Bayonetta "mistress" = سيدتي.
Bayonetta calls Viola "kitty" = يا قطتي (about her: القطة); Luka calls Viola "Violita" = فيوليتا.
Enochian incantations (summoning chants, Latin capitals) are written in Arabic letters, transliterated.
French words in Bayonetta β4 / Rosa's lines: Maîtresse سيدتي, maman ماما, Mon fille يا ابنتي, Merde سحقًا.
Narrator (NARR) = whoever speaks the cutscene (often Viola as a child, read context).
Soldiers (SDF*, FSL*, FSOL, CAPT) = male, short military radio talk ("Over." = حول, "Roger" = علم، "HQ" = القيادة).
Mind grammatical gender: Bayonetta, Viola, Jeanne, Rosa, Cereza, Baal and the Alters are addressed in the FEMININE.
The player in menus/tutorials is addressed in the masculine singular imperative (اضغط، اختر، استخدم), as is usual;
where a line clearly speaks to Bayonetta or Viola herself (Rodin's shop, demons' taunts), use the feminine.

## Writing rules
- NO tashkeel except tanween fath where natural (حقًا، شكرًا، جدًا). No shadda. No kashida/tatweel except بـ/لـ
  before a number or Latin word. No emoji. No RLM/LRM or other invisible marks.
- Arabic punctuation ، ؛ ؟ . Western digits 0-9. Ellipsis "...". Quotes «...» or straight "...". `!?` -> `؟!`.
- Write in normal logical order. The build tool does shaping and right-to-left reordering.
- Button names (A, B, X, Y, L, R, ZL, ZR, +, -) stay Latin. Roman numerals may stay.
- Real song titles (weapon names like "Colour My World", "Love Is Blue", "Scarborough Fair", "Dead End Express",
  "All 4 One"): transliterate them into Arabic letters (they're proper names in the game): كولر ماي وورلد، لوف إز بلو،
  سكاربورو فير، ديد إند إكسبرس، أول فور ون. Credits-like people's names (GLY_AUTHOR...) stay in Latin letters.
- Development leftovers ("test", "Dummy") and token-only entries: copy unchanged.

## Format rules (checked by tools/check_ar.py)
- `\n` is a line break.
  - Subtitles (`chapterNN_ev/`, `chapterNN_ta/`, `common/`, `common_ev/` ids): at most as many lines as the English,
    max 3, each line no longer than the longest English line (the checker enforces this). Balance the lines.
  - Descriptions (`core_pln/...DETAIL...`, tutorials, notes): `\n` there separates PARAGRAPHS (or an empty line
    `\n\n` separates blocks). Keep the same paragraph breaks and empty lines; do NOT add line breaks inside a
    paragraph: the build wraps long Arabic paragraphs itself.
- Item/menu names written in English CAPITALS are just names: Arabic has no case, translate normally.
- Keep every token EXACTLY (same tokens, same count, same text inside the brackets, including the trailing space):
  - `[BTN:A ]`, `[BTN:ZR ]`, `[BTN:L_STICK ]`... = a button icon drawn inline. Keep it next to its action:
    "Press [BTN:ZL ] to dodge." -> "اضغط [BTN:ZL ] للمراوغة."
  - `[ICON:PUNCH ]`, `[ICON:MICTLAN ]`... = a small icon inline. Keep it where it is relative to its word
    (often at the start of a name: "[ICON:TOWER ] Umbran Armor" -> "[ICON:TOWER ] درع أومبرا").
  - `[KC:B_AVOID ]`... = the button currently assigned to an action (key config). Treat like `[BTN:..]`.
  - Menu texts (`ui_*_us/` ids) may contain `{b:N}` (button icon) and `{x8008:65535}{x8006:1}` ... `{x8007:32778}`
    (highlighted words): keep the opening pair right before the highlighted Arabic words and the closing right after.
- A subtitle entry is one timed segment; sentences often run over consecutive entries (ids in order). Read
  neighbours for context and keep each entry's content in step with its English.
- The same English string appears only once (it is reused everywhere): translate it so it works in every context.

## Glossary (use consistently)
text/glossary_names.json holds names (Bayonetta 1/2 terms plus Bayonetta 3 names once chunks 00-02 are done). It
wins over this list: use its Arabic EXACTLY whenever the name appears.
Bayonetta 3 terms:
 Multiverse الأكوان المتعددة | universe/world الكون/العالم | Homunculus/Homunculi هومونكولوس/الهومونكولي |
 Singularity سينغيولاريتي | Chaos Gear(s) ترس/تروس الفوضى | Alter(s) (other-world self) النظير/النظراء
 (feminine: النظيرة) | Arch-Eve حواء الأولى | Iridescent إيريدسنت (Arch-Iridescent آرك إيريدسنت) |
 Thule ثولي | Demon Slave استعباد الشياطين | Demon Masquerade تنكر الشيطان | Infernal Demon(s) الشيطان الجهنمي/
 الشياطين الجهنمية | Demon Slave/Infernal names: Gomorrah غومورا, Madama Butterfly مدام باترفلاي, Queen Butterfly
 الملكة باترفلاي, Phantasmaraneae فانتازمارانيا, Malphas مالفاس, Alraune ألراونه, Labolas لابولاس, Kraken كراكن,
 Mictlantecuhtli ميكتلانتيكوتلي, Baal Zebul بعل زبول, Madama Styx مدام ستيكس, Sin Gomorrah غومورا الخطيئة,
 The Phantom الشبح, Umbran Clock Tower برج ساعة أومبرا, Devil Rodin رودان الشيطان |
 Viola's arts: Cheshire شيشاير | Witch Time زمن الساحرة | Torture Attack هجوم التعذيب | Umbran Climax ذروة أومبرا |
 Umbran Armor درع أومبرا | Orb(s) (currency) الكرة/الكرات | Halo(s) هالة/هالات | Moon Pearl لؤلؤة القمر |
 Witch Heart قلب الساحرة | Umbran Tears of Blood دموع دم أومبرا | Card(s) بطاقة/بطاقات | Echoes of Memory أصداء الذاكرة |
 Gates of Hell بوابات الجحيم | Lumen Sage حكيم لومن | the Lumen اللومن | Chapter الفصل | Verse مقطع |
 Jeanne's chapters: Agent جان العميلة, mission مهمة.
Bayonetta 1/2 terms (also in glossary_names.json):
Bayonetta بايونيتا | Jeanne جان | Cereza سيريزا | Luka لوكا | Rodin رودان | Enzo إنزو | Balder بالدر | Rosa روزا
Umbra / Umbran أومبرا | Umbra Witch(es) ساحرة/ساحرات أومبرا | Lumen Sage(s) حكيم/حكماء لومن
Paradiso باراديسو | Inferno الجحيم | Purgatorio المطهر | Trinity of Realities ثالوث العوالم | Chaos الفوضى
angel spheres: First/Second/Third Sphere الدائرة الأولى/الثانية/الثالثة | hierarchy: Seraphim السرافيم, Cherubim الكروبيم,
 Thrones العروش, Dominions السيادات, Virtues القوات, Powers السلاطين, Principalities الرئاسات, Archangels رؤساء الملائكة, Angels الملائكة
angel names: transliterate (Affinity أفينيتي, Acceptance أكسبتنس, Accolade أكولاد, Beloved بيلفد, Fortitudo فورتيتودو,
 Glory غلوري, Grace غريس, Valiance فاليانس...)
Wicked Weave(s) نسيج الشر | Dodge المراوغة | Dodge Offset المراوغة المستمرة | Taunt استفزاز | Combo كومبو
Magic Gauge مقياس السحر | Vitality الحيوية | Lock-on التثبيت
UI: Checkpoint نقطة حفظ | Save Data بيانات الحفظ | Title Screen شاشة العنوان | Chapter Select اختيار الفصل |
 Pause Menu قائمة الإيقاف | Story Mode وضع القصة | Gallery المعرض | Jukebox صندوق الموسيقى | Left Stick العصا اليسرى |
 Right Stick العصا اليمنى | Vibration الاهتزاز | Camera الكاميرا | Sound الصوت | Display العرض |
 Controller وحدة التحكم | Button Mapping تخصيص الأزرار | Restore Defaults استعادة الإعدادات الافتراضية |
 ON/OFF تشغيل/إيقاف | Yes/No نعم/لا | OK موافق | Back رجوع | Cancel إلغاء | Buy شراء | Sell بيع | Equip تجهيز |
 Accessory إكسسوار | Continue متابعة | New Game لعبة جديدة | Options الخيارات | Main Menu القائمة الرئيسية
Difficulty: Casual سهل, Standard عادي, Expert خبير | Difficulty مستوى الصعوبة
Medals: Stone حجرية, Bronze برونزية, Silver فضية, Gold ذهبية, Platinum بلاتينية, Pure Platinum بلاتينية خالصة
