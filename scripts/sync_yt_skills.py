#!/usr/bin/env python3
"""Keep the shared files inside the yt-* skills identical.

Each yt-* skill carries its own copy of the files it needs, so a skill works when it is installed on
its own. This script copies every shared file from the skill that owns it to the skills that use it.

    python3 scripts/sync_yt_skills.py           # copy
    python3 scripts/sync_yt_skills.py --check   # exit 1 if any copy has drifted
"""
import filecmp, os, shutil, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills")
# file -> (owning skill, skills that carry a copy)
SHARED = {
    "yt_text.py": ("yt-script", ["yt-package", "yt-edit", "yt-chapters", "yt-retention", "yt-viral", "yt-shorts", "yt-audit"]),
    "hooks.json": ("yt-script", ["yt-viral", "yt-shorts", "yt-audit"]),
    "hookscore.py": ("yt-script", ["yt-shorts", "yt-audit"]),
    "deadair.py": ("yt-edit", ["yt-chapters", "yt-retention"]),
    "title.py": ("yt-package", ["yt-audit"]),
}

def main():
    check, drift = "--check" in sys.argv, []
    for name, (owner, users) in SHARED.items():
        src = os.path.join(ROOT, owner, name)
        for u in users:
            dst = os.path.join(ROOT, u, name)
            if os.path.exists(dst) and filecmp.cmp(src, dst, shallow=False): continue
            if check: drift.append(f"{u}/{name} differs from {owner}/{name}")
            else: shutil.copyfile(src, dst); print(f"copied {owner}/{name} -> {u}/{name}")
    if drift:
        print("\n".join(drift)); print("run: python3 scripts/sync_yt_skills.py"); sys.exit(1)
    if check: print("yt-* shared files are in sync")

if __name__ == "__main__":
    main()
