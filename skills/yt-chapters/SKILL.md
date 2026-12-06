---
name: yt-chapters
description: >-
  Write YouTube chapters from a transcript, validated against YouTube's own
  rules so they actually render. Use for "add chapters", "timestamps",
  "break this video into sections".
---

# yt-chapters

```bash
python3 chapters.py transcript.srt --target 8
```

## The rules, which are not optional

A chapter list that breaks any of these silently does not become chapters at all - the block just
sits in the description doing nothing:

- The first entry must be **00:00**.
- There must be **at least three**.
- Each must be **at least 10 seconds** long.

The tool checks all three and tells you when a list is invalid rather than letting you paste it.

## Retitle every line

`chapters.py` finds the BOUNDARIES well - it scores the pauses you actually took by how much the
vocabulary shifts across them. The titles it emits are the topic words, and they are a draft. A
chapter called "Thumbnails Titles Packaging" is a placeholder. Rewrite each one as the promise of
that section, in the user's voice, three to five words.

Chapters are also a retention diagnostic: if a section cannot be named in five words, it is two
sections or it is filler.

## Getting the transcript

No transcript file? For a published video, `vidiq_video_transcript` returns `[m:ss] text` lines.
Save its output as `transcript.txt` (or the whole result as `transcript.json`) and `chapters.py`
reads it directly. Those lines carry start times only, so boundaries are scored on vocabulary shift
alone and land on roughly fifteen-second block starts; check each one against the video.

These tools belong to the vidIQ connector. Each call spends the user's vidIQ credits, so fetch what the task needs and say what you fetched. If no `vidiq_*` tools are available, ask the user to paste or export the data instead, as before.

## Language

Work in the language the video is spoken in, and reply to the user in the language they write in.
For an Arabic channel, write in Arabic, in the dialect the voice file shows (Egyptian, Gulf,
Levantine or Modern Standard); do not default to Modern Standard for a creator who speaks a dialect.
`chapters.py` drafts Arabic chapter words as they were written in the transcript.

Run the tools from this skill's folder. Everything they need is in it.

## The gate

Nothing here publishes. This skill writes and you publish. Every output ends in a block the user
copies, and the last line of every run is the question: **ship it, or change it?**
