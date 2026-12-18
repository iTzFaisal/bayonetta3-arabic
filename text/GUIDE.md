# Bayonetta 2 -> Arabic: translation guide

Game: Bayonetta 2 (PlatinumGames, Nintendo Switch). Stylish dark-fantasy action. Bayonetta, an Umbra Witch, goes to
Inferno to rescue Jeanne's soul, crosses Noatun and the holy mountain Fimbulventr with the boy Loki, fights angels
(Paradiso) and demons (Inferno), meets the Masked Lumen (young Balder) and her mother Rosa in the past, and faces the
Prophet / Loptr, who wants Aesir's power. Sequel to Bayonetta 1 (same names and terms, see glossary).
Register: fluent, natural Modern Standard Arabic as in high-quality game/film localization, not literal.
Tone: elegant, witty, sharp sarcasm; innuendo stays witty; angels and myth narration are grand and archaic.
Mild profanity -> natural Arabic insults (تبًّا، أيها الوغد، اللعنة، اللعين...), not obscene.
Keep UI strings short: they must fit small menu boxes.

## Characters (voice and grammatical gender)
Bayonetta = بايونيتا (female): teasing, confident, elegant sarcasm; calls Luka "Cheshire" = شيشاير.
Jeanne = جان (female): proud, refined, fierce, Bayonetta's rival and best friend.
Loki = لوكي (male, a boy): cheeky, impatient, cocky street kid with amnesia; calls Bayonetta "lady" (يا سيدة).
Luka (Redgrave) = لوكا (ريدغريف) (male): dramatic journalist, flirty, comic.
Rodin = رودان (male): cool, deep, streetwise bartender/arms dealer, runs "The Gates of Hell".
Enzo = إنزو (male): whiny, fast-talking, crude comic.
Masked Lumen / Balder = اللومن المقنع / بالدر (male): young Balder, intense, grim, terse.
Rosa = روزا (female): Bayonetta's mother, an Umbra Witch, warm and strong.
Cereza = سيريزا (Bayonetta's real name, female). "Mummy" = ماما.
Loptr / the Prophet = لوبتر / النبي (male): grand, sinister, theatrical villain.
Aesir = إيسر (male god). Angels/demons that speak = biblical, archaic, pompous.
Mind grammatical gender: Bayonetta, Jeanne, Rosa and Cereza are addressed in the FEMININE.
The player in menus/tutorials is addressed in the masculine singular imperative (اضغط، اختر، استخدم), as is usual;
where a line clearly speaks to Bayonetta herself (shop chatter, Rodin), use the feminine.

## Writing rules
- NO tashkeel except tanween fath where natural (حقًا، شكرًا، جدًا) and shadda only where essential. No kashida/tatweel
  except بـ/لـ before a number or Latin word. No emoji. No RLM/LRM or other invisible marks.
- Arabic punctuation ، ؛ ؟ . Western digits 0-9. Ellipsis "...". Straight ASCII quotes "...". `!?` -> `؟!`.
- Write in normal logical order. The build tool does shaping and right-to-left reordering.
- Button names (A, B, X, Y, L, R, ZL, ZR, +, -) and "1P/2P/CPU" stay Latin. Roman chapter numerals (I, II, IV...) may stay.
- People's names in credits-like lines (composers: "Naoto Tanaka", "Hiroshi Yamaguchi"...) stay in Latin letters.
- Real music titles (Bach "Matthäus-Passion", Handel "The Harmonious Blacksmith", "Erlkönig", "Fly Me to the Moon"...):
  keep the original title in Latin letters; translate only words around it ("Arrangement" = توزيع...).
- Nintendo crossover items keep official Arabic-friendly forms: Mushroom Kingdom Princess أميرة مملكة الفطر, Sarasaland
  Princess أميرة ساراسالاند, Hero of Hyrule بطل هايرول, Galactic Bounty Hunter صائدة الجوائز المجرية, Master Sword السيف
  الأسطوري, Hylian Shield الدرع الهايلي, Arm Cannon مدفع الذراع, Morph Ball الكرة المتحولة, Charge Shot الطلقة المشحونة,
  Arwing آروينغ, Chain Chomp تشين تشومب, Super Mario سوبر ماريو, Old Hairstyle تسريحة قديمة.
- Development leftovers ("test", "Dummy") and token-only entries: copy unchanged.

## Format rules (checked by tools/check_ar.py)
- `\n` is a line break. Arabic must have NO MORE lines than the English, and no line longer than the longest English
  line of that entry (min 16 characters). Balance multi-line lines. The game does NOT wrap text. Empty lines (`\n\n`)
  that separate a title from a description: keep them in the same place.
- Item/menu names written in English CAPITALS are just names: Arabic has no case, translate normally.
- Keep every token EXACTLY (same tokens, same count, same values):
  - `{b:N}` = a button/stick icon drawn inline. Keep it next to the word/action it belongs to ("{b:5}Punch" ->
    "{b:5}لكمة"; "Press {b:2} mid-air" -> "اضغط {b:2} في الهواء").
  - `{x8008:65535}{x8006:1}` ... `{x8007:32778}` = HIGHLIGHT (coloured) text. Keep the opening pair together right
    before the highlighted Arabic words and `{x8007:32778}` right after them:
    "perform a {x8008:65535}{x8006:1}Torture Attack!{x8007:32778}" -> "نفذ {x8008:65535}{x8006:1}هجوم التعذيب!{x8007:32778}".
- A cutscene subtitle entry (`evm_*` ids) is one timed segment; sentences often run over consecutive entries. Read
  neighbours for context and keep each entry's content in step with its English.
- The same English string appears only once (it is reused everywhere): translate it so it works in every context.

## Glossary (use consistently)
text/glossary_names.json holds every name already used in the game's menus (items, weapons, accessories, techniques,
enemies, places, costumes, menu labels). It wins over this list: use its Arabic EXACTLY whenever the name appears.
Menu names that were shortened there: Online Menu قائمة الإنترنت, Local Menu القائمة المحلية, Pain (demon) باين.
Fixed during translation (use exactly): Sovereign / Sovereign one (angels' title for Loki) صاحب السيادة |
 Sovereign Power القوة السيادية | Jubileus جوبيليوس | Infernal(s) (Inferno demons) شيطان جهنمي/الشياطين الجهنمية |
 Remembrance(s) of Time ذكرى/ذكريات الزمن | Right Eye of Light عين النور اليمنى | Left Eye of Darkness عين الظلام اليسرى |
 Cutie J كيوتي جيه, her blade Bloody Moon القمر الدامي, Platinum Knight الفارسة البلاتينية |
 Shirogane International High School مدرسة شيروغاني الثانوية الدولية | New Product Information معلومات منتج جديد |
 Angelic Hymns Gold LP (short form in names/titles) أسطوانة التراتيل الذهبية | co-op request طلب لعب تعاوني |
 Loki calls Bayonetta "love"/"lady" يا سيدة; Bayonetta calls Loki "little one" يا صغيري; Luka calls Loki "kid" يا فتى |
 music credits: Composition تلحين, Arrangement توزيع, Vocals غناء, Lyrics كلمات | Nintendo نينتندو
 (Note: the checker warns on shadda: write تبًا, not تبًّا.)
Bayonetta بايونيتا | Jeanne جان | Cereza سيريزا | Loki لوكي | Luka لوكا | Rodin رودان | Enzo إنزو | Balder بالدر
Rosa روزا | Aesir إيسر | Loptr لوبتر | Prophet النبي | Masked Lumen اللومن المقنع | Edna إدنا
Umbra / Umbran أومبرا | Umbra Witch(es) ساحرة/ساحرات أومبرا | Lumen Sage(s) حكيم/حكماء لومن | the Lumen اللومن
Witch Hunts مطاردة الساحرات | Vigrid فيغريد | Vigrid Chronicles سجلات فيغريد | Noatun نواتون | Fimbulventr فيمبولفنتر
Paradiso باراديسو | Inferno الجحيم | Purgatorio المطهر | Trinity of Realities ثالوث العوالم | Chaos الفوضى
The Eyes of the World عينا العالم | Left Eye العين اليسرى | Right Eye العين اليمنى | Overseer(s) المشرف/المشرفان
The Great War الحرب العظمى | Hierarchy of Laguna هرمية لاغونا | Divine Will المشيئة الإلهية
Gates of Hell بوابات الجحيم (Rodin's bar/shop) | Rodin's Treasures كنوز رودان | Halo(s) هالة/هالات
angel spheres: First/Second/Third Sphere الدائرة الأولى/الثانية/الثالثة | hierarchy: Seraphim السرافيم, Cherubim الكروبيم,
 Thrones العروش, Dominions السيادات, Virtues القوات, Powers السلاطين, Principalities الرئاسات, Archangels رؤساء الملائكة, Angels الملائكة
angel names: transliterate (Affinity أفينيتي, Acceptance أكسبتنس, Accolade أكولاد, Beloved بيلفد, Kinship كينشيب,
 Glamor غلامور, Resplendence ريسبلندنس, Worship ورشيب, Gravitas غرافيتاس, Allegiance أليجنس, Valiance فاليانس,
 Temperantia تمبرانتيا, Iustitia يوستيتيا, Sapientia سابينتيا, Fortitudo فورتيتودو...)
demons: Gomorrah غومورا, Madama Butterfly مدام باترفلاي, Malphas مالفاس, Phantasmaraneae فانتازمارانيا, Alraune ألراونه,
 Rakshasa راكشاسا, Undine أوندين, Salamandra سالامندرا, Chernobog تشيرنوبوغ, Takemikazuchi تاكيميكازوتشي, Insidious إنسيديوس,
 Golem غولم, Queen Sheba الملكة شيبا, Labolas لابولاس, Hraesvelgr هريسفلغر, Little Devils الشياطين الصغار
Witch Time زمن الساحرة | Wicked Weave(s) نسيج الشر | Infernal Weaves أنسجة جهنمية | Torture Attack هجوم التعذيب
Umbran Climax ذروة أومبرا | Tag Climax ذروة الثنائي | Climax الذروة | Dodge المراوغة | Dodge Offset المراوغة المستمرة
Beast Within الوحش الكامن | Bat Within الخفاش الكامن | Panther Within الفهد الكامن | Taunt استفزاز | Combo كومبو
Magic Gauge مقياس السحر | Vitality الحيوية | Lock-on التثبيت | Couture Bullet(s) رصاصة/رصاصات الأزياء
Umbran Armor درع أومبرا | Umbran Elegance أناقة أومبرا | Umbran Gekka غيكا أومبرا | Witch Strike ضربة الساحرة
Chapter فصل | Verse مقطع | Verse Card(s) بطاقة/بطاقات المقطع | Prologue المقدمة | Epilogue الخاتمة | Lost chapter الفصل المفقود
Alfheim ألفهايم | Muspelheim موسبلهايم | Angelic Hymns Gold LP أسطوانة التراتيل الملائكية الذهبية | Gold LP Piece قطعة أسطوانة ذهبية
Umbran Tears of Blood دموع دم أومبرا | Antonio's Notebook دفتر أنطونيو | Witch's Recipes وصفات الساحرة | Concoct/Concocting تحضير (الخلطات)
Candy (Green Herb Lollipop...) مصاصة (Green Herb عشبة خضراء, Purple Magic سحر أرجواني, Yellow Moon قمر أصفر, Bloody Rose وردة دامية, Red Hot Shot الطلقة الحمراء, Magic Flute الناي السحري)
Moon Pearl لؤلؤة القمر | Broken Moon Pearl لؤلؤة قمر مكسورة | Witch Heart قلب الساحرة | Broken Witch Heart قلب ساحرة مكسور
accessories: Moon of Mahaa-Kalaa قمر مها كالا, Gaze of Despair نظرة اليأس, Selene's Light ضوء سيلين, Star of Dineta نجمة دينيتا,
 Evil Harvest Rosary مسبحة الحصاد الشرير, Pulley's Butterfly فراشة بولي, Immortal Marionette الدمية الخالدة,
 Climax Brace سوار الذروة, Bracelet of Time سوار الزمن, Eternal Testimony الشهادة الأبدية, Super Mirror المرآة الخارقة
weapons: transliterate proper names (Love is Blue لوف إز بلو, Undine أوندين, Salamandra سالامندرا, Rakshasa راكشاسا,
 Kafka كافكا, Chernobog تشيرنوبوغ, Takemikazuchi تاكيميكازوتشي, Alruna ألرونا, Gaia... ); generic ones translate (Chainsaws مناشير).
costumes: Nun راهبة, Schoolgirl تلميذة, Police Woman شرطية, Uniformed بالزي الرسمي, Santa سانتا, Cleopatra كليوباترا
UI: Checkpoint نقطة حفظ | Save Data بيانات الحفظ | Title Screen شاشة العنوان | Title Menu قائمة العنوان |
 Chapter Select اختيار الفصل | Pause Menu قائمة الإيقاف | Online Menu قائمة اللعب عبر الإنترنت | Local Menu قائمة اللعب المحلي |
 Story Mode وضع القصة | Gallery المعرض | Jukebox صندوق الموسيقى | Trailer العرض الترويجي | Play history سجل اللعب |
 Left Stick العصا اليسرى | Right Stick العصا اليمنى | Touch Controls التحكم باللمس | Vibration الاهتزاز | Camera الكاميرا |
 Sound الصوت | Display العرض | Controller وحدة التحكم | Button Mapping تخصيص الأزرار | Restore Defaults استعادة الإعدادات الافتراضية
 ON/OFF تشغيل/إيقاف | Yes/No نعم/لا | OK موافق | Back رجوع | Cancel إلغاء | Buy شراء | Sell بيع | Equip تجهيز | Accessory إكسسوار
Difficulty: Very Easy سهل جدًا, Easy سهل, Normal عادي, Hard صعب, ∞ Climax / Non-stop Climax ذروة بلا توقف
Medals: Stone حجرية, Bronze برونزية, Silver فضية, Gold ذهبية, Platinum بلاتينية, Pure Platinum بلاتينية خالصة
