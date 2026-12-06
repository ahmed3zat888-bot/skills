#!/usr/bin/env python3
"""yt_text.py - shared text handling for the yt-* tools: English and Arabic.

One copy of this file lives in every yt-* skill folder that runs a tool, so each skill works when it
is installed on its own. The canonical copy is skills/yt-script/yt_text.py; scripts/sync_yt_skills.py
keeps the others identical.

Arabic support is lexical, not linguistic: diacritics and tatweel are stripped, alef/yaa/taa-marbuta
variants are folded, Arabic-Indic digits become ASCII, and a leading conjunction or article is
removed before a word is looked up. Word lists cover Modern Standard Arabic plus common Egyptian and
Gulf spoken forms. They are a starting vocabulary, not a complete one - extend them for your dialect.
"""
import json, os, re

_MARKS = re.compile("[ؐ-ًؚ-ٰٟۖ-ۭـ]")
_TRANS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٪؟،؛٫٬", "01234567890123456789%?,;.,")
_ALEF = re.compile("[أإآٱ]")
_AR = re.compile("[ء-ي]")
_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?|\d[\d,.]*%?")


def normalize(t):
    """Fold Arabic spelling variants and digits. Leaves Latin text untouched."""
    t = _MARKS.sub("", t).translate(_TRANS)
    return _ALEF.sub("ا", t).replace("ى", "ي").replace("ة", "ه")


def is_arabic(t):
    letters = [c for c in t if c.isalpha()]
    return bool(letters) and sum(1 for c in letters if _AR.match(c)) / len(letters) > 0.3


def tokens(t):
    """Lower-cased, normalized word and number tokens in any script."""
    return _TOKEN.findall(normalize(t).lower())


def forms(w):
    """A word plus its forms with a leading Arabic conjunction and/or article removed."""
    out = [w]
    if not _AR.match(w[:1]):
        return out
    if len(w) > 3 and w[0] in "وف":
        out.append(w[1:])
    for base in list(out):
        for p in ("بال", "كال", "لل", "ال"):
            if base.startswith(p) and len(base) - len(p) >= 2:
                out.append(base[len(p):])
                break
    return out


def stems(t):
    """(stem, surface) pairs: the folded, article-free stem used for matching, and the same word
    as it was written, for display. Folding is one character for one, so the two stay aligned."""
    shown = _TOKEN.findall(_MARKS.sub("", t).translate(_TRANS).lower())
    out = []
    for w, s in zip(tokens(t), shown):
        base = forms(w)[-1]
        out.append((base, s[len(w) - len(base):]))
    return out


def loose(w):
    """forms() plus a single attached preposition (li-, bi-, ka-) removed, for overlap checks only."""
    out = set()
    for f in forms(w):
        out.add(f)
        if _AR.match(f[:1]) and len(f) > 4 and f[0] in "لبك":
            out.update(forms(f[1:]))
    return out


def lex(words):
    return {normalize(w).lower() for w in words.split()}


def hit(w, lexicon):
    return any(f in lexicon for f in forms(w))


def count(toks, lexicon):
    return sum(1 for w in toks if hit(w, lexicon))


FILLER_AR = lex("يعني بصراحة طبعا اصلا فعلا جدا بس شباب مرحبا اهلا اليوم فيديو اشترك اشتركوا "
                "القناة قناة حرفيا تقريبا طيب تمام خلاص المهم ياجماعة جماعة")
VAGUE_AR = lex("مذهل مذهلة رهيب رهيبة خرافي خرافية جنوني جنونية مجنون ضخم ضخمة هائل هائلة سري "
               "سر قوي قوية افضل اقوى ثوري ثورية خيالي خيالية اسطوري اسطورية رائع رائعة عظيم "
               "عظيمة مستحيل صادم صادمة")
YOU_AR = lex("انت انتي انتم انتو انتوا حضرتك لك بك عندك معك منك عليك فيك اليك نفسك")
_NOT_YOU = lex("ذلك هناك كذلك هنالك بنك ملك شك سمك مبارك اولئك تلك ضحك حرك ترك شارك يشارك "
               "اشترك مشترك ملوك سلوك تحرك امتلك يملك تملك اوشك")
STAKE_AR = lex("تخسر خسرت يخسر خسارة خسران تضيع ضيعت يضيع تضييع تهدر فشل تفشل يفشل فشلت افلس "
               "تكلفة يكلفك كلفني خطر خطير مخاطرة قبل توقف اوقف وقف بطل ابدا يموت تموت مات ماتت "
               "ميت خطا غلط غلطة تندم ندمت")
CURIOSITY_AR = lex("لماذا ليش ليه كيف ازاي ماذا ايش وش شو متى حتى قبل لكن ولكن احد محدش ماحد "
                   "تقريبا الا السبب سبب الحقيقة سر")
CLOSED_AR = re.compile(normalize(r"\b(لأن|لان|لأنه|عشان|علشان|بسبب|مما يعني|وهذا يعني)\b"))
UNITS_AR = re.compile(normalize(
    r"\b\d[\d,.]*\s?(ثانية|ثواني|ثوان|دقيقة|دقائق|دقايق|ساعة|ساعات|يوم|ايام|اسبوع|اسابيع|شهر|اشهر|"
    r"شهور|سنة|سنوات|سنين|عام|اعوام|ريال|دولار|جنيه|درهم|دينار|الف|مليون|مشاهدة|مشترك)\b"))
STOP_AR = lex("من في على الى عن مع هذا هذه ذلك تلك التي الذي اللي ما هل كيف لماذا او ام ان كل "
              "هو هي هم انت انا نحن احنا لك لي يا قد لا لم لن بعد قبل ثم ده دي كده يعني عشان "
              "علشان بس لما كان كانت مش اي حد حاجة شيء شي جدا كمان برضه بقى ايه ليه ازاي فيه "
              "فيها عند عنده عندك بين لكن ولكن حتى اذا لو لقد هناك هنا الان ممكن لازم اكيد "
              "طبعا تمام انه انها اننا الا غير مثل زي بدون به بها له لها منه منها عليه عليها "
              "ايضا وهو وهي وانا بيه ليها ليهم دول ولا يكون تكون نكون معاه معاها معاك معاهم واحد واحدة")
FILLER_ONLY_AR = lex("اه ااه امم مم ممم اممم يعني طيب طب تمام اوكي اوك خلاص بس المهم بصراحة "
                     "اصلا صح ايوه ايوا نعم لحظة ثانية استنى خليني اشوف يلا ماشي ف و")


def you_ar(toks):
    """Second-person address in Arabic: a pronoun, or a word carrying the -ك / -كم suffix."""
    n = 0
    for w in toks:
        if hit(w, YOU_AR):
            n += 1
        elif _AR.match(w[:1]) and len(w) >= 4 and not hit(w, _NOT_YOU) and (w.endswith("ك") or w.endswith("كم")):
            n += 1
    return n


def load_formulas(here):
    """hooks.json from this folder. Arabic patterns are folded the same way the text is."""
    hooks = json.load(open(os.path.join(here, "hooks.json"), encoding="utf-8"))["hooks"]
    for f in hooks:
        f["_all"] = list(f["match"]) + [normalize(p) for p in f.get("match_ar", [])]
    return hooks


def classify(text, formulas):
    """Best-matching formula name and its pattern-hit count."""
    t = normalize(text).strip()
    best, hits = None, 0
    for f in formulas:
        n = sum(1 for p in f["_all"] if re.search(p, t, re.I))
        if n > hits:
            best, hits = f, n
    return (best["name"] if best else "Unclassified"), hits
