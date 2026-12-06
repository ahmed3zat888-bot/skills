#!/usr/bin/env python3
"""retention.py - read a YouTube Studio audience-retention export and find the leaks.

    python3 retention.py retention.csv
    python3 retention.py retention.csv --transcript transcript.srt   # names what was said at each drop
    python3 retention.py retention.csv --json

Get the file from Studio: Analytics -> a video -> Engagement -> the audience-retention chart ->
the download icon -> "Audience retention". Two columns, a position (percent or seconds) and a
percentage still watching.

It reports three things, because they are three different problems with three different fixes:
  HOOK LEAK    what you lost in the first 30 seconds
  CLIFFS       single steep drops - a specific moment people left at
  SLIDE        the steady bleed rate across the flat middle

With --transcript it prints what you were saying at each cliff, which is the only version of this
report you can act on without scrubbing the video yourself. Quotes need a position in seconds: pass
--duration, or leave it off and the video length is taken from the end of the transcript.

JSON INPUT. A retention curve fetched through a YouTube data connector can be saved as .json and
read directly: a list of [position, watching] pairs, or a list of objects (optionally under "rows")
with elapsedVideoTimeRatio and audienceWatchRatio. Values on a 0-1 scale are converted to percent.
"""
import csv, json, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

XKEYS = ("elapsedVideoTimeRatio", "position", "x", "seconds", "time")
YKEYS = ("audienceWatchRatio", "watching", "retention", "y", "percent")

def load_json(path):
    d = json.load(open(path, encoding="utf-8-sig"))
    if isinstance(d, dict): d = d.get("rows") or d.get("data") or d.get("points") or []
    rows = []
    for r in d:
        if isinstance(r, dict):
            x = next((r[k] for k in XKEYS if k in r), None)
            y = next((r[k] for k in YKEYS if k in r), None)
        else:
            x, y = (list(r) + [None, None])[:2]
        if x is not None and y is not None: rows.append((float(x), float(y)))
    return sorted(rows)

def to_percent(rows):
    """Connector curves are ratios (0-1 position, ~0-1 watching). Studio exports are percentages."""
    if not rows: return rows
    xs, ys = [r[0] for r in rows], [r[1] for r in rows]
    fx = 100.0 if max(xs) <= 1.5 else 1.0
    fy = 100.0 if max(ys) <= 3.0 else 1.0
    return [(x * fx, y * fy) for x, y in rows]

def load_csv(path):
    rows = []
    with open(path, newline="", encoding="utf-8-sig", errors="replace") as fh:
        for r in csv.reader(fh):
            nums = []
            for c in r:
                c = c.strip().replace("%", "").replace(",", "")
                try: nums.append(float(c))
                except ValueError: nums.append(None)
            vals = [n for n in nums if n is not None]
            if len(vals) >= 2: rows.append((vals[0], vals[1]))
    return rows

def main():
    a = sys.argv[1:]
    as_json = "--json" in a; a = [x for x in a if x != "--json"]
    tr = a[a.index("--transcript") + 1] if "--transcript" in a else None
    dv = a[a.index("--duration") + 1] if "--duration" in a else None
    files = [x for x in a if not x.startswith("--") and x not in (tr, dv)]
    if not files or not os.path.exists(files[0]): print(__doc__); sys.exit(1)
    rows = to_percent(load_json(files[0]) if files[0].endswith(".json") else load_csv(files[0]))
    if len(rows) < 8: print("could not read at least 8 data points from that file"); sys.exit(1)
    xs = [r[0] for r in rows]; ys = [r[1] for r in rows]
    pct_axis = max(xs) <= 100.5
    dur = None
    if "--duration" in a: dur = float(a[a.index("--duration") + 1])
    cues = None
    if tr and os.path.exists(tr):
        from deadair import load as load_cues  # this folder's copy of the yt-edit parser
        cues = load_cues(tr)
        if pct_axis and dur is None and cues:
            dur = cues[-1][1]   # no --duration given: the transcript's end is the video length
    def at(x): return (x / 100.0 * dur) if (pct_axis and dur) else x
    start = ys[0] or 100.0
    # HOOK: the first 30 seconds, or the first 10% when the axis is a percentage and we have no duration
    cutoff = 30.0 if not pct_axis else (30.0 / dur * 100 if dur else 10.0)
    hook_end = min((y for x, y in rows if x <= cutoff), default=start)
    hook_leak = start - hook_end
    drops = []
    for i in range(1, len(rows)):
        d = ys[i - 1] - ys[i]
        span = xs[i] - xs[i - 1] or 1
        drops.append((d / span, xs[i - 1], xs[i], d))
    drops.sort(reverse=True)
    cliffs = [{"from": round(a1, 2), "to": round(b1, 2), "lost": round(d, 2),
               "at_seconds": round(at(a1), 1) if (not pct_axis or dur) else None}
              for _, a1, b1, d in drops[:5] if d > 0.8]
    mid = [d for d, x0, _, _ in [(r[0], r[1], r[2], r[3]) for r in drops] if x0 > cutoff]
    slide = sum(mid) / len(mid) if mid else 0
    said = {}
    if cues:
        for c in cliffs:
            if c["at_seconds"] is None: continue
            t = c["at_seconds"]
            near = [q[2] for q in cues if q[0] <= t + 4 and q[1] >= t - 4]
            said[str(c["from"])] = " ".join(near)[:140]
    out = {"points": len(rows), "start": start, "hook_leak": round(hook_leak, 2),
           "end": ys[-1], "cliffs": cliffs, "slide_per_unit": round(slide, 3), "said": said}
    if tr and not cues: out["warning"] = f"transcript not readable: {tr}"
    if as_json: print(json.dumps(out, indent=1, ensure_ascii=False)); return
    if tr and not cues: print(f"\n  WARNING  could not read a transcript from {tr} - no quotes below")
    print(f"\n  {files[0]}   {len(rows)} points   {ys[0]:.1f}% -> {ys[-1]:.1f}%\n")
    verdict = "healthy" if hook_leak < 25 else "leaking" if hook_leak < 40 else "severe"
    print(f"  HOOK LEAK   {hook_leak:.1f}% lost in the opening   [{verdict}]")
    print(f"              under 25 is healthy for this length. Fix the first line before anything else.\n")
    print("  CLIFFS      the moments people actually left")
    for c in cliffs:
        where = f"{c['at_seconds']:.0f}s" if c["at_seconds"] is not None else f"{c['from']}"
        print(f"    -{c['lost']:5.1f}%  at {where:>8}" + (f"   \"{said.get(str(c['from']),'')}\"" if said else ""))
    if not cliffs: print("    none steeper than 0.8% - the loss is all slide, not moments")
    print(f"\n  SLIDE       {slide:.3f}% per unit across the middle")
    print( "              a flat slide is pacing, not content. Cut the middle, do not rewrite it.\n")

if __name__ == "__main__":
    main()
