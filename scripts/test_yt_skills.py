#!/usr/bin/env python3
"""Smoke tests for the yt-* skills. Standard library only.

    python3 scripts/test_yt_skills.py

Every tool is run from a copy of its skill folder placed ALONE in a temporary directory, so a skill
that quietly depends on a sibling folder fails here. Covers English, Arabic and the start-only
transcript and JSON retention formats a YouTube data connector returns.
"""
import json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SKILLS = os.path.join(ROOT, "skills")
TMP = tempfile.mkdtemp(prefix="yt-skills-test-")
FAILS = []

def solo(skill):
    dst = os.path.join(TMP, skill, skill)
    if not os.path.exists(dst): shutil.copytree(os.path.join(SKILLS, skill), dst)
    return dst

def run(skill, tool, *args):
    r = subprocess.run([sys.executable, os.path.join(solo(skill), tool), *args],
                       capture_output=True, text=True, encoding="utf-8")
    return r.returncode, r.stdout + r.stderr

def js(skill, tool, *args):
    code, out = run(skill, tool, *args, "--json")
    try: return json.loads(out)
    except ValueError: FAILS.append(f"{skill}/{tool}: not JSON\n{out[-600:]}"); return None

def check(name, cond):
    print(("  ok    " if cond else "  FAIL  ") + name)
    if not cond: FAILS.append(name)

def write(name, text):
    p = os.path.join(TMP, name)
    open(p, "w", encoding="utf-8").write(text)
    return p

def srt(lines):
    f = lambda t: "%02d:%02d:%06.3f" % (t // 3600, t % 3600 // 60, t % 60)
    return "\n".join(f"{i}\n{f(s).replace('.', ',')} --> {f(e).replace('.', ',')}\n{t}\n"
                     for i, (s, e, t) in enumerate(lines, 1))

EN = [(0, 4, "You are losing 40% of viewers before the first cut and here is why"), (5.5, 6, "um"),
      (6.2, 12, "The retention graph tells the story of pacing in the opening"),
      (14, 20, "Thumbnails carry different words than titles on a good channel"),
      (22, 30, "Thumbnails carry different words than titles so check the pairing"),
      (33, 45, "Finally the chapters section needs three entries minimum to render")]
AR = [(0, 4, "أنت تخسر نصف المشاهدين قبل أول دقيقة وهذا هو السبب"), (5.5, 6, "يعني طيب"),
      (6.2, 12, "منحنى الاحتفاظ يحكي قصة الإيقاع في بداية الفيديو"),
      (14, 20, "الصورة المصغرة تحمل كلمات مختلفة عن العنوان في القنوات الناجحة"),
      (22, 30, "الصورة المصغرة تحمل كلمات مختلفة عن العنوان فراجع الثنائي دائما"),
      (33, 45, "أخيرا الفصول تحتاج ثلاثة مداخل على الأقل حتى تظهر تحت الفيديو")]
TOPICS = ["المقدمة عن إدراك قيمة الذات ومعرفة النفس", "المشاعر والذكاء العاطفي مهارة يمكن تنميتها",
          "التأني قبل ردة الفعل في المواقف الصعبة", "قصة من السيرة عن الغيرة والإناء المكسور",
          "ترجمة المشاعر وإدارة الغضب أمام الضيوف", "الجانب المعنوي والجانب المادي في القصة",
          "الحقوق المادية وتعويض الطبق المكسور", "الدروس والمهارات المستفادة من الموقف"]
BRACKET = "\n".join(f"[{i * 15 // 60}:{i * 15 % 60:02d}] {t}" for i, t in enumerate(TOPICS))

def main():
    r = subprocess.run([sys.executable, os.path.join(ROOT, "scripts", "sync_yt_skills.py"), "--check"])
    check("shared files are in sync", r.returncode == 0)

    en, ar = write("en.srt", srt(EN)), write("ar.srt", srt(AR))
    txt = write("ar.txt", BRACKET)
    conn = write("conn.json", json.dumps({"videoId": "x", "transcription": BRACKET, "language": "ar"}, ensure_ascii=False))

    print("hookscore")
    h_en = js("yt-script", "hookscore.py", "--hook", "You lose 40% of your viewers before the first cut, and nobody tells you why")
    h_ar = js("yt-script", "hookscore.py", "--hook", "أنت تخسر 40% من المشاهدين قبل أول قطع ولا أحد يخبرك لماذا")
    h_bad = js("yt-script", "hookscore.py", "--hook", "أهلا شباب اليوم فيديو رهيب جدا عن القناة")
    if h_en and h_ar and h_bad:
        check("English hook scores STRONG", h_en[0]["band"] == "STRONG")
        check("'losing' counts as a stake like 'lose'", js("yt-script", "hookscore.py", "--hook",
              "You are losing 40% of your viewers before the first cut, and nobody tells you why")[0]["properties"]["STAKES"] == h_en[0]["properties"]["STAKES"])
        check("the same hook in Arabic lands within 10 points of English", abs(h_ar[0]["verdict"] - h_en[0]["verdict"]) <= 10)
        check("Arabic hook: address, stakes and curiosity all register",
              min(h_ar[0]["properties"][k] for k in ("ADDRESS", "STAKES", "CURIOSITY")) >= 60)
        check("Arabic filler opener scores WEAK", h_bad[0]["band"] == "WEAK")
    for hook, want in [("جربت 5 طرق لمدة 30 يوم حتى لا تضطر أنت لتجربتها", "I Tried It"),
                       ("لماذا يفشل 9 من 10 صناع محتوى؟", "The Question"),
                       ("٩٧٪ من القنوات تتوقف قبل الفيديو الثلاثين", "The Statistic"),
                       ("الكل يقول انشر كل يوم وهذا خطأ", "Contrarian Flip"),
                       ("لا ترفع فيديو جديد قبل أن تشاهد هذا", "The Warning")]:
        got = js("yt-script", "hookscore.py", "--hook", hook)
        check(f"Arabic formula: {want}", bool(got) and got[0]["formula"] == want)

    print("title")
    t1 = js("yt-package", "title.py", "--title", "جربت ٧ عناوين لمدة 30 يوم", "--thumb", "صفر مشاهدات")
    t2 = js("yt-package", "title.py", "--title", "أفضل طريقة رهيبة لتطوير القناة", "--thumb", "تطوير القناة")
    t3 = js("yt-package", "title.py", "--title", "I Tested 7 Hooks for 30 Days", "--thumb", "ZERO VIEWS")
    if t1 and t2 and t3:
        kinds = lambda r: {k for k, _ in r[0]["issues"]}
        check("Arabic-Indic digits count as a number", "no-number" not in kinds(t1))
        check("Arabic pairing with different words is clean", "duplicate" not in kinds(t1))
        check("Arabic thumbnail that repeats the title is flagged", "duplicate" in kinds(t2))
        check("Arabic vague words are flagged", "vague" in kinds(t2))
        check("English title unchanged at 100", t3[0]["score"] == 100)

    print("deadair")
    for label, path in (("English", en), ("Arabic", ar)):
        d = js("yt-edit", "deadair.py", path)
        kinds = [c["kind"] for c in d["cuts"]] if d else []
        check(f"{label}: filler, dead air and a restart all found",
              kinds.count("FILLER") == 1 and kinds.count("REPEAT") == 1 and kinds.count("DEAD") == 4)
    for label, path in (("text", txt), ("connector JSON", conn)):
        d = js("yt-edit", "deadair.py", path)
        check(f"start-only transcript ({label}) loads and reports dead air as unmeasured",
              bool(d) and d["dead_air_measured"] is False and not [c for c in d["cuts"] if c["kind"] == "DEAD"])

    print("chapters")
    for label, path in (("English", en), ("Arabic", ar), ("start-only Arabic", txt)):
        c = js("yt-chapters", "chapters.py", path, "--target", "3")
        check(f"{label}: valid chapters with real words",
              bool(c) and c["valid"] and all(x["draft_title"] != "Section" for x in c["chapters"]))

    print("retention")
    csvp = write("r.csv", "pos,pct\n0,100\n5,80\n10,70\n20,66\n30,60\n40,58\n50,50\n60,48\n80,44\n100,40\n")
    rj = write("ret.json", json.dumps({"rows": [{"elapsedVideoTimeRatio": i / 100,
               "audienceWatchRatio": round(1.0 - 0.3 * (i >= 2) - 0.004 * i - 0.15 * (i >= 40), 3)} for i in range(1, 101)]}))
    a = js("yt-retention", "retention.py", csvp, "--duration", "60")
    b = js("yt-retention", "retention.py", rj, "--transcript", txt)
    check("Studio CSV still reads", bool(a) and a["hook_leak"] == 50.0)
    check("connector ratios are converted to percent", bool(b) and 90 < b["start"] <= 100)
    check("cliffs are quoted from the transcript without --duration", bool(b) and len(b["said"]) >= 1)

    print("swipe")
    rows = [{"channel": "ب", "title": "كيف تغيّر نفسك وتصبح أفضل نسخة منك؟", "views": 180700, "multiple": 6.3},
            {"channel": "A", "title": "جربت 7 عناوين لمدة 30 يوم", "views": 400000}] + \
           [{"channel": "A", "title": t, "views": v} for t, v in (("x", 30000), ("y", 28000), ("z", 35000))]
    s = js("yt-viral", "swipe.py", write("c.json", json.dumps(rows, ensure_ascii=False)), "--min", "2.0")
    if s:
        byt = {o["multiple"]: o["formula"] for o in s["outliers"]}
        check("a row's own multiple is used directly", byt.get(6.3) == "The Question")
        check("own-channel median still computed", byt.get(12.31) == "I Tried It")

    print("copies carried by other skills")
    check("yt-shorts runs hookscore alone", run("yt-shorts", "hookscore.py", "--hook", "test line here")[0] == 0)
    check("yt-audit runs hookscore and title alone",
          run("yt-audit", "hookscore.py", "--hook", "test line here")[0] == 0 and run("yt-audit", "title.py", "--title", "A 7 day test")[0] == 0)

    shutil.rmtree(TMP, ignore_errors=True)
    print(f"\n{'FAILED: ' + str(len(FAILS)) if FAILS else 'all checks passed'}")
    sys.exit(1 if FAILS else 0)

if __name__ == "__main__":
    main()
